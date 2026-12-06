from __future__ import annotations

import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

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
    ensure_vapid_keys,
    hash_meow_challenge_code,
    parse_watched_bundles,
    send_meow_payload,
    send_webpush_payload,
    validate_meow_nickname,
)
from ..schemas import (
    AvailableUpdateItem,
    MeowChallengeOut,
    MeowChallengeRequest,
    MeowConfirmRequest,
    PushStatusOut,
    PushUnsubscribeRequest,
    QmartLatestReleaseOut,
    SyncInstalledRequest,
    SyncInstalledResponse,
    VapidPublicKeyOut,
    WebPushSubscribeRequest,
)
from ..update_checker import get_qmart_latest_release, run_update_check_batch

router = APIRouter(tags=["push"])
_MEOW_MAX_VERIFY_ATTEMPTS = 5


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


def _semver_tuple(ver: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", ver or "")]
    return tuple(nums[:4]) if nums else (0,)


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
    db: Session = Depends(get_db),
) -> PushStatusOut:
    cid = payload.client_id.strip()
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))

    if payload.channel == "webpush":
        if not payload.endpoint or not payload.endpoint.startswith(("https://", "http://")):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="WebPush endpoint 无效")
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

    now = utcnow()
    if sub is None:
        sub = PushSubscription(
            client_id=cid,
            channel=payload.channel,
            endpoint=payload.endpoint.strip() if payload.endpoint else None,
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
        if payload.endpoint is not None:
            sub.endpoint = payload.endpoint.strip()
        if payload.p256dh is not None:
            sub.p256dh = payload.p256dh.strip()
        if payload.auth is not None:
            sub.auth = payload.auth.strip()
        if payload.device_name:
            sub.device_name = payload.device_name.strip()
        sub.enabled = payload.enabled
        sub.updated_at = now

    if payload.installed is not None:
        watched_map = {
            item.bundle_name.strip(): {
                "version_code": item.version_code,
                "version_name": item.version_name.strip(),
            }
            for item in payload.installed
            if item.bundle_name.strip()
        }
        sub.watched_bundles_json = json.dumps(watched_map, ensure_ascii=False)

    db.commit()
    db.refresh(sub)
    return _serialize_push_status(sub, cid)


@router.post("/api/v1/push/meow/challenge", response_model=MeowChallengeOut)
def request_meow_challenge(
    payload: MeowChallengeRequest,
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
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"MeoW 验证码发送失败：{err}",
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
    db: Session = Depends(get_db),
) -> PushStatusOut:
    """Confirm the 6-digit MeoW verification code and switch/activate MeoW update push."""
    cid = payload.client_id.strip()
    code = payload.code.strip()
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
    if payload.installed is not None:
        watched_map = {
            item.bundle_name.strip(): {
                "version_code": item.version_code,
                "version_name": item.version_name.strip(),
            }
            for item in payload.installed
            if item.bundle_name.strip()
        }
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


@router.post("/api/v1/push/test")
def send_test_push(
    payload: PushUnsubscribeRequest,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    cid = payload.client_id.strip()
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到有效的推送订阅")

    if sub.channel == "meow":
        if not sub.meow_verified or not sub.meow_nickname:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MeoW 尚未完成验证绑定")
        # Pick a watched installed app (or fallback to a featured app / home) so tapping test push opens Qmart directly
        test_deep_link = "qmart://home"
        watched = parse_watched_bundles(sub.watched_bundles_json)
        target_app: AppListing | None = None
        if watched:
            target_app = db.scalar(
                select(AppListing)
                .where(AppListing.status == "published")
                .where(AppListing.bundle_name.in_(list(watched.keys())))
                .limit(1)
            )
        if target_app is None:
            target_app = db.scalar(
                select(AppListing)
                .where(AppListing.status == "published")
                .order_by(AppListing.is_featured.desc(), AppListing.download_count.desc())
                .limit(1)
            )
        if target_app is not None and target_app.slug:
            test_deep_link = f"qmart://app/{target_app.slug}"

        ok, err = send_meow_payload(
            sub.meow_nickname,
            title="Qmart MeoW 更新推送已就绪",
            msg="当你关注或已安装的鸿蒙应用发布新版本时，Qmart 将第一时间通过 MeoW 提醒你更新（点击直达 Qmart 应用详情）。",
            url=test_deep_link,
            category="Qmart测试",
            img_url=f"{PUBLIC_BASE_URL}/qmart-logo.png",
        )
        if not ok:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"MeoW 测试推送发送失败：{err}")
        sub.last_notified_at = utcnow()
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
            "body": "当你关注或已安装的鸿蒙应用发布新版本时，Qmart 将第一时间提醒你更新。",
            "url": PUBLIC_BASE_URL,
        },
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"测试推送发送失败：{err}")
    sub.last_notified_at = utcnow()
    db.commit()
    return {"ok": True, "channel": "webpush", "endpoint_host": _endpoint_host(sub.endpoint)}


