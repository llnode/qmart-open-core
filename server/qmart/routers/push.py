"""Push notification subscription, MeoW challenge verification, update watch, and self-update router.

Security & Open Core invariants:
  - WebPush SSRF defense (`A2-02`): `subscribe_push()` validates endpoints strictly via
    `validate_webpush_endpoint()` (HTTPS only, no userinfo, DNS-resolved public IPs only),
    and `/push/test` returns generic safe errors without leaking internal stack/host details.
  - Rate-limit & quota hardening (`A2-12`, `A2-20`):
    - `/push/meow/challenge` enforces per-client, per-nickname, and per-IP cooldowns.
    - `/push/test` enforces a per-client cooldown.
    - `GET /api/v1/qmart/latest?refresh=true` enforces a 60-second minimum refresh cooldown.
  - Open Core regional & compliance controls (`A2-09`, `A5-11`, `A5-13`, `A6-13`):
    - `POST /api/v1/push/watch` lets Web and Native Open Core users explicitly watch/unwatch
      specific apps without local package scanning.
    - `/push/sync-installed` and `/push/test` enforce `resolve_request_edition`,
      `resolve_country_code`, and `evaluate_open_core_app`; unsigned download URLs are
      stripped (`asset_url=""`) on commercial HarmonyOS Open Core, and prereleases are
      skipped unless the caller already runs a prerelease.
"""
from __future__ import annotations

import hmac
import json
import logging
import re
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from .. import config as _config
from ..auth import require_admin
from ..config import (
    MEOW_API_BASE,
    MEOW_CHALLENGE_COOLDOWN_SEC,
    MEOW_CHALLENGE_TTL_SEC,
    PUBLIC_BASE_URL,
    VAPID_SUBJECT,
)
from ..database import get_db
from ..models import AppListing, PushSubscription, User, utcnow
from ..push_service import (
    _semver_tuple,
    ensure_vapid_keys,
    hash_meow_challenge_code,
    parse_watched_bundles,
    send_meow_payload,
    send_webpush_payload,
    validate_meow_nickname,
    validate_webpush_endpoint,
)
from ..region import (
    evaluate_open_core_app,
    extract_client_ip,
    resolve_country_code,
    resolve_request_edition,
)
from ..schemas import (
    AvailableUpdateItem,
    MeowChallengeOut,
    MeowChallengeRequest,
    MeowConfirmRequest,
    PushStatusOut,
    PushUnsubscribeRequest,
    PushWatchAppRequest,
    QmartLatestReleaseOut,
    SyncInstalledRequest,
    SyncInstalledResponse,
    VapidPublicKeyOut,
    WebPushSubscribeRequest,
)
from ..update_checker import get_qmart_latest_release, run_update_check_batch

router = APIRouter(tags=["push"])
logger = logging.getLogger("qmart.push.router")

_MEOW_MAX_VERIFY_ATTEMPTS = 5
_MEOW_IP_WINDOW_SEC = 600.0
_MEOW_IP_MAX_PER_WINDOW = 10
_TEST_PUSH_COOLDOWN_SEC = 15.0
_QMART_LATEST_REFRESH_COOLDOWN_SEC = 60.0
_BUNDLE_IN_CHUNK_SIZE = 50
_MAX_WATCHED_BUNDLES = 200
_PRERELEASE_MARKER_RE = re.compile(r"(?:alpha|beta|rc\d*|pre|canary|nightly|-dev)", re.I)

_RATE_LOCK = threading.Lock()
_MEOW_NICK_LAST_SENT: dict[str, float] = {}
_MEOW_IP_TIMESTAMPS: dict[str, list[float]] = {}
_TEST_PUSH_LAST_SENT: dict[str, float] = {}
_QMART_LATEST_LAST_REFRESH_MONO: float = 0.0


def _deep_link_scheme(is_open_core: bool) -> str:
    if is_open_core:
        scheme = (_config.APP_DEEP_LINK_SCHEME or "qmart-opencore").strip()
        return "qmart-opencore" if scheme == "qmart" else scheme
    return "qmart"


def _is_prerelease_version_string(ver: str | None) -> bool:
    return bool(_PRERELEASE_MARKER_RE.search((ver or "").strip()))


