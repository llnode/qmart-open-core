"""RFC 8291 WebPush (VAPID) and HarmonyOS MeoW push dispatch & update notification service.

Security & Open Core invariants:
  - WebPush SSRF protection (`A2-02`): `validate_webpush_endpoint()` requires `https://`,
    rejects embedded URL credentials (`user:pass@`), resolves target hostnames via DNS,
    and blocks loopback, RFC 1918 private, link-local (169.254.0.0/16, fe80::/10),
    multicast, reserved, and non-global IP addresses. Enforced both on subscription and
    immediately before outbound dispatch (defending against DNS rebinding), with an
    explicit 8-second HTTP timeout.
  - Published-only alerts & Open Core deep links (`A2-09`, `A6-13`):
    `notify_subscribers_of_app_update()` refuses unpublished/taken-down apps and emits
    `config.APP_DEEP_LINK_SCHEME` (`qmart-opencore://` in Open Core).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import logging
import re
import socket
import threading
from typing import Any
from urllib.parse import quote, urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

try:
    import requests as _requests

    _RequestsSessionBase: type = _requests.Session
except ImportError:  # pragma: no cover
    _requests = None  # type: ignore[assignment]
    _RequestsSessionBase = object

from . import config as _config
from .config import MEOW_API_BASE, PUBLIC_BASE_URL, SECRET_KEY, VAPID_KEYS_FILE, VAPID_SUBJECT
from .models import AppListing, PushSubscription, utcnow

logger = logging.getLogger("qmart.push")
_vapid_lock = threading.Lock()
_vapid_cache: dict[str, str] | None = None
_MEOW_INVALID_CHARS_RE = re.compile(r"[/\\?#\s\x00-\x1f\x7f]")
_NUMERIC_IPV4_LABEL_RE = re.compile(r"^(?:0x[0-9a-f]+|[0-9]+)$", re.I)
_WEBPUSH_TIMEOUT_SEC = 8


def _is_public_global_ip(raw_ip: str) -> bool:
    """Return True iff `raw_ip` is a routable public global IP (rejecting private/loopback/link-local/metadata)."""
    try:
        addr = ipaddress.ip_address(raw_ip)
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    if (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
        or not addr.is_global
    ):
        return False
    return True


def validate_webpush_endpoint(endpoint: str | None) -> str:
    """Validate a WebPush endpoint URL strictly against SSRF (A2-02).

    Requires `https://`, forbids embedded userinfo, rejects local/internal hostnames
    and ambiguous octal/hex/leading-zero/shorthand numeric IPv4 literals, restricts
    ports to 443/8443, and verifies every DNS-resolved IP address is publicly routable
    (blocking loopback, RFC 1918, cloud IMDS 169.254.169.254, IPv6 link-local, etc.).
    """
    cleaned = (endpoint or "").strip()
    if not cleaned:
        raise ValueError("WebPush endpoint 不能为空")
    try:
        parsed = urlparse(cleaned)
        raw_port = parsed.port
    except ValueError as exc:
        raise ValueError("WebPush endpoint 格式无效") from exc

    if (parsed.scheme or "").lower() != "https":
        raise ValueError("WebPush endpoint 必须使用 https:// 协议")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("WebPush endpoint 不允许包含认证凭据")
    hostname = (parsed.hostname or "").strip().lower()
    host_check = hostname.rstrip(".")
    if not host_check or host_check == "localhost" or host_check.endswith((".local", ".localhost", ".internal")):
        raise ValueError("WebPush endpoint 主机名不被允许")
    port = 443 if raw_port is None else raw_port
    if port not in (443, 8443):
        # Standard WebPush services use HTTPS on 443 (or 8443); reject `:0` and arbitrary internal ports.
        raise ValueError("WebPush endpoint 端口不被允许")

    # Reject ambiguous octal/hex/leading-zero/shorthand numeric IPv4 representations
    # (e.g. `0177.0.0.1`, `0x7f.0.0.1`, `0x7f000001`, `2130706433`, `127.1`) before DNS resolution.
    labels = host_check.split(".")
    if labels and all(_NUMERIC_IPV4_LABEL_RE.fullmatch(lbl) for lbl in labels):
        has_ambiguous_label = any(
            lbl.lower().startswith("0x") or (len(lbl) > 1 and lbl.startswith("0"))
            for lbl in labels
        )
        if len(labels) != 4 or has_ambiguous_label:
            raise ValueError("WebPush endpoint 主机名包含不允许的数字或进制 IP 表示")
        try:
            ipaddress.IPv4Address(host_check)
        except ValueError as exc:
            raise ValueError("WebPush endpoint IP 地址格式无效") from exc

    if ":" in host_check:
        try:
            ipaddress.IPv6Address(host_check)
        except ValueError as exc:
            raise ValueError("WebPush endpoint IPv6 地址格式无效") from exc

    # Reject literal non-public IP addresses immediately before DNS resolution.
    try:
        ipaddress.ip_address(host_check)
        if not _is_public_global_ip(host_check):
            raise ValueError("WebPush endpoint 指向受限或内网 IP 地址")
        return cleaned
    except ValueError as exc:
        if "受限" in str(exc):
            raise

    try:
        infos = socket.getaddrinfo(host_check, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError("WebPush endpoint 主机名解析失败") from exc
    if not infos:
        raise ValueError("WebPush endpoint 主机名未解析到有效地址")

    for _family, _socktype, _proto, _canonname, sockaddr in infos:
        resolved_ip = str(sockaddr[0])
        if not _is_public_global_ip(resolved_ip):
            raise ValueError("WebPush endpoint 解析到受限或内网 IP 地址")

    return cleaned


_validate_webpush_endpoint = validate_webpush_endpoint


class _NoRedirectWebPushSession(_RequestsSessionBase):  # type: ignore[misc,valid-type]
    """Hardened requests.Session for WebPush dispatch that forbids redirects and re-validates SSRF per hop."""

    def send(self, request: Any, **kwargs: Any) -> Any:
        kwargs["allow_redirects"] = False
        validate_webpush_endpoint(getattr(request, "url", None))
        return super().send(request, **kwargs)  # type: ignore[misc]

    def resolve_redirects(self, *args: Any, **kwargs: Any) -> Any:
        raise ValueError("Redirects are forbidden for WebPush endpoints")


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def ensure_vapid_keys() -> dict[str, str]:
    """Return persistent {'public_key': b64url_65B, 'private_pem': pem_str}, generating once if needed."""
    global _vapid_cache
    with _vapid_lock:
        if _vapid_cache is not None:
            return _vapid_cache
        if VAPID_KEYS_FILE.exists():
            try:
                loaded = json.loads(VAPID_KEYS_FILE.read_text(encoding="utf-8"))
                if loaded.get("public_key") and loaded.get("private_pem"):
                    _vapid_cache = {
                        "public_key": str(loaded["public_key"]),
                        "private_pem": str(loaded["private_pem"]),
                    }
                    return _vapid_cache
            except Exception as exc:
                logger.warning("Failed reading VAPID keys file, regenerating: %s", exc)

        # Generate P-256 EC keypair via cryptography (shipped with pywebpush)
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec

        priv = ec.generate_private_key(ec.SECP256R1())
        pub_bytes = priv.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        priv_pem = priv.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        ).decode("utf-8")

        keys = {"public_key": _b64url(pub_bytes), "private_pem": priv_pem}
        VAPID_KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)
        VAPID_KEYS_FILE.write_text(json.dumps(keys, indent=2), encoding="utf-8")
        try:
            VAPID_KEYS_FILE.chmod(0o600)
        except OSError:
            pass
        _vapid_cache = keys
        return keys


def send_webpush_payload(sub: PushSubscription, payload: dict[str, Any]) -> tuple[bool, str]:
    """Send an encrypted WebPush message to a single subscription. Returns (ok, error_detail)."""
    if sub.channel != "webpush" or not sub.endpoint or not sub.p256dh or not sub.auth:
        return False, "not_webpush_subscription"
    # Re-validate right before dispatch to defend against DNS rebinding and legacy stored SSRF URLs.
    try:
        safe_endpoint = validate_webpush_endpoint(sub.endpoint)
    except ValueError as exc:
        logger.warning("Blocked unsafe WebPush endpoint for client %s: %s", sub.client_id, exc)
        return False, "invalid_endpoint"
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return False, "pywebpush_not_installed"

    try:
        keys = ensure_vapid_keys()
        session = _NoRedirectWebPushSession()
        try:
            webpush(
                subscription_info={
                    "endpoint": safe_endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=json.dumps(payload, ensure_ascii=False),
                vapid_private_key=keys["private_pem"],
                vapid_claims={"sub": VAPID_SUBJECT},
                ttl=3600,
                timeout=_WEBPUSH_TIMEOUT_SEC,
                requests_session=session,
            )
        finally:
            close_fn = getattr(session, "close", None)
            if callable(close_fn):
                close_fn()
        return True, ""
    except WebPushException as exc:
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        if status_code in (404, 410):
            return False, f"gone:{status_code}"
        logger.warning("WebPush dispatch error (status=%s) for client %s: %s", status_code, sub.client_id, exc)
        return False, f"webpush_error:{status_code or 'upstream'}"
    except Exception as exc:
        logger.warning("WebPush unexpected error for client %s: %s", sub.client_id, exc)
        return False, "webpush_dispatch_failed"


def validate_meow_nickname(raw: str) -> str:
    """Validate and normalize a MeoW nickname (no slashes, whitespace, query chars, or path traversal)."""
    nick = (raw or "").strip()
    if not nick:
        raise ValueError("请输入你的 MeoW 昵称")
    if len(nick) > 64:
        raise ValueError("MeoW 昵称长度不能超过 64 个字符")
    if ".." in nick or _MEOW_INVALID_CHARS_RE.search(nick):
        raise ValueError("MeoW 昵称不能包含空格、斜杠（/）或特殊路径字符")
    return nick


def hash_meow_challenge_code(client_id: str, nickname: str, code: str) -> str:
    msg = f"meow:{client_id.strip()}:{nickname.strip()}:{code.strip()}".encode("utf-8")
    return hmac.new(SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def send_meow_payload(
    nickname: str,
    *,
    title: str,
    msg: str,
    url: str | None = None,
    category: str = "Qmart",
    img_url: str | None = None,
) -> tuple[bool, str]:
    """Send a push notification via MeoW REST API (https://api.chuckfang.com/{nickname})."""
    try:
        clean_nick = validate_meow_nickname(nickname)
    except ValueError as exc:
        return False, f"invalid_nickname:{exc}"

    target_url = f"{MEOW_API_BASE}/{quote(clean_nick, safe='')}"
    params: dict[str, str] = {}
    clean_cat = (category or "").strip()
    if clean_cat:
        params["category"] = clean_cat[:10]
    if img_url and img_url.startswith(("https://", "http://")):
        params["imgUrl"] = img_url

    body: dict[str, str] = {
        "title": (title or "Qmart")[:120],
        "msg": (msg or "").strip()[:1000],
    }
    allowed_url_prefixes = (
        "https://",
        "http://",
        "qmart://",
        "qmart-opencore://",
        f"{_config.APP_DEEP_LINK_SCHEME}://",
    )
    if url and url.startswith(allowed_url_prefixes):
        body["url"] = url

    try:
        with httpx.Client(timeout=10.0, follow_redirects=True) as client:
            resp = client.post(
                target_url,
                params=params or None,
                json=body,
                headers={"Content-Type": "application/json", "User-Agent": "Qmart-Push/1.0"},
            )
    except Exception as exc:
        logger.warning("MeoW push request error for %s: %s", clean_nick, exc)
        return False, f"network_error:{exc}"

    data: dict[str, Any] | None = None
    try:
        parsed = resp.json()
        if isinstance(parsed, dict):
            data = parsed
    except Exception:
        data = None

    biz_status: int | None = None
    biz_msg = ""
    if data is not None:
        raw_status = data.get("status", data.get("code"))
        if isinstance(raw_status, int):
            biz_status = raw_status
        elif isinstance(raw_status, str) and raw_status.isdigit():
            biz_status = int(raw_status)
        biz_msg = str(data.get("msg") or data.get("message") or "").strip()

    if resp.status_code == 429 or biz_status == 429:
        return False, f"rate_limited:{biz_msg or '429'}"
    if resp.status_code in (400, 404) or (biz_status is not None and biz_status in (400, 404)):
        return False, f"invalid_nickname:{biz_msg or resp.status_code}"
    if resp.status_code >= 400 or (biz_status is not None and biz_status not in (0, 200)):
        return False, f"meow_error:{biz_status or resp.status_code}:{biz_msg or resp.text[:160]}"
    return True, ""


def parse_watched_bundles(raw: str | None) -> dict[str, dict[str, Any]]:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return {str(k): (v if isinstance(v, dict) else {}) for k, v in data.items()}
    except Exception:
        pass
    return {}


def _semver_tuple(
    ver: str,
) -> tuple[tuple[int, ...], int, tuple[tuple[int, int, str], ...]]:
    """Parse a version string into a SemVer-ordered tuple where stable > prerelease.

    Returns `(core_tuple, release_rank, pre_tuple)`:
      - Stable releases use `release_rank = 1` and `pre_tuple = ()`.
      - Pre-releases use `release_rank = 0` and tokenized `pre_tuple`, ensuring
        `1.0.0 > 1.0.0-rc.1 > 1.0.0-beta.10 > 1.0.0-beta.2 > 1.0.0-alpha.1`.
    """
    cleaned = (ver or "").strip().lstrip("vV")
    if not cleaned:
        return ((0, 0, 0, 0), 0, ())
    # Ignore SemVer build metadata (+build.123) for precedence comparison.
    main_part = cleaned.split("+", 1)[0].strip()
    pre_str = ""
    if "-" in main_part:
        core_str, pre_str = main_part.split("-", 1)
    else:
        m = re.match(r"^(\d+(?:\.\d+)*)(.*)$", main_part)
        if m:
            core_str = m.group(1)
            pre_str = m.group(2).lstrip("._-").strip()
        else:
            core_str = main_part
    nums = [int(x) for x in re.findall(r"\d+", core_str)][:4]
    while len(nums) < 4:
        nums.append(0)
    core_tuple = tuple(nums)

    pre_clean = pre_str.strip()
    if not pre_clean:
        return (core_tuple, 1, ())

    pre_parts: list[tuple[int, int, str]] = []
    for tok in re.findall(r"\d+|[a-zA-Z]+", pre_clean):
        if tok.isdigit():
            pre_parts.append((0, int(tok), ""))
        else:
            pre_parts.append((1, 0, tok.lower()))
    return (core_tuple, 0, tuple(pre_parts))


def _is_newer_release(
    installed_code: int,
    installed_name: str,
    latest_code: int,
    latest_name: str,
) -> bool:
    if installed_code > 0 and latest_code > 0 and latest_code != installed_code:
        return latest_code > installed_code
    clean_inst = (installed_name or "").strip().lstrip("vV")
    clean_latest = (latest_name or "").strip().lstrip("vV")
    if clean_inst and clean_latest and clean_inst != clean_latest:
        return _semver_tuple(clean_latest) > _semver_tuple(clean_inst)
    # Explicit /push/watch opt-in without local installed version metadata
    if installed_code == 0 and not clean_inst and (latest_code > 0 or bool(clean_latest)):
        return True
    return False


def notify_subscribers_of_app_update(
    db: Session,
    app: AppListing,
    *,
    new_version: str,
    version_code: int,
    tag_name: str,
) -> int:
    """Dispatch WebPush & MeoW alerts ONLY for published apps to active subscribers watching this bundle."""
    if app.status != "published":
        return 0
    subs = db.scalars(
        select(PushSubscription)
        .where(PushSubscription.enabled.is_(True))
        .where(PushSubscription.channel.in_(["webpush", "meow"]))
    ).all()
    sent = 0
    now = utcnow()
    icon_full = (
        f"{PUBLIC_BASE_URL}{app.icon_url}"
        if app.icon_url and app.icon_url.startswith("/")
        else (app.icon_url or f"{PUBLIC_BASE_URL}/qmart-logo.png")
    )
    app_url = f"{PUBLIC_BASE_URL}/apps/{app.slug}"
    scheme = (_config.APP_DEEP_LINK_SCHEME or "qmart-opencore").strip()
    app_deep_link = f"{scheme}://app/{quote(app.slug, safe='')}"
    title = f"{app.name} 有新版本 v{new_version}"
    body_text = f"{app.name} 已更新至 v{new_version}（{tag_name}），点击前往 Qmart 查看更新。"
    payload = {
        "type": "app_update",
        "title": title,
        "body": body_text,
        "slug": app.slug,
        "bundle_name": app.bundle_name,
        "version_name": new_version,
        "version_code": version_code,
        "icon": icon_full,
        "url": app_url,
    }

    notified_meow_nicks: set[str] = set()

    for sub in subs:
        watched = parse_watched_bundles(sub.watched_bundles_json)
        # Notify ONLY when this subscriber tracks `app.bundle_name` (either via
        # `/push/sync-installed` or explicit `/push/watch` opt-in) AND the newly
        # published release is newer than the tracked baseline version.
        entry = watched.get(app.bundle_name)
        if entry is None:
            continue
        inst_code = int(entry.get("version_code") or 0)
        inst_name = str(entry.get("version_name") or "").strip()
        if not _is_newer_release(inst_code, inst_name, int(version_code or 0), new_version):
            continue

        if sub.channel == "webpush":
            ok, err = send_webpush_payload(sub, payload)
            if ok:
                sub.last_notified_at = now
                sent += 1
            elif err.startswith("gone:"):
                sub.enabled = False
        elif sub.channel == "meow":
            nick = (sub.meow_nickname or "").strip()
            if not sub.meow_verified or not nick:
                continue
            if nick in notified_meow_nicks:
                sub.last_notified_at = now
                continue
            ok, err = send_meow_payload(
                nick,
                title=title,
                msg=body_text,
                url=app_deep_link,
                category="Qmart更新",
                img_url=icon_full,
            )
            if ok:
                notified_meow_nicks.add(nick)
                sub.last_notified_at = now
                sent += 1
            elif err.startswith("invalid_nickname:"):
                sub.enabled = False
    if subs:
        db.commit()
    return sent