@router.post("/api/v1/push/sync-installed", response_model=SyncInstalledResponse)
def sync_installed_and_check_updates(
    payload: SyncInstalledRequest,
    db: Session = Depends(get_db),
) -> SyncInstalledResponse:
    """Sync a device's installed bundle list and immediately return all available store updates."""
    cid = payload.client_id.strip()
    installed_map = {
        item.bundle_name.strip(): {
            "version_code": int(item.version_code or 0),
            "version_name": item.version_name.strip(),
        }
        for item in payload.installed
        if item.bundle_name.strip()
    }

    # Upsert native watch subscription so background checker prioritizes these bundles
    sub = db.scalar(select(PushSubscription).where(PushSubscription.client_id == cid))
    now = utcnow()
    if sub is None:
        sub = PushSubscription(
            client_id=cid,
            channel="native",
            device_name=payload.device_name.strip(),
            watched_bundles_json=json.dumps(installed_map, ensure_ascii=False),
            enabled=True,
            created_at=now,
            updated_at=now,
        )
        db.add(sub)
    else:
        sub.watched_bundles_json = json.dumps(installed_map, ensure_ascii=False)
        if payload.device_name:
            sub.device_name = payload.device_name.strip()
        sub.updated_at = now
    db.commit()

    if not installed_map:
        return SyncInstalledResponse(checked_count=0, update_count=0, updates=[])

    bundles = list(installed_map.keys())
    apps = db.scalars(
        select(AppListing)
        .options(selectinload(AppListing.releases))
        .where(AppListing.status == "published")
        .where(AppListing.bundle_name.in_(bundles))
    ).all()

    updates: list[AvailableUpdateItem] = []
    for app in apps:
        if not app.releases:
            continue
        latest = app.releases[0]
        inst = installed_map.get(app.bundle_name)
        if not inst:
            continue
        if _has_newer_version(
            inst["version_code"],
            inst["version_name"],
            latest.version_code,
            latest.version_name,
        ):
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
                    asset_url=latest.asset_url,
                    asset_size=latest.asset_size,
                    published_at=latest.published_at or latest.created_at,
                )
            )

    return SyncInstalledResponse(
        checked_count=len(apps),
        update_count=len(updates),
        updates=updates,
    )


@router.get("/api/v1/qmart/latest", response_model=QmartLatestReleaseOut)
def qmart_self_update_latest(
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> QmartLatestReleaseOut:
    data = get_qmart_latest_release(db, force_refresh=refresh)
    return QmartLatestReleaseOut(**data)


@router.post("/api/v1/admin/updates/check-batch")
def admin_trigger_update_batch(
    batch_size: int = Query(default=12, ge=1, le=50),
    _: User = Depends(require_admin),
) -> dict[str, int]:
    return run_update_check_batch(batch_size=batch_size)