def _consume_meow_challenge_quota(nickname: str, request: Request) -> None:
    """Atomically enforce and record per-nickname cooldown and per-IP burst cap under `_RATE_LOCK`.

    Recording timestamps BEFORE calling `send_meow_payload()` closes both concurrent flood
    races and unthrottled MeoW nickname enumeration via failed upstream lookups.
    """
    now_mono = time.monotonic()
    nick_key = nickname.strip().lower()
    ip_key = extract_client_ip(request) or (request.client.host if request.client else "") or "unknown"

    with _RATE_LOCK:
        if len(_MEOW_NICK_LAST_SENT) > 4096:
            cutoff_n = now_mono - max(60.0, float(MEOW_CHALLENGE_COOLDOWN_SEC) * 2)
            for k in [k for k, ts in _MEOW_NICK_LAST_SENT.items() if ts < cutoff_n]:
                _MEOW_NICK_LAST_SENT.pop(k, None)
        if len(_MEOW_IP_TIMESTAMPS) > 2048:
            cutoff_ip = now_mono - _MEOW_IP_WINDOW_SEC
            for k in [k for k, ts_list in _MEOW_IP_TIMESTAMPS.items() if not ts_list or ts_list[-1] < cutoff_ip]:
                _MEOW_IP_TIMESTAMPS.pop(k, None)

        if MEOW_CHALLENGE_COOLDOWN_SEC > 0:
            last_nick = _MEOW_NICK_LAST_SENT.get(nick_key)
            if last_nick is not None:
                elapsed = now_mono - last_nick
                if elapsed < MEOW_CHALLENGE_COOLDOWN_SEC:
                    wait_sec = max(1, int(MEOW_CHALLENGE_COOLDOWN_SEC - elapsed))
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=f"该 MeoW 昵称验证码发送过于频繁，请 {wait_sec} 秒后再试",
                    )

        cutoff_ip = now_mono - _MEOW_IP_WINDOW_SEC
        recent_ip = [ts for ts in _MEOW_IP_TIMESTAMPS.get(ip_key, []) if ts >= cutoff_ip]
        if len(recent_ip) >= _MEOW_IP_MAX_PER_WINDOW:
            _MEOW_IP_TIMESTAMPS[ip_key] = recent_ip
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="当前网络请求验证码过于频繁，请稍后再试",
            )

        _MEOW_NICK_LAST_SENT[nick_key] = now_mono
        recent_ip.append(now_mono)
        _MEOW_IP_TIMESTAMPS[ip_key] = recent_ip


def _enforce_test_push_cooldown(client_id: str, sub: PushSubscription) -> None:
    now_mono = time.monotonic()
    with _RATE_LOCK:
        if len(_TEST_PUSH_LAST_SENT) > 4096:
            cutoff = now_mono - _TEST_PUSH_COOLDOWN_SEC * 2
            for k in [k for k, ts in _TEST_PUSH_LAST_SENT.items() if ts < cutoff]:
                _TEST_PUSH_LAST_SENT.pop(k, None)
        last_mono = _TEST_PUSH_LAST_SENT.get(client_id)
        if last_mono is not None and (now_mono - last_mono) < _TEST_PUSH_COOLDOWN_SEC:
            wait_sec = max(1, int(_TEST_PUSH_COOLDOWN_SEC - (now_mono - last_mono)))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"测试推送发送过于频繁，请 {wait_sec} 秒后再试",
            )
    last_db = _as_utc(sub.last_notified_at)
    if last_db is not None:
        elapsed = (utcnow() - last_db).total_seconds()
        if 0 <= elapsed < _TEST_PUSH_COOLDOWN_SEC:
            wait_sec = max(1, int(_TEST_PUSH_COOLDOWN_SEC - elapsed))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"测试推送发送过于频繁，请 {wait_sec} 秒后再试",
            )


def _record_test_push_sent(client_id: str) -> None:
    with _RATE_LOCK:
        _TEST_PUSH_LAST_SENT[client_id] = time.monotonic()


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _endpoint_host(endpoint: str | None) -> str:
    if not endpoint:
        return ""
    try:
        return urlparse(endpoint).netloc or ""
    except Exception:
        return ""


