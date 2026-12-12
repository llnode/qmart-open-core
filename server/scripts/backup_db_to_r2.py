#!/usr/bin/env python3
"""Crash-consistent SQLite hot backup + incremental media sync to Cloudflare R2 (S3 SigV4, stdlib-only).

Privacy & security invariants:
  - Before compressing/uploading a SQLite snapshot, raw visitor IPs in `client_installs`
    (`last_ip`, `last_ip_recorded_at`) and third-party API credentials in
    `email_notification_settings` (`cloudflare_api_token`) are scrubbed on the temporary
    snapshot copy and `VACUUM`ed so 30-day R2 archives never retain PII or plaintext secrets.
  - `--verify-latest` enforces `local_fp.resolve().relative_to(media_root.resolve())` when
    spot-checking sample media keys from remote manifests.
  - AWS SigV4 `canonical_uri` encoding preserves existing `%XX` escapes cleanly without
    corrupting `%2F` or double-encoding percent signs.

Environment variables (e.g. loaded from a local `.env` or `/etc/qmart/r2-backup.env`):
  R2_ENDPOINT          e.g. https://<account_id>.r2.cloudflarestorage.com
  R2_BUCKET            e.g. qmart
  R2_ACCESS_KEY_ID     Scoped R2 Access Key ID
  R2_SECRET_ACCESS_KEY Scoped R2 Secret Access Key
  R2_PREFIX            Key prefix for SQLite backups (default: backups/sqlite)
  QMART_DB_PATH        SQLite database path (default: <server>/data/qmart.db)
  R2_RETENTION_DAYS    Days to keep historical DB backups (default: 30)
  R2_MIN_KEEP          Minimum number of recent DB backups always preserved (default: 12)
  QMART_MEDIA_DIR      Local media/uploads root (default: <server>/data/uploads)
  R2_MEDIA_PREFIX      Key prefix for incremental media backups (default: backups/media)
  R2_MEDIA_SUBDIRS     Comma-separated subdirs to sync (default: apps,banners,explore,icons)
  R2_MEDIA_WORKERS     Concurrent upload threads (default: 8)
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import gzip
import hashlib
import hmac
import json
import mimetypes
import os
import re
import shutil
import socket
import sqlite3
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = SERVER_DIR / "data"

_EXTRA_MIME = {
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
}

_CANONICAL_URI_RE = re.compile(r"%[0-9a-fA-F]{2}|[^A-Za-z0-9/\-_.~]")


def _require_env(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if not val:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return val


def _guess_content_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in _EXTRA_MIME:
        return _EXTRA_MIME[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "application/octet-stream"


def _file_md5_hex(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _encode_sigv4_canonical_uri(raw_path: str) -> str:
    """Normalize a URL path for AWS SigV4 without double-encoding or collapsing `%2F`/`%25`."""
    path = raw_path or "/"
    return _CANONICAL_URI_RE.sub(
        lambda m: m.group(0).upper() if m.group(0).startswith("%") else urllib.parse.quote(m.group(0), safe=""),
        path,
    )


def _sigv4_headers(
    *,
    method: str,
    url: str,
    access_key: str,
    secret_key: str,
    region: str = "auto",
    service: str = "s3",
    payload_sha256: str,
    extra_headers: dict[str, str] | None = None,
) -> dict[str, str]:
    parsed = urllib.parse.urlsplit(url)
    host = parsed.netloc
    now = dt.datetime.now(dt.timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")

    headers: dict[str, str] = {
        "host": host,
        "x-amz-content-sha256": payload_sha256,
        "x-amz-date": amz_date,
    }
    if extra_headers:
        for k, v in extra_headers.items():
            headers[k.lower()] = v.strip()

    sorted_keys = sorted(headers.keys())
    canonical_headers = "".join(f"{k}:{headers[k]}\n" for k in sorted_keys)
    signed_headers = ";".join(sorted_keys)

    qp = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    qp.sort()
    canonical_query = "&".join(
        f"{urllib.parse.quote(k, safe='-_.~')}={urllib.parse.quote(v, safe='-_.~')}"
        for k, v in qp
    )
    canonical_uri = _encode_sigv4_canonical_uri(parsed.path or "/")

    canonical_request = "\n".join(
        [
            method.upper(),
            canonical_uri,
            canonical_query,
            canonical_headers,
            signed_headers,
            payload_sha256,
        ]
    )
    credential_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )

    k_date = _sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, service)
    k_signing = _sign(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    auth = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    out_headers = dict(headers)
    out_headers["authorization"] = auth
    out_headers["user-agent"] = "Qmart-R2-Backup/1.2"
    out_headers.pop("host", None)
    return out_headers


class R2Client:
    def __init__(self, endpoint: str, bucket: str, access_key: str, secret_key: str) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.bucket = bucket.strip("/")
        self.access_key = access_key
        self.secret_key = secret_key

    def _object_url(self, key: str) -> str:
        clean_key = urllib.parse.quote(key.lstrip("/"), safe="/-_.~")
        return f"{self.endpoint}/{self.bucket}/{clean_key}"

    def _request(
        self,
        method: str,
        url: str,
        *,
        body: bytes | None = None,
        extra_headers: dict[str, str] | None = None,
        timeout: int = 120,
        retries: int = 3,
    ) -> tuple[int, dict[str, str], bytes]:
        payload = body if body is not None else b""
        payload_hash = hashlib.sha256(payload).hexdigest()

        last_exc: Exception | None = None
        for attempt in range(retries):
            headers = _sigv4_headers(
                method=method,
                url=url,
                access_key=self.access_key,
                secret_key=self.secret_key,
                payload_sha256=payload_hash,
                extra_headers=extra_headers,
            )
            req = urllib.request.Request(
                url,
                data=body if method.upper() in ("PUT", "POST") else None,
                method=method.upper(),
                headers=headers,
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                    return resp.status, resp_headers, resp.read()
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:500]
                last_exc = RuntimeError(f"R2 {method} {url} failed with HTTP {exc.code}: {err_body}")
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise last_exc from exc
            except Exception as exc:
                last_exc = exc
                if attempt + 1 < retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise
        raise last_exc or RuntimeError(f"R2 {method} {url} failed")

    def put_bytes(
        self,
        key: str,
        data: bytes,
        *,
        content_type: str = "application/octet-stream",
        metadata: dict[str, str] | None = None,
    ) -> str:
        extra: dict[str, str] = {"content-type": content_type}
        if metadata:
            for mk, mv in metadata.items():
                extra[f"x-amz-meta-{mk.lower()}"] = str(mv)
        status, resp_headers, _ = self._request("PUT", self._object_url(key), body=data, extra_headers=extra)
        if status not in (200, 201):
            raise RuntimeError(f"Unexpected PUT status {status} for {key}")
        return resp_headers.get("etag", "").strip('"')

    def get_bytes(self, key: str) -> tuple[bytes, dict[str, str]]:
        status, resp_headers, data = self._request("GET", self._object_url(key))
        if status != 200:
            raise RuntimeError(f"Unexpected GET status {status} for {key}")
        return data, resp_headers

    def delete_object(self, key: str) -> None:
        status, _, _ = self._request("DELETE", self._object_url(key))
        if status not in (200, 204):
            raise RuntimeError(f"Unexpected DELETE status {status} for {key}")

    def list_objects(self, prefix: str) -> list[dict[str, object]]:
        items: list[dict[str, object]] = []
        continuation: str | None = None
        while True:
            params: dict[str, str] = {"list-type": "2", "prefix": prefix.lstrip("/")}
            if continuation:
                params["continuation-token"] = continuation
            url = f"{self.endpoint}/{self.bucket}?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}"
            _, _, body = self._request("GET", url)
            root = ET.fromstring(body)
            ns = ""
            if root.tag.startswith("{"):
                ns = root.tag.split("}", 1)[0] + "}"
            for node in root.findall(f"{ns}Contents"):
                k = node.findtext(f"{ns}Key") or ""
                lm = node.findtext(f"{ns}LastModified") or ""
                sz = int(node.findtext(f"{ns}Size") or "0")
                etag = (node.findtext(f"{ns}ETag") or "").strip('"')
                items.append({"key": k, "last_modified": lm, "size": sz, "etag": etag})
            truncated = (root.findtext(f"{ns}IsTruncated") or "false").lower() == "true"
            continuation = root.findtext(f"{ns}NextContinuationToken")
            if not truncated or not continuation:
                break
        return items


def _collect_table_counts(db_path: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    uri_path = urllib.parse.quote(str(db_path), safe="/:")
    conn = sqlite3.connect(f"file:{uri_path}?mode=ro", uri=True)
    try:
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        ]
        for tbl in tables:
            counts[tbl] = int(conn.execute(f'SELECT COUNT(*) FROM "{tbl}"').fetchone()[0])
    finally:
        conn.close()
    return counts


def _scrub_snapshot_privacy_and_secrets(dst_db: Path) -> None:
    """Scrub raw visitor IPs and third-party API secrets on the temporary backup copy before upload."""
    conn = sqlite3.connect(str(dst_db))
    try:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
        if "client_installs" in tables:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(client_installs)").fetchall()}
            if "last_ip" in cols and "last_ip_recorded_at" in cols:
                conn.execute("UPDATE client_installs SET last_ip = '', last_ip_recorded_at = NULL")
            elif "last_ip" in cols:
                conn.execute("UPDATE client_installs SET last_ip = ''")

        if "email_notification_settings" in tables:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(email_notification_settings)").fetchall()}
            if "cloudflare_api_token" in cols:
                conn.execute("UPDATE email_notification_settings SET cloudflare_api_token = ''")

        conn.commit()
        # Physically rewrite pages so scrubbed IP/token strings do not linger in SQLite freelist pages.
        conn.execute("VACUUM")
    finally:
        conn.close()


def _create_consistent_snapshot(src_db: Path, dst_db: Path) -> tuple[str, dict[str, int]]:
    src = sqlite3.connect(str(src_db), timeout=30.0)
    dst = sqlite3.connect(str(dst_db))
    try:
        src.backup(dst)
        dst.commit()
    finally:
        dst.close()
        src.close()

    _scrub_snapshot_privacy_and_secrets(dst_db)

    chk = sqlite3.connect(str(dst_db))
    try:
        integrity = chk.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        chk.close()
    if integrity != "ok":
        raise RuntimeError(f"SQLite integrity_check failed on snapshot: {integrity}")
    return integrity, _collect_table_counts(dst_db)


def run_backup(client: R2Client, db_path: Path, prefix: str, retention_days: int, min_keep: int) -> dict[str, object]:
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite database not found: {db_path}")

    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    clean_prefix = prefix.strip("/")
    backup_key = f"{clean_prefix}/qmart-db-{stamp}.sqlite.gz"
    manifest_key = f"{clean_prefix}/latest.json"

    with tempfile.TemporaryDirectory(prefix="qmart-r2-bak-") as tmpdir:
        snap_path = Path(tmpdir) / "qmart.sqlite"
        gz_path = Path(tmpdir) / "qmart.sqlite.gz"

        integrity, table_counts = _create_consistent_snapshot(db_path, snap_path)
        raw_bytes = snap_path.stat().st_size

        with snap_path.open("rb") as f_in, gzip.open(gz_path, "wb", compresslevel=6) as f_out:
            shutil.copyfileobj(f_in, f_out, length=1024 * 1024)

        gz_data = gz_path.read_bytes()
        gz_sha256 = hashlib.sha256(gz_data).hexdigest()
        raw_sha256 = hashlib.sha256(snap_path.read_bytes()).hexdigest()

    etag = client.put_bytes(
        backup_key,
        gz_data,
        content_type="application/gzip",
        metadata={
            "sha256": gz_sha256,
            "raw-sha256": raw_sha256,
            "raw-bytes": str(raw_bytes),
            "gz-bytes": str(len(gz_data)),
            "host": socket.gethostname(),
            "created-at": now.isoformat(),
        },
    )

    manifest = {
        "bucket": client.bucket,
        "key": backup_key,
        "etag": etag,
        "created_at": now.isoformat(),
        "host": socket.gethostname(),
        "raw_bytes": raw_bytes,
        "gz_bytes": len(gz_data),
        "gz_sha256": gz_sha256,
        "raw_sha256": raw_sha256,
        "integrity_check": integrity,
        "table_counts": table_counts,
    }
    client.put_bytes(
        manifest_key,
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
        content_type="application/json",
    )

    objs = client.list_objects(f"{clean_prefix}/qmart-db-")
    objs.sort(key=lambda o: str(o["key"]), reverse=True)
    cutoff = now - dt.timedelta(days=retention_days)
    deleted: list[str] = []
    for idx, obj in enumerate(objs):
        if idx < min_keep:
            continue
        lm_str = str(obj.get("last_modified") or "")
        try:
            lm = dt.datetime.fromisoformat(lm_str.replace("Z", "+00:00"))
        except Exception:
            continue
        if lm < cutoff:
            client.delete_object(str(obj["key"]))
            deleted.append(str(obj["key"]))

    manifest["total_retained_backups"] = len(objs) - len(deleted)
    manifest["deleted_expired_backups"] = deleted
    return manifest


def run_media_sync(
    client: R2Client,
    media_root: Path,
    media_prefix: str,
    subdirs: list[str],
    workers: int = 8,
) -> dict[str, object]:
    """Incrementally mirror app images/media to R2 (size + MD5 ETag diff, non-destructive)."""
    if not media_root.exists():
        raise FileNotFoundError(f"Media root directory not found: {media_root}")

    t0 = time.monotonic()
    clean_prefix = media_prefix.strip("/")
    remote_objs = client.list_objects(f"{clean_prefix}/")
    remote_index: dict[str, tuple[int, str]] = {
        str(obj["key"]): (int(obj["size"]), str(obj.get("etag") or "").lower())
        for obj in remote_objs
    }

    to_upload: list[tuple[Path, str, int, str]] = []
    skipped_files = 0
    skipped_bytes = 0
    total_files = 0
    total_bytes = 0
    by_dir: dict[str, dict[str, int]] = {}
    sample_keys: list[str] = []

    media_root_resolved = media_root.resolve()
    for sub in subdirs:
        sub_clean = sub.strip().strip("/")
        if not sub_clean:
            continue
        sub_path = (media_root_resolved / sub_clean).resolve()
        try:
            sub_path.relative_to(media_root_resolved)
        except ValueError as exc:
            raise RuntimeError(f"Unsafe media subdir escaping media_root: {sub!r}") from exc
        if not sub_path.is_dir():
            continue
        dir_files = 0
        dir_bytes = 0
        for root_str, _, files in os.walk(sub_path):
            root_p = Path(root_str)
            for fn in sorted(files):
                if fn.startswith("."):
                    continue
                fp = root_p / fn
                if not fp.is_file():
                    continue
                fp_resolved = fp.resolve()
                try:
                    rel_posix = fp_resolved.relative_to(media_root_resolved).as_posix()
                except ValueError:
                    continue
                sz = fp.stat().st_size
                r2_key = f"{clean_prefix}/{rel_posix}"
                total_files += 1
                total_bytes += sz
                dir_files += 1
                dir_bytes += sz
                if len(sample_keys) < 5:
                    sample_keys.append(r2_key)

                remote_meta = remote_index.get(r2_key)
                if remote_meta is not None and remote_meta[0] == sz:
                    local_md5 = _file_md5_hex(fp)
                    if remote_meta[1] == local_md5:
                        skipped_files += 1
                        skipped_bytes += sz
                        continue
                    to_upload.append((fp, r2_key, sz, local_md5))
                else:
                    to_upload.append((fp, r2_key, sz, _file_md5_hex(fp)))
        by_dir[sub_clean] = {"files": dir_files, "bytes": dir_bytes}

    uploaded_files = 0
    uploaded_bytes = 0
    failed: list[dict[str, str]] = []

    def _upload_one(item: tuple[Path, str, int, str]) -> tuple[str, int]:
        fp, r2_key, sz, md5_hex = item
        data = fp.read_bytes()
        ct = _guess_content_type(fp)
        etag = client.put_bytes(
            r2_key,
            data,
            content_type=ct,
            metadata={"md5": md5_hex},
        )
        if etag and etag.lower() != md5_hex:
            raise RuntimeError(f"ETag mismatch for {r2_key}: expected {md5_hex}, got {etag}")
        return r2_key, sz

    if to_upload:
        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            futs = {pool.submit(_upload_one, item): item for item in to_upload}
            for fut in as_completed(futs):
                item = futs[fut]
                try:
                    _, sz = fut.result()
                    uploaded_files += 1
                    uploaded_bytes += sz
                except Exception as exc:
                    failed.append({"key": item[1], "error": str(exc)})

    if failed:
        raise RuntimeError(f"Media sync failed on {len(failed)} file(s): {failed[:5]}")

    now = dt.datetime.now(dt.timezone.utc)
    manifest = {
        "bucket": client.bucket,
        "prefix": clean_prefix,
        "synced_at": now.isoformat(),
        "host": socket.gethostname(),
        "subdirs": [s.strip().strip("/") for s in subdirs if s.strip().strip("/")],
        "total_local_files": total_files,
        "total_local_bytes": total_bytes,
        "uploaded_files": uploaded_files,
        "uploaded_bytes": uploaded_bytes,
        "skipped_files": skipped_files,
        "skipped_bytes": skipped_bytes,
        "by_dir": by_dir,
        "sample_keys": sample_keys,
        "duration_sec": round(time.monotonic() - t0, 2),
    }
    client.put_bytes(
        f"{clean_prefix}/latest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
        content_type="application/json",
    )
    return manifest


def run_verify_latest(
    client: R2Client,
    db_prefix: str,
    media_prefix: str,
    media_root: Path | None = None,
) -> dict[str, object]:
    clean_db = db_prefix.strip("/")
    manifest_bytes, _ = client.get_bytes(f"{clean_db}/latest.json")
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    key = str(manifest["key"])
    if not key.startswith(f"{clean_db}/") or ".." in Path(key).parts:
        raise RuntimeError(f"Unsafe DB backup key outside prefix '{clean_db}/': {key}")

    gz_data, headers = client.get_bytes(key)
    actual_gz_sha = hashlib.sha256(gz_data).hexdigest()
    if actual_gz_sha != manifest["gz_sha256"]:
        raise RuntimeError(f"Gzip SHA-256 mismatch: expected {manifest['gz_sha256']}, got {actual_gz_sha}")
    meta_sha = headers.get("x-amz-meta-sha256")
    if meta_sha and meta_sha != actual_gz_sha:
        raise RuntimeError(f"R2 metadata SHA-256 mismatch: {meta_sha} != {actual_gz_sha}")

    with tempfile.TemporaryDirectory(prefix="qmart-r2-verify-") as tmpdir:
        restored = Path(tmpdir) / "restored.sqlite"
        raw_bytes = gzip.decompress(gz_data)
        actual_raw_sha = hashlib.sha256(raw_bytes).hexdigest()
        if actual_raw_sha != manifest["raw_sha256"]:
            raise RuntimeError(
                f"Restored SQLite SHA-256 mismatch: expected {manifest['raw_sha256']}, got {actual_raw_sha}"
            )
        restored.write_bytes(raw_bytes)

        conn = sqlite3.connect(str(restored))
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            conn.close()
        if integrity != "ok":
            raise RuntimeError(f"Restored DB integrity_check failed: {integrity}")
        counts = _collect_table_counts(restored)

    result: dict[str, object] = {
        "db_verified": True,
        "db_key": key,
        "gz_bytes": len(gz_data),
        "raw_bytes": len(raw_bytes),
        "gz_sha256": actual_gz_sha,
        "raw_sha256": actual_raw_sha,
        "integrity_check": integrity,
        "app_listings": counts.get("app_listings"),
        "app_releases": counts.get("app_releases"),
        "users": counts.get("users"),
        "explore_cards": counts.get("explore_cards"),
        "app_claim_requests": counts.get("app_claim_requests"),
        "email_delivery_logs": counts.get("email_delivery_logs"),
    }

    # Verify media backup manifest & spot-check objects safely within `media_root`.
    clean_media = media_prefix.strip("/")
    media_root_resolved = media_root.resolve() if media_root is not None else None
    try:
        m_bytes, _ = client.get_bytes(f"{clean_media}/latest.json")
        m_manifest = json.loads(m_bytes.decode("utf-8"))
        spot_checked = 0
        for sk in list(m_manifest.get("sample_keys") or [])[:3]:
            sk_str = str(sk)
            if not sk_str.startswith(f"{clean_media}/"):
                raise RuntimeError(f"Unsafe media sample key outside prefix: {sk_str}")
            obj_bytes, obj_hdrs = client.get_bytes(sk_str)
            md5_actual = hashlib.md5(obj_bytes).hexdigest()
            meta_md5 = (obj_hdrs.get("x-amz-meta-md5") or "").lower()
            if meta_md5 and meta_md5 != md5_actual:
                raise RuntimeError(f"Media MD5 mismatch for {sk_str}: {meta_md5} != {md5_actual}")
            if media_root_resolved is not None:
                rel = sk_str.removeprefix(f"{clean_media}/").lstrip("/")
                local_fp = (media_root_resolved / rel).resolve()
                try:
                    local_fp.relative_to(media_root_resolved)
                except ValueError as exc:
                    raise RuntimeError(f"Unsafe sample key escaping media_root: {sk_str}") from exc
                if local_fp.is_file() and _file_md5_hex(local_fp) != md5_actual:
                    raise RuntimeError(f"Media R2 vs local mismatch for {sk_str}")
            spot_checked += 1
        result["media_verified"] = True
        result["media_total_files"] = m_manifest.get("total_local_files")
        result["media_total_bytes"] = m_manifest.get("total_local_bytes")
        result["media_by_dir"] = m_manifest.get("by_dir")
        result["media_spot_checked"] = spot_checked
    except RuntimeError as exc:
        if "HTTP 404" in str(exc):
            result["media_verified"] = False
        else:
            raise

    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup Qmart SQLite DB & app media to Cloudflare R2.")
    parser.add_argument("--verify-latest", action="store_true", help="Download and verify latest DB & media backup from R2")
    parser.add_argument("--db-only", action="store_true", help="Only back up SQLite database")
    parser.add_argument("--media-only", action="store_true", help="Only incrementally sync media images")
    args = parser.parse_args()

    client = R2Client(
        endpoint=_require_env("R2_ENDPOINT"),
        bucket=os.environ.get("R2_BUCKET", "qmart").strip() or "qmart",
        access_key=_require_env("R2_ACCESS_KEY_ID"),
        secret_key=_require_env("R2_SECRET_ACCESS_KEY"),
    )
    db_prefix = os.environ.get("R2_PREFIX", "backups/sqlite").strip() or "backups/sqlite"
    media_prefix = os.environ.get("R2_MEDIA_PREFIX", "backups/media").strip() or "backups/media"
    media_root = Path(os.environ.get("QMART_MEDIA_DIR", str(DEFAULT_DATA_DIR / "uploads"))).resolve()

    if args.verify_latest:
        res = run_verify_latest(client, db_prefix, media_prefix, media_root=media_root)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    out: dict[str, object] = {}
    if not args.media_only:
        db_path = Path(os.environ.get("QMART_DB_PATH", str(DEFAULT_DATA_DIR / "qmart.db"))).resolve()
        retention_days = max(1, int(os.environ.get("R2_RETENTION_DAYS", "30")))
        min_keep = max(1, int(os.environ.get("R2_MIN_KEEP", "12")))
        out["sqlite"] = run_backup(client, db_path, db_prefix, retention_days, min_keep)

    if not args.db_only:
        subdirs = [
            s.strip()
            for s in os.environ.get("R2_MEDIA_SUBDIRS", "apps,banners,explore,icons").split(",")
            if s.strip()
        ]
        workers = max(1, int(os.environ.get("R2_MEDIA_WORKERS", "8")))
        out["media"] = run_media_sync(client, media_root, media_prefix, subdirs, workers=workers)

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
