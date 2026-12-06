"""RFC 8291 WebPush (VAPID) and HarmonyOS MeoW push dispatch & update notification service."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import re
import threading
from typing import Any
from urllib.parse import quote

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import MEOW_API_BASE, PUBLIC_BASE_URL, SECRET_KEY, VAPID_KEYS_FILE, VAPID_SUBJECT
from .models import AppListing, PushSubscription, utcnow

logger = logging.getLogger("qmart.push")
_vapid_lock = threading.Lock()
_vapid_cache: dict[str, str] | None = None
_MEOW_INVALID_CHARS_RE = re.compile(r"[/\\?#\s\x00-\x1f\x7f]")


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
    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return False, "pywebpush_not_installed"

    try:
        keys = ensure_vapid_keys()
        webpush(
            subscription_info={
                "endpoint": sub.endpoint,
                "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
            },
            data=json.dumps(payload, ensure_ascii=False),
            vapid_private_key=keys["private_pem"],
            vapid_claims={"sub": VAPID_SUBJECT},
            ttl=3600,
        )
        return True, ""
    except WebPushException as exc:
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        if status_code in (404, 410):
            return False, f"gone:{status_code}"
        return False, f"webpush_error:{status_code or exc}"
    except Exception as exc:
        return False, str(exc)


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
    if url and url.startswith(("https://", "http://", "qmart://")):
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


def _semver_tuple(ver: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", ver or "")]
    return tuple(nums[:4]) if nums else (0,)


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
    return False


def notify_subscribers_of_app_update(
    db: Session,
    app: AppListing,
    *,
    new_version: str,
    version_code: int,
    tag_name: str,
) -> int:
    """Dispatch WebPush & MeoW alerts ONLY to active subscribers who have this app installed at an older version."""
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
    app_deep_link = f"qmart://app/{quote(app.slug, safe='')}"
    title = f"{app.name} 有新版本 v{new_version}"
    body_text = f"{app.name} 已更新至 v{new_version}（{tag_name}），点击前往 Qmart 更新安装。"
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
        # Strictly notify ONLY when this subscriber has actually installed `app.bundle_name`
        # AND the newly published release is newer than the installed version.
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