def _serialize_push_status(sub: PushSubscription | None, client_id: str) -> PushStatusOut:
    if sub is None:
        return PushStatusOut(configured=False, client_id=client_id)
    watched = parse_watched_bundles(sub.watched_bundles_json)
    if sub.channel == "webpush":
        configured = bool(sub.endpoint)
        host = _endpoint_host(sub.endpoint)
    elif sub.channel == "meow":
        configured = bool(sub.meow_verified and sub.meow_nickname)
        host = _endpoint_host(MEOW_API_BASE) if configured else ""
    else:
        configured = True
        host = ""
    return PushStatusOut(
        configured=configured,
        client_id=sub.client_id,
        channel=sub.channel,
        enabled=sub.enabled,
        endpoint_host=host,
        meow_nickname=sub.meow_nickname or "",
        meow_verified=bool(sub.meow_verified and sub.meow_nickname),
        watched_count=len(watched),
        last_notified_at=sub.last_notified_at,
    )


def _build_filtered_watched_map(
    db: Session,
    installed_items: list,
    *,
    is_open_core: bool,
    user_country: str,
    os_family: str,
) -> dict[str, dict[str, object]]:
    """Build a bounded watched-bundle map, skipping catalog-ineligible apps in Open Core mode."""
    raw_map: dict[str, dict[str, object]] = {
        item.bundle_name.strip(): {
            "version_code": int(item.version_code or 0),
            "version_name": item.version_name.strip(),
        }
        for item in installed_items
        if item.bundle_name.strip()
    }
    if len(raw_map) > _MAX_WATCHED_BUNDLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"最多可同时关注 {_MAX_WATCHED_BUNDLES} 款应用更新",
        )
    if not is_open_core or not raw_map:
        return raw_map

    bundles = list(raw_map.keys())
    catalog_by_bundle: dict[str, list[AppListing]] = {}
    for i in range(0, len(bundles), _BUNDLE_IN_CHUNK_SIZE):
        chunk = bundles[i : i + _BUNDLE_IN_CHUNK_SIZE]
        rows = db.scalars(
            select(AppListing)
            .options(selectinload(AppListing.releases))
            .where(AppListing.bundle_name.in_(chunk))
        ).all()
        for app_row in rows:
            catalog_by_bundle.setdefault(app_row.bundle_name, []).append(app_row)

    filtered: dict[str, dict[str, object]] = {}
    for bname, meta in raw_map.items():
        matched = catalog_by_bundle.get(bname)
        if not matched:
            # Bundle not indexed in Qmart catalog; cannot match any ineligible catalog entry.
            filtered[bname] = meta
            continue
        if any(
            a.status == "published" and evaluate_open_core_app(a, user_country, os_family=os_family)[0]
            for a in matched
        ):
            filtered[bname] = meta
    return filtered


def _has_newer_version(
    installed_code: int,
    installed_name: str,
    latest_code: int,
    latest_name: str,
) -> bool:
    if installed_code > 0 and latest_code > 0 and latest_code != installed_code:
        return latest_code > installed_code
    if installed_name and latest_name and installed_name.strip().lstrip("vV") != latest_name.strip().lstrip("vV"):
        return _semver_tuple(latest_name) > _semver_tuple(installed_name)
    return False


@router.get("/api/v1/push/vapid-public-key", response_model=VapidPublicKeyOut)
def get_vapid_public_key() -> VapidPublicKeyOut:
    keys = ensure_vapid_keys()
    return VapidPublicKeyOut(public_key=keys["public_key"], subject=VAPID_SUBJECT)


@router.get("/api/v1/push/status", response_model=PushStatusOut)
def get_push_status(
    client_id: str = Query(..., min_length=4, max_length=128),
    db: Session = Depends(get_db),
) -> PushStatusOut:
    cid = client_id.strip()
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    return _serialize_push_status(sub, cid)


