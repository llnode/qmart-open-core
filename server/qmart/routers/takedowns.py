"""DMCA & EU DSA Notice-and-Action legal takedown workflow.

Security & governance invariants:
  - Public `POST /api/v1/takedowns` enforces a per-IP sliding-window rate limit (20 notices/hour),
    validates `infringing_url` strictly as `http://`/`https://`, and resolves `app_slug`
    case-insensitively.
  - Upholding a takedown (`decision == "taken_down"`) atomically unpublishes the target app,
    clears `is_featured` and `auto_publish_github`, unpublishes linked `StoreBanner` entries,
    rejects open `AppClaimRequest` tickets on that app, and logs an immutable `StaffAuditLog`.
  - Terminal ticket states (`taken_down`, `rejected`, `counter_notice`) cannot be silently
    overwritten into incompatible statuses.
"""
from __future__ import annotations

import re
import secrets
import threading
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session

from ..audit import record_staff_audit
from ..auth import require_staff
from ..database import get_db
from ..models import AppClaimRequest, AppListing, StoreBanner, TakedownRequest, User, utcnow
from ..region import extract_client_ip
from ..schemas import (
    TakedownAdminOut,
    TakedownCreateRequest,
    TakedownPublicOut,
    TakedownResolveRequest,
)

router = APIRouter(tags=["takedowns"])

# Per-IP sliding-window rate limit for unauthenticated public takedown submissions.
_TAKEDOWN_RATE_LOCK = threading.Lock()
_TAKEDOWN_RATE_WINDOW_SEC = 3600.0
_TAKEDOWN_RATE_MAX_PER_HOUR = 20
_TAKEDOWN_IP_TIMESTAMPS: dict[str, list[float]] = {}

_OPEN_CLAIM_STATUSES = ("pending_proof", "needs_more_info", "pending_admin")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def _enforce_takedown_rate_limit(request: Request) -> None:
    """Reject abusive bursts of public takedown reports from a single client IP."""
    ip = extract_client_ip(request) or (request.client.host if request.client else "") or "unknown"
    now_mono = time.monotonic()
    cutoff = now_mono - _TAKEDOWN_RATE_WINDOW_SEC
    with _TAKEDOWN_RATE_LOCK:
        # Periodically prune stale IP buckets to keep memory bounded.
        if len(_TAKEDOWN_IP_TIMESTAMPS) > 2048:
            stale_ips = [
                k for k, ts_list in _TAKEDOWN_IP_TIMESTAMPS.items()
                if not ts_list or ts_list[-1] < cutoff
            ]
            for k in stale_ips:
                _TAKEDOWN_IP_TIMESTAMPS.pop(k, None)

        recent = [ts for ts in _TAKEDOWN_IP_TIMESTAMPS.get(ip, []) if ts >= cutoff]
        if len(recent) >= _TAKEDOWN_RATE_MAX_PER_HOUR:
            _TAKEDOWN_IP_TIMESTAMPS[ip] = recent
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="短时间内提交下架通知过于频繁，请稍后再试",
            )
        recent.append(now_mono)
        _TAKEDOWN_IP_TIMESTAMPS[ip] = recent


def _validate_infringing_url(raw: str | None) -> str:
    if raw and _CONTROL_CHARS_RE.search(raw):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="infringing_url 包含非法控制字符",
        )
    cleaned = (raw or "").strip()[:600]
    if not cleaned:
        return ""
    try:
        parsed = urlparse(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="infringing_url 必须是有效的 http:// 或 https:// 链接",
        ) from exc
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="infringing_url 必须是有效的 http:// 或 https:// 链接",
        )
    return cleaned


