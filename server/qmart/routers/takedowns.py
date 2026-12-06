"""DMCA & EU DSA Notice-and-Action legal takedown workflow."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..audit import record_staff_audit
from ..auth import require_staff
from ..database import get_db
from ..models import AppListing, TakedownRequest, User, utcnow
from ..schemas import (
    TakedownAdminOut,
    TakedownCreateRequest,
    TakedownPublicOut,
    TakedownResolveRequest,
)

router = APIRouter(tags=["takedowns"])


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
    db: Session = Depends(get_db),
) -> TakedownPublicOut:
    """Public DMCA / EU DSA Notice-and-Action submission endpoint."""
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

    slug_clean = (payload.app_slug or "").strip()[:128]
    app: AppListing | None = None
    if slug_clean:
        app = db.scalar(select(AppListing).where(AppListing.slug == slug_clean))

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
        infringing_url=payload.infringing_url.strip()[:600],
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
    status_filter: str | None = Query(default=None, alias="status"),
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

    now = utcnow()
    row.status = payload.decision
    row.resolution_note = (payload.resolution_note or "").strip()[:4000] or None
    row.resolved_by_user_id = staff_user.id
    row.resolved_at = now
    row.updated_at = now

    if payload.decision == "taken_down":
        target_app = db.get(AppListing, row.app_id) if row.app_id else None
        if target_app is None and row.app_slug:
            target_app = db.scalar(select(AppListing).where(AppListing.slug == row.app_slug))
        if target_app is not None and target_app.status != "unpublished":
            target_app.status = "unpublished"
            target_app.review_note = f"[{row.reference_id}] {row.report_type.upper()} takedown: {row.resolution_note or 'Removed per legal notice'}"
            target_app.updated_at = now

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