@router.post("/api/v1/push/subscribe", response_model=PushStatusOut, status_code=status.HTTP_201_CREATED)
def subscribe_push(
    payload: WebPushSubscribeRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> PushStatusOut:
    cid = payload.client_id.strip()
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))

    validated_endpoint: str | None = None
    if payload.channel == "webpush":
        try:
            validated_endpoint = validate_webpush_endpoint(payload.endpoint)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        if not payload.p256dh or not payload.auth:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="缺少 WebPush 加密密钥 (p256dh / auth)")
    elif payload.channel == "meow":
        requested_nick = (payload.meow_nickname or "").strip()
        if sub is None or not sub.meow_verified or not sub.meow_nickname:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请先通过 MeoW 验证码校验后再开启 MeoW 推送",
            )
        if requested_nick and requested_nick != sub.meow_nickname:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="更换 MeoW 昵称需重新发送验证码校验",
            )

    watched_map: dict[str, dict[str, object]] | None = None
    if payload.installed is not None:
        watched_map = _build_filtered_watched_map(
            db,
            payload.installed,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
        )

    now = utcnow()
    if sub is None:
        sub = PushSubscription(
            client_id=cid,
            channel=payload.channel,
            endpoint=validated_endpoint if payload.channel == "webpush" else None,
            p256dh=payload.p256dh.strip() if payload.p256dh else None,
            auth=payload.auth.strip() if payload.auth else None,
            device_name=payload.device_name.strip(),
            enabled=payload.enabled,
            created_at=now,
            updated_at=now,
        )
        db.add(sub)
    else:
        sub.channel = payload.channel
        if payload.channel == "webpush":
            sub.endpoint = validated_endpoint
        elif payload.endpoint is not None and not payload.endpoint.strip():
            sub.endpoint = None
        if payload.p256dh is not None:
            sub.p256dh = payload.p256dh.strip()
        if payload.auth is not None:
            sub.auth = payload.auth.strip()
        if payload.device_name:
            sub.device_name = payload.device_name.strip()
        sub.enabled = payload.enabled
        sub.updated_at = now

    if watched_map is not None:
        sub.watched_bundles_json = json.dumps(watched_map, ensure_ascii=False)

    db.commit()
    db.refresh(sub)
    return _serialize_push_status(sub, cid)


@router.post("/api/v1/push/meow/challenge", response_model=MeowChallengeOut)
def request_meow_challenge(
    payload: MeowChallengeRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MeowChallengeOut:
    """Send a 6-digit verification code to a MeoW nickname before binding it to this client."""
    cid = payload.client_id.strip()
    try:
        nickname = validate_meow_nickname(payload.nickname)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    now = utcnow()
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    if sub is not None and MEOW_CHALLENGE_COOLDOWN_SEC > 0:
        last_sent = _as_utc(sub.meow_challenge_sent_at)
        if last_sent is not None:
            elapsed = (now - last_sent).total_seconds()
            if elapsed < MEOW_CHALLENGE_COOLDOWN_SEC:
                wait_sec = max(1, int(MEOW_CHALLENGE_COOLDOWN_SEC - elapsed))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"验证码发送过于频繁，请 {wait_sec} 秒后再试",
                )

    _consume_meow_challenge_quota(nickname, request)

    code = f"{secrets.randbelow(1_000_000):06d}"
    ok, err = send_meow_payload(
        nickname,
        title="Qmart 推送验证码",
        msg=f"你的 Qmart MeoW 绑定验证码为：{code}（10 分钟内有效）。如非本人操作请忽略。",
        category="Qmart验证",
        img_url=f"{PUBLIC_BASE_URL}/qmart-logo.png",
    )
    if not ok:
        if err.startswith("invalid_nickname:"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="MeoW 昵称不存在或格式无效，请核对 MeoW App 内的完整昵称后重试",
            )
        if err.startswith("rate_limited:"):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="MeoW 推送频率受限，请稍后再试",
            )
        logger.warning("MeoW challenge send failed for %s: %s", nickname, err)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="MeoW 验证码发送失败，请稍后重试",
        )

    code_hash = hash_meow_challenge_code(cid, nickname, code)
    expires_at = now + timedelta(seconds=MEOW_CHALLENGE_TTL_SEC)
    if sub is None:
        sub = PushSubscription(
            client_id=cid,
            channel="native",
            device_name=payload.device_name.strip(),
            enabled=False,
            meow_pending_nickname=nickname,
            meow_challenge_code_hash=code_hash,
            meow_challenge_expires_at=expires_at,
            meow_challenge_sent_at=now,
            meow_challenge_attempts=0,
            created_at=now,
            updated_at=now,
        )
        db.add(sub)
    else:
        sub.meow_pending_nickname = nickname
        sub.meow_challenge_code_hash = code_hash
        sub.meow_challenge_expires_at = expires_at
        sub.meow_challenge_sent_at = now
        sub.meow_challenge_attempts = 0
        if payload.device_name:
            sub.device_name = payload.device_name.strip()
        sub.updated_at = now

    db.commit()
    return MeowChallengeOut(
        ok=True,
        client_id=cid,
        nickname=nickname,
        expires_in_sec=MEOW_CHALLENGE_TTL_SEC,
        message="验证码已发送到 MeoW，10 分钟内有效",
    )