def _mask_email(email: str) -> str:
    raw = (email or "").strip()
    if "@" not in raw:
        return "***"
    local, domain = raw.rsplit("@", 1)
    if len(local) <= 2:
        return f"{local[:1]}***@{domain}"
    return f"{local[:2]}***{local[-1]}@{domain}"


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _to_public_out(row: TakedownRequest) -> TakedownPublicOut:
    return TakedownPublicOut(
        reference_id=row.reference_id,
        app_slug=row.app_slug,
        report_type=row.report_type,
        status=row.status,
        reporter_email_masked=_mask_email(row.reporter_email),
        resolution_note=row.resolution_note,
        created_at=_as_utc(row.created_at) or utcnow(),
        resolved_at=_as_utc(row.resolved_at),
    )


def _to_admin_out(row: TakedownRequest) -> TakedownAdminOut:
    return TakedownAdminOut(
        id=row.id,
        reference_id=row.reference_id,
        app_id=row.app_id,
        app_slug=row.app_slug,
        report_type=row.report_type,
        reporter_name=row.reporter_name,
        reporter_email=row.reporter_email,
        reporter_org=row.reporter_org,
        copyrighted_work=row.copyrighted_work,
        infringing_url=row.infringing_url,
        description=row.description,
        statement_good_faith=row.statement_good_faith,
        statement_accuracy=row.statement_accuracy,
        signature=row.signature,
        status=row.status,
        resolution_note=row.resolution_note,
        created_at=_as_utc(row.created_at) or utcnow(),
        resolved_at=_as_utc(row.resolved_at),
    )