@router.post("/api/v1/push/meow/confirm", response_model=PushStatusOut)
def confirm_meow_challenge(
    payload: MeowConfirmRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> PushStatusOut:
    """Confirm the 6-digit MeoW verification code and switch/activate MeoW update push."""
    cid = payload.client_id.strip()
    code = payload.code.strip()
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    if sub is None or not sub.meow_pending_nickname or not sub.meow_challenge_code_hash:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请先输入 MeoW 昵称并发送验证码",
        )

    now = utcnow()
    expires_at = _as_utc(sub.meow_challenge_expires_at)
    if expires_at is None or now > expires_at:
        sub.meow_challenge_code_hash = None
        sub.meow_pending_nickname = None
        sub.meow_challenge_expires_at = None
        sub.updated_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码已过期，请重新发送验证码",
        )

    if sub.meow_challenge_attempts >= _MEOW_MAX_VERIFY_ATTEMPTS:
        sub.meow_challenge_code_hash = None
        sub.meow_pending_nickname = None
        sub.meow_challenge_expires_at = None
        sub.updated_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误次数过多，请重新发送验证码",
        )

    expected = hash_meow_challenge_code(cid, sub.meow_pending_nickname, code)
    if not hmac.compare_digest(expected, sub.meow_challenge_code_hash):
        sub.meow_challenge_attempts = int(sub.meow_challenge_attempts or 0) + 1
        sub.updated_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="验证码错误，请核对 MeoW 中的 6 位验证码后重试",
        )

    watched_map: dict[str, dict[str, object]] | None = None
    if payload.installed is not None:
        watched_map = _build_filtered_watched_map(
            db,
            payload.installed,
            is_open_core=is_open_core,
            user_country=user_country,
            os_family=os_family,
        )

    sub.channel = "meow"
    sub.meow_nickname = sub.meow_pending_nickname
    sub.meow_verified = True
    sub.meow_pending_nickname = None
    sub.meow_challenge_code_hash = None
    sub.meow_challenge_expires_at = None
    sub.meow_challenge_attempts = 0
    sub.enabled = payload.enabled
    if payload.device_name:
        sub.device_name = payload.device_name.strip()
    if watched_map is not None:
        sub.watched_bundles_json = json.dumps(watched_map, ensure_ascii=False)
    sub.updated_at = now
    db.commit()
    db.refresh(sub)
    return _serialize_push_status(sub, cid)


@router.post("/api/v1/push/unsubscribe", response_model=PushStatusOut)
def unsubscribe_push(
    payload: PushUnsubscribeRequest,
    db: Session = Depends(get_db),
) -> PushStatusOut:
    cid = payload.client_id.strip()
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    if sub is not None:
        db.delete(sub)
        db.commit()
    return PushStatusOut(configured=False, client_id=cid, enabled=False)


@router.post("/api/v1/push/watch", response_model=PushStatusOut)
def watch_or_unwatch_app(
    payload: PushWatchAppRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> PushStatusOut:
    """Explicit opt-in per-app update watch/unwatch for Web & Native Open Core (no local scanning required)."""
    cid = payload.client_id.strip()
    target_key = payload.slug_or_bundle.strip()
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""

    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    now = utcnow()

    if payload.action == "unwatch":
        if sub is None:
            return PushStatusOut(configured=False, client_id=cid, enabled=False)
        # Look up AppListing WITHOUT `status == "published"` or regional gating so users can
        # ALWAYS remove a taken-down, unpublished, or region-removed app from their watchlist.
        any_apps = db.scalars(
            select(AppListing).where(
                or_(AppListing.slug == target_key, AppListing.bundle_name == target_key)
            )
        ).all()
        watched = parse_watched_bundles(sub.watched_bundles_json)
        removed = False
        for matched_app in any_apps:
            if matched_app.bundle_name in watched:
                watched.pop(matched_app.bundle_name, None)
                removed = True
        if target_key in watched:
            watched.pop(target_key, None)
            removed = True
        if removed:
            sub.watched_bundles_json = json.dumps(watched, ensure_ascii=False)
            sub.updated_at = now
            db.commit()
            db.refresh(sub)
        return _serialize_push_status(sub, cid)

    # action == "watch"
    app = db.scalar(
        select(AppListing)
        .options(selectinload(AppListing.releases))
        .where(AppListing.status == "published")
        .where(or_(AppListing.slug == target_key, AppListing.bundle_name == target_key))
        .limit(1)
    )
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到已发布的应用")
    if is_open_core and not evaluate_open_core_app(app, user_country, os_family=os_family)[0]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="该应用在当前区域暂无可用的 AppGallery / AppTest 渠道",
        )

    if sub is None:
        sub = PushSubscription(
            client_id=cid,
            channel="native",
            device_name="",
            watched_bundles_json="{}",
            enabled=True,
            created_at=now,
            updated_at=now,
        )
        db.add(sub)
        db.flush()

    watched = parse_watched_bundles(sub.watched_bundles_json)
    if app.bundle_name not in watched and len(watched) >= _MAX_WATCHED_BUNDLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"最多可同时关注 {_MAX_WATCHED_BUNDLES} 款应用更新",
        )

    ver_code = int(payload.version_code or 0)
    ver_name = payload.version_name.strip()
    if ver_code == 0 and not ver_name and app.releases:
        # Record current baseline release so alerts trigger on the NEXT update.
        stable = next((r for r in app.releases if not r.is_prerelease), app.releases[0])
        ver_code = int(stable.version_code or 0)
        ver_name = stable.version_name or ""

    watched[app.bundle_name] = {
        "version_code": ver_code,
        "version_name": ver_name,
        "explicit_watch": True,
    }
    sub.watched_bundles_json = json.dumps(watched, ensure_ascii=False)
    sub.updated_at = now
    db.commit()
    db.refresh(sub)
    return _serialize_push_status(sub, cid)