@router.post("/api/v1/takedowns", response_model=TakedownPublicOut, status_code=status.HTTP_201_CREATED)
def submit_takedown_notice(
    payload: TakedownCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TakedownPublicOut:
    """Public DMCA / EU DSA Notice-and-Action submission endpoint."""
    _enforce_takedown_rate_limit(request)

    if payload.report_type in ("dmca", "trademark"):
        if not payload.statement_good_faith or not payload.statement_accuracy:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="DMCA / 商标侵权通知必须勾选善意声明与准确性声明",
            )
        if not payload.signature.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="DMCA / 商标侵权通知必须提供权利人或其授权代理人的电子签名",
            )

    infringing_url = _validate_infringing_url(payload.infringing_url)

    slug_clean = (payload.app_slug or "").strip()[:128]
    app: AppListing | None = None
    if slug_clean:
        app = db.scalar(select(AppListing).where(func.lower(AppListing.slug) == slug_clean.lower()))

    ref = f"TD-{secrets.token_hex(4).upper()}"
    while db.scalar(select(TakedownRequest).where(TakedownRequest.reference_id == ref)) is not None:
        ref = f"TD-{secrets.token_hex(4).upper()}"

    now = utcnow()
    row = TakedownRequest(
        reference_id=ref,
        app_id=app.id if app else None,
        app_slug=app.slug if app else slug_clean,
        report_type=payload.report_type,
        reporter_name=payload.reporter_name.strip()[:120],
        reporter_email=payload.reporter_email.strip().lower()[:255],
        reporter_org=payload.reporter_org.strip()[:160],
        copyrighted_work=payload.copyrighted_work.strip()[:4000],
        infringing_url=infringing_url,
        description=payload.description.strip()[:6000],
        statement_good_faith=bool(payload.statement_good_faith),
        statement_accuracy=bool(payload.statement_accuracy),
        signature=payload.signature.strip()[:160],
        status="submitted",
        created_at=now,
        updated_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_public_out(row)


@router.get("/api/v1/takedowns/{reference_id}", response_model=TakedownPublicOut)
def get_takedown_status(
    reference_id: str,
    db: Session = Depends(get_db),
) -> TakedownPublicOut:
    row = db.scalar(
        select(TakedownRequest).where(TakedownRequest.reference_id == reference_id.strip().upper())
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到对应的通知编号")
    return _to_public_out(row)


@router.get("/api/v1/admin/takedowns", response_model=list[TakedownAdminOut])
def admin_list_takedowns(
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(submitted|under_review|taken_down|rejected|counter_notice)$",
    ),
    _: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> list[TakedownAdminOut]:
    stmt = select(TakedownRequest).order_by(desc(TakedownRequest.created_at), desc(TakedownRequest.id))
    if status_filter:
        stmt = stmt.where(TakedownRequest.status == status_filter)
    rows = db.scalars(stmt.limit(200)).all()
    return [_to_admin_out(r) for r in rows]


@router.post("/api/v1/admin/takedowns/{takedown_id}/resolve", response_model=TakedownAdminOut)
def admin_resolve_takedown(
    takedown_id: int,
    payload: TakedownResolveRequest,
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> TakedownAdminOut:
    row = db.get(TakedownRequest, takedown_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="未找到该下架工单")

    # Only super-admins may transition an already taken-down ticket (prevents volunteer DMCA lift bypass).
    if row.status == "taken_down" and staff_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="仅超级管理员可变更已下架工单状态或受理申诉",
        )

    # Guard terminal state transitions so closed takedown decisions cannot be silently clobbered.
    if row.status == "taken_down" and payload.decision not in ("counter_notice", "under_review"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该工单已完成下架处置，仅支持转入反通知 (counter_notice) 或复审 (under_review)",
        )
    if row.status in ("rejected", "counter_notice") and payload.decision != "under_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"该工单已处于终态 ({row.status})，请先转入 under_review 再重新裁决",
        )

    # Allow staff to bind an unlinked notice (e.g. submitted via URL only) to an AppListing.
    target_app: AppListing | None = None
    if payload.app_id is not None:
        target_app = db.get(AppListing, payload.app_id)
        if target_app is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="指定的关联应用不存在")
        row.app_id = target_app.id
        if not row.app_slug:
            row.app_slug = target_app.slug
    else:
        if row.app_id is not None:
            target_app = db.get(AppListing, row.app_id)
        if target_app is None and row.app_slug:
            target_app = db.scalar(
                select(AppListing).where(func.lower(AppListing.slug) == row.app_slug.lower())
            )
            if target_app is not None:
                row.app_id = target_app.id

    note_clean = (payload.resolution_note or "").strip()[:4000]
    if payload.decision == "taken_down" and target_app is None and not note_clean:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="未关联目标应用时，执行 taken_down 必须填写处置说明 (resolution_note) 或指定 app_id",
        )

    now = utcnow()
    row.status = payload.decision
    row.resolution_note = note_clean or None
    row.resolved_by_user_id = staff_user.id
    row.resolved_at = now
    row.updated_at = now

    if payload.decision == "taken_down" and target_app is not None:
        target_app.status = "unpublished"
        target_app.is_featured = False
        target_app.auto_publish_github = False
        target_app.review_note = (
            f"[{row.reference_id}] {row.report_type.upper()} takedown: "
            f"{row.resolution_note or 'Removed per legal notice'}"
        )[:2000]
        target_app.updated_at = now

        # Remove linked storefront hero banners so taken-down listings never remain promoted.
        db.execute(
            update(StoreBanner)
            .where(StoreBanner.app_id == target_app.id, StoreBanner.is_published.is_(True))
            .values(is_published=False, updated_at=now)
        )
        # Reject open ownership claims on the taken-down app.
        db.execute(
            update(AppClaimRequest)
            .where(
                AppClaimRequest.app_id == target_app.id,
                AppClaimRequest.status.in_(_OPEN_CLAIM_STATUSES),
            )
            .values(
                status="rejected",
                review_note=f"目标应用已因合规/版权通知 ({row.reference_id}) 下架",
                updated_at=now,
            )
        )

    record_staff_audit(
        db,
        staff_user,
        action=f"takedown_{payload.decision}",
        target_type="takedown",
        target_id=row.id,
        summary=f"处置下架通知 {row.reference_id} ({row.app_slug or '-'}) -> {payload.decision}",
    )
    db.commit()
    db.refresh(row)
    return _to_admin_out(row)