@router.post("/api/v1/push/test")
def send_test_push(
    payload: PushUnsubscribeRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    cid = payload.client_id.strip()
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到有效的推送订阅")

    _enforce_test_push_cooldown(cid, sub)

    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    scheme = _deep_link_scheme(is_open_core)

    if sub.channel == "meow":
        if not sub.meow_verified or not sub.meow_nickname:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MeoW 尚未完成验证绑定")
        # Pick a regionally eligible watched or featured app so test push respects Open Core boundaries.
        test_deep_link = f"{scheme}://home"
        watched = parse_watched_bundles(sub.watched_bundles_json)
        target_app: AppListing | None = None
        if watched:
            watched_candidates = db.scalars(
                select(AppListing)
                .options(selectinload(AppListing.releases))
                .where(AppListing.status == "published")
                .where(AppListing.bundle_name.in_(list(watched.keys())[:_BUNDLE_IN_CHUNK_SIZE]))
                .limit(20)
            ).all()
            for cand in watched_candidates:
                if not is_open_core or evaluate_open_core_app(cand, user_country, os_family=os_family)[0]:
                    target_app = cand
                    break
        if target_app is None:
            featured_candidates = db.scalars(
                select(AppListing)
                .options(selectinload(AppListing.releases))
                .where(AppListing.status == "published")
                .order_by(AppListing.is_featured.desc(), AppListing.download_count.desc())
                .limit(30 if is_open_core else 1)
            ).all()
            for cand in featured_candidates:
                if not is_open_core or evaluate_open_core_app(cand, user_country, os_family=os_family)[0]:
                    target_app = cand
                    break
        if target_app is not None and target_app.slug:
            test_deep_link = f"{scheme}://app/{target_app.slug}"

        ok, err = send_meow_payload(
            sub.meow_nickname,
            title="Qmart MeoW 更新推送已就绪",
            msg="当你关注的鸿蒙应用发布新版本时，Qmart 将第一时间通过 MeoW 提醒你更新（点击直达 Qmart 应用详情）。",
            url=test_deep_link,
            category="Qmart测试",
            img_url=f"{PUBLIC_BASE_URL}/qmart-logo.png",
        )
        if not ok:
            logger.warning("MeoW test push failed for client %s: %s", cid, err)
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="MeoW 测试推送发送失败，请稍后重试")
        sub.last_notified_at = utcnow()
        _record_test_push_sent(cid)
        db.commit()
        return {
            "ok": True,
            "channel": "meow",
            "meow_nickname": sub.meow_nickname,
            "endpoint_host": _endpoint_host(MEOW_API_BASE),
            "url": test_deep_link,
        }

    if sub.channel != "webpush" or not sub.endpoint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到有效的 WebPush 或 MeoW 推送订阅")

    ok, err = send_webpush_payload(
        sub,
        {
            "type": "test",
            "title": "Qmart 更新推送已就绪",
            "body": "当你关注的鸿蒙应用发布新版本时，Qmart 将第一时间提醒你更新。",
            "url": PUBLIC_BASE_URL,
        },
    )
    if not ok:
        logger.warning("WebPush test push failed for client %s: %s", cid, err)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="测试推送发送失败，请检查订阅配置或稍后重试",
        )
    sub.last_notified_at = utcnow()
    _record_test_push_sent(cid)
    db.commit()
    return {"ok": True, "channel": "webpush", "endpoint_host": _endpoint_host(sub.endpoint)}


@router.post("/api/v1/push/sync-installed", response_model=SyncInstalledResponse)
def sync_installed_and_check_updates(
    payload: SyncInstalledRequest,
    request: Request,
    edition: str | None = Query(default=None, max_length=24),
    region: str | None = Query(default=None, max_length=8),
    os_family: str = Query(default="harmonyos", pattern="^(harmonyos|openharmony|oniro)$"),
    db: Session = Depends(get_db),
) -> SyncInstalledResponse:
    """Sync a device's installed bundle list and immediately return all available store updates."""
    cid = payload.client_id.strip()
    is_open_core = resolve_request_edition(request, edition) == "open_core"
    user_country = resolve_country_code(request, explicit_region=region) if is_open_core else ""
    strip_unsigned = is_open_core and os_family.strip().lower() not in ("openharmony", "oniro")

    installed_map = {
        item.bundle_name.strip(): {
            "version_code": int(item.version_code or 0),
            "version_name": item.version_name.strip(),
        }
        for item in payload.installed
        if item.bundle_name.strip()
    }
    persisted_installed = _build_filtered_watched_map(
        db,
        payload.installed,
        is_open_core=is_open_core,
        user_country=user_country,
        os_family=os_family,
    )

    # Upsert native watch subscription while preserving explicit `/push/watch` entries
    # (including `version_code == 0` entries) so syncing installed apps never wipes them out.
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    now = utcnow()
    existing_watched = parse_watched_bundles(sub.watched_bundles_json) if sub is not None else {}
    merged_watched: dict[str, dict[str, object]] = {}
    for bname, meta in existing_watched.items():
        if int(meta.get("version_code") or 0) == 0 or bool(meta.get("explicit_watch")):
            merged_watched[bname] = meta
    for bname, meta in persisted_installed.items():
        if bname in merged_watched and bool(merged_watched[bname].get("explicit_watch")):
            merged_watched[bname] = {**meta, "explicit_watch": True}
        else:
            merged_watched[bname] = meta
    if len(merged_watched) > _MAX_WATCHED_BUNDLES:
        trimmed: dict[str, dict[str, object]] = {}
        for bname, meta in merged_watched.items():
            if len(trimmed) >= _MAX_WATCHED_BUNDLES:
                break
            trimmed[bname] = meta
        merged_watched = trimmed

    if sub is None:
        sub = PushSubscription(
            client_id=cid,
            channel="native",
            device_name=payload.device_name.strip(),
            watched_bundles_json=json.dumps(merged_watched, ensure_ascii=False),
            enabled=True,
            created_at=now,
            updated_at=now,
        )
        db.add(sub)
    else:
        sub.watched_bundles_json = json.dumps(merged_watched, ensure_ascii=False)
        if payload.device_name:
            sub.device_name = payload.device_name.strip()
        sub.updated_at = now
    db.commit()

    if not installed_map:
        return SyncInstalledResponse(checked_count=0, update_count=0, updates=[])

    # Chunk IN queries so large installed lists stay well below SQL bind parameter ceilings.
    bundles = list(installed_map.keys())
    apps: list[AppListing] = []
    for i in range(0, len(bundles), _BUNDLE_IN_CHUNK_SIZE):
        chunk = bundles[i : i + _BUNDLE_IN_CHUNK_SIZE]
        apps.extend(
            db.scalars(
                select(AppListing)
                .options(selectinload(AppListing.releases))
                .where(AppListing.status == "published")
                .where(AppListing.bundle_name.in_(chunk))
            ).all()
        )

    checked_apps = 0
    updates: list[AvailableUpdateItem] = []
    for app in apps:
        if is_open_core and not evaluate_open_core_app(app, user_country, os_family=os_family)[0]:
            continue
        checked_apps += 1
        if not app.releases:
            continue
        inst = installed_map.get(app.bundle_name)
        if not inst:
            continue

        allow_prerelease = _is_prerelease_version_string(inst["version_name"])
        candidate_releases = [
            r for r in app.releases if (allow_prerelease or not r.is_prerelease)
        ]
        if is_open_core and not strip_unsigned:
            # OpenHarmony / Oniro direct downloads require signed packages; when no signed
            # candidate exists, keep version-freshness metadata with `asset_url=""` stripped below.
            signed_candidates = [r for r in candidate_releases if r.is_signed]
            if signed_candidates:
                candidate_releases = signed_candidates
        if not candidate_releases:
            continue

        latest = candidate_releases[0]
        if _has_newer_version(
            inst["version_code"],
            inst["version_name"],
            latest.version_code,
            latest.version_name,
        ):
            expose_asset = (not is_open_core) or bool(latest.is_signed and not strip_unsigned)
            updates.append(
                AvailableUpdateItem(
                    app_id=app.id,
                    slug=app.slug,
                    name=app.name,
                    bundle_name=app.bundle_name,
                    icon_url=app.icon_url,
                    installed_version_name=inst["version_name"],
                    installed_version_code=inst["version_code"],
                    latest_version_name=latest.version_name,
                    latest_version_code=latest.version_code,
                    tag_name=latest.tag_name,
                    release_notes=latest.release_notes or "",
                    asset_url=latest.asset_url if expose_asset else "",
                    asset_size=latest.asset_size if expose_asset else 0,
                    published_at=latest.published_at or latest.created_at,
                )
            )

    return SyncInstalledResponse(
        checked_count=checked_apps,
        update_count=len(updates),
        updates=updates,
    )


@router.get("/api/v1/qmart/latest", response_model=QmartLatestReleaseOut)
def qmart_self_update_latest(
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> QmartLatestReleaseOut:
    """Return latest Qmart self-update metadata with a 60s cooldown on `?refresh=true`."""
    global _QMART_LATEST_LAST_REFRESH_MONO
    effective_refresh = False
    if refresh:
        now_mono = time.monotonic()
        with _RATE_LOCK:
            if (now_mono - _QMART_LATEST_LAST_REFRESH_MONO) >= _QMART_LATEST_REFRESH_COOLDOWN_SEC:
                _QMART_LATEST_LAST_REFRESH_MONO = now_mono
                effective_refresh = True
    data = get_qmart_latest_release(db, force_refresh=effective_refresh)
    return QmartLatestReleaseOut(**data)


@router.post("/api/v1/admin/updates/check-batch")
def admin_trigger_update_batch(
    batch_size: int = Query(default=12, ge=1, le=50),
    _: User = Depends(require_admin),
) -> dict[str, int]:
    return run_update_check_batch(batch_size=batch_size)
