"""Qmart Community Volunteer full lifecycle router.

RBAC & concurrency invariants (`A2-13`, `A2-24`):
  - Admin invite creation/listing/revocation, offboarding, and audit logs strictly
    require `require_admin` (community volunteers cannot manage other volunteers).
  - Unauthenticated invite preview (`GET /api/v1/volunteers/invites/{token}`) masks
    bound emails and omits internal admin notes (`note=""`).
  - Single-use invite consumption (`register` and `accept`) uses an atomic conditional
    SQL `UPDATE ... WHERE id=:id AND status='pending' AND expires_at > :now` checking
    `rowcount == 1` to eliminate TOCTOU multi-claim races.
  - Offboarding / self-resignation immediately demotes `role="developer"` and increments
    `user.token_version` so active volunteer JWTs are revoked instantaneously.
"""
from __future__ import annotations

import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..audit import record_staff_audit
from ..auth import (
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    require_staff,
    require_volunteer,
)
from ..config import PUBLIC_BASE_URL
from ..database import get_db
from ..models import StaffAuditLog, User, VolunteerInvite, VolunteerMembership, utcnow
from ..region import extract_client_ip
from ..schemas import (
    AuthTokenResponse,
    StaffAuditLogOut,
    UserOut,
    VolunteerInviteCreateRequest,
    VolunteerInviteOut,
    VolunteerInvitePreviewOut,
    VolunteerMemberOut,
    VolunteerMeOut,
    VolunteerOffboardRequest,
    VolunteerOffboardResponse,
    VolunteerOverviewResponse,
    VolunteerRegisterAcceptRequest,
)

router = APIRouter(tags=["volunteers"])

_INVITE_RATE_LOCK = threading.Lock()
_INVITE_RATE_WINDOW_SEC = 600.0
_INVITE_RATE_MAX_PER_WINDOW = 60
_INVITE_IP_TIMESTAMPS: dict[str, list[float]] = {}


def _enforce_invite_rate_limit(request: Request) -> None:
    """Sliding-window per-IP rate limiter for public volunteer invite endpoints."""
    client_ip = extract_client_ip(request) or "unknown"
    now_mono = time.monotonic()
    cutoff = now_mono - _INVITE_RATE_WINDOW_SEC
    with _INVITE_RATE_LOCK:
        if len(_INVITE_IP_TIMESTAMPS) > 2048:
            for ip_key in list(_INVITE_IP_TIMESTAMPS.keys()):
                kept = [ts for ts in _INVITE_IP_TIMESTAMPS[ip_key] if ts > cutoff]
                if kept:
                    _INVITE_IP_TIMESTAMPS[ip_key] = kept
                else:
                    del _INVITE_IP_TIMESTAMPS[ip_key]
        recent = [ts for ts in _INVITE_IP_TIMESTAMPS.get(client_ip, []) if ts > cutoff]
        if len(recent) >= _INVITE_RATE_MAX_PER_WINDOW:
            _INVITE_IP_TIMESTAMPS[client_ip] = recent
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="请求过于频繁，请稍后再试",
            )
        recent.append(now_mono)
        _INVITE_IP_TIMESTAMPS[client_ip] = recent


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _mask_email(email: str | None) -> str | None:
    if not email or "@" not in email:
        return None
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked = f"{local[0]}*"
    else:
        masked = f"{local[:2]}{'*' * min(4, len(local) - 2)}"
    return f"{masked}@{domain}"


def _make_invite_code(db: Session) -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    for _ in range(12):
        code = "QVOL-" + "".join(secrets.choice(alphabet) for _ in range(6))
        if db.scalar(select(VolunteerInvite.id).where(VolunteerInvite.invite_code == code)) is None:
            return code
    return "QVOL-" + secrets.token_hex(4).upper()


def _sync_invite_expiry(invite: VolunteerInvite, now: datetime) -> str:
    exp = _as_utc(invite.expires_at)
    if invite.status == "pending" and exp is not None and exp <= now:
        invite.status = "expired"
    return invite.status


def _serialize_invite(invite: VolunteerInvite) -> VolunteerInviteOut:
    return VolunteerInviteOut(
        id=invite.id,
        token=invite.token,
        invite_code=invite.invite_code,
        invite_url=f"{PUBLIC_BASE_URL}/volunteer/join?token={invite.token}",
        email=invite.email,
        invited_name=invite.invited_name,
        note=invite.note,
        status=invite.status,
        invited_by_name=(invite.invited_by.display_name or invite.invited_by.username) if invite.invited_by else "Qmart Admin",
        accepted_by_name=(invite.accepted_by.display_name or invite.accepted_by.username) if invite.accepted_by else None,
        accepted_by_email=invite.accepted_by.email if invite.accepted_by else None,
        expires_at=_as_utc(invite.expires_at) or utcnow(),
        accepted_at=_as_utc(invite.accepted_at),
        revoked_at=_as_utc(invite.revoked_at),
        created_at=_as_utc(invite.created_at) or utcnow(),
    )


def _serialize_member(
    m: VolunteerMembership,
    actions_map: dict[int, int] | None = None,
) -> VolunteerMemberOut:
    u = m.user
    inviter = ""
    if m.invite and m.invite.invited_by:
        inviter = m.invite.invited_by.display_name or m.invite.invited_by.username
    offboarded_by_name = None
    if m.offboarded_by:
        offboarded_by_name = m.offboarded_by.display_name or m.offboarded_by.username
    return VolunteerMemberOut(
        membership_id=m.id,
        user_id=u.id,
        email=u.email,
        username=u.username,
        display_name=u.display_name,
        avatar_url=u.avatar_url,
        role=u.role,
        status=m.status,
        title=m.title,
        note=m.note,
        invited_by_name=inviter,
        joined_at=_as_utc(m.joined_at) or utcnow(),
        offboarded_at=_as_utc(m.offboarded_at),
        offboard_type=m.offboard_type,
        offboard_reason=m.offboard_reason,
        offboarded_by_name=offboarded_by_name,
        actions_count=(actions_map or {}).get(u.id, 0),
    )


def _load_invite_by_token_or_code(db: Session, token_or_code: str) -> VolunteerInvite | None:
    clean = token_or_code.strip()
    if not clean:
        return None
    return db.scalar(
        select(VolunteerInvite)
        .options(selectinload(VolunteerInvite.invited_by), selectinload(VolunteerInvite.accepted_by))
        .where(or_(VolunteerInvite.token == clean, VolunteerInvite.invite_code == clean.upper()))
    )


def _validate_usable_invite(db: Session, token_or_code: str) -> VolunteerInvite:
    invite = _load_invite_by_token_or_code(db, token_or_code)
    if invite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="邀请链接无效或不存在")
    now = utcnow()
    prev_status = invite.status
    cur_status = _sync_invite_expiry(invite, now)
    if cur_status != prev_status:
        db.commit()
    if cur_status == "accepted":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该志愿者邀请已被使用")
    if cur_status == "revoked":
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="该志愿者邀请已被管理员撤销")
    if cur_status == "expired":
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="该志愿者邀请已过期，请联系管理员重新发送")
    return invite


def _load_membership_full(db: Session, membership_id: int) -> VolunteerMembership:
    row = db.scalar(
        select(VolunteerMembership)
        .options(
            selectinload(VolunteerMembership.user),
            selectinload(VolunteerMembership.invite).selectinload(VolunteerInvite.invited_by),
            selectinload(VolunteerMembership.offboarded_by),
        )
        .where(VolunteerMembership.id == membership_id)
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="志愿者记录不存在")
    return row


def _perform_offboard(
    db: Session,
    *,
    target_user: User,
    actor: User,
    offboard_type: str,  # admin_removed | self_resigned
    reason: str,
) -> VolunteerMembership:
    if target_user.role == "admin":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="管理员账号不能通过志愿者离职流程处理")

    now = utcnow()
    active_memberships = db.scalars(
        select(VolunteerMembership)
        .where(VolunteerMembership.user_id == target_user.id)
        .where(VolunteerMembership.status == "active")
        .order_by(desc(VolunteerMembership.id))
    ).all()

    if not active_memberships and target_user.role != "volunteer":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该用户当前不是在任的 Qmart Community Volunteer")

    primary: VolunteerMembership | None = None
    clean_reason = reason.strip() or ("志愿者主动申请离职" if offboard_type == "self_resigned" else "管理员办理志愿者离职")
    for idx, mem in enumerate(active_memberships):
        mem.status = "offboarded"
        mem.offboarded_at = now
        mem.offboarded_by_user_id = actor.id
        mem.offboard_type = offboard_type
        mem.offboard_reason = clean_reason
        if idx == 0:
            primary = mem

    if primary is None:
        primary = VolunteerMembership(
            user_id=target_user.id,
            status="offboarded",
            title="Qmart Community Volunteer",
            joined_at=target_user.created_at or now,
            offboarded_at=now,
            offboarded_by_user_id=actor.id,
            offboard_type=offboard_type,
            offboard_reason=clean_reason,
        )
        db.add(primary)
        db.flush()

    # Downgrade role back to normal developer AND bump token_version to invalidate ALL active volunteer JWTs immediately!
    target_user.role = "developer"
    target_user.token_version = int(target_user.token_version or 1) + 1

    action_code = "volunteer_resign" if offboard_type == "self_resigned" else "volunteer_offboard"
    summary_text = (
        f"志愿者「{target_user.display_name}」({target_user.email}) 自主办理离职：{clean_reason}"
        if offboard_type == "self_resigned"
        else f"管理员为志愿者「{target_user.display_name}」({target_user.email}) 办理离职并回收管理权限：{clean_reason}"
    )
    record_staff_audit(
        db,
        actor,
        action=action_code,
        target_type="volunteer",
        target_id=target_user.id,
        summary=summary_text,
    )
    db.commit()
    return _load_membership_full(db, primary.id)


# ===== Admin Volunteer Management Endpoints (Strictly require_admin) =====


@router.get("/api/v1/admin/volunteers", response_model=VolunteerOverviewResponse)
def admin_volunteers_overview(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> VolunteerOverviewResponse:
    now = utcnow()
    invites = db.scalars(
        select(VolunteerInvite)
        .options(selectinload(VolunteerInvite.invited_by), selectinload(VolunteerInvite.accepted_by))
        .order_by(desc(VolunteerInvite.created_at), desc(VolunteerInvite.id))
    ).all()
    dirty = False
    for inv in invites:
        prev = inv.status
        if _sync_invite_expiry(inv, now) != prev:
            dirty = True
    if dirty:
        db.commit()

    memberships = db.scalars(
        select(VolunteerMembership)
        .options(
            selectinload(VolunteerMembership.user),
            selectinload(VolunteerMembership.invite).selectinload(VolunteerInvite.invited_by),
            selectinload(VolunteerMembership.offboarded_by),
        )
        .order_by(desc(VolunteerMembership.joined_at), desc(VolunteerMembership.id))
    ).all()

    counts_rows = db.execute(
        select(StaffAuditLog.actor_user_id, func.count(StaffAuditLog.id))
        .where(StaffAuditLog.actor_user_id.is_not(None))
        .group_by(StaffAuditLog.actor_user_id)
    ).all()
    actions_map = {int(uid): int(cnt) for uid, cnt in counts_rows if uid is not None}

    active_list = [_serialize_member(m, actions_map) for m in memberships if m.status == "active"]
    offboarded_list = [_serialize_member(m, actions_map) for m in memberships if m.status != "active"]

    logs = db.scalars(
        select(StaffAuditLog).order_by(desc(StaffAuditLog.created_at), desc(StaffAuditLog.id)).limit(60)
    ).all()

    return VolunteerOverviewResponse(
        active_volunteers=active_list,
        offboarded_volunteers=offboarded_list,
        invites=[_serialize_invite(i) for i in invites],
        recent_audit_logs=[StaffAuditLogOut.model_validate(r) for r in logs],
    )


@router.get("/api/v1/admin/volunteers/invites", response_model=list[VolunteerInviteOut])
def admin_list_volunteer_invites(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[VolunteerInviteOut]:
    now = utcnow()
    invites = db.scalars(
        select(VolunteerInvite)
        .options(selectinload(VolunteerInvite.invited_by), selectinload(VolunteerInvite.accepted_by))
        .order_by(desc(VolunteerInvite.created_at), desc(VolunteerInvite.id))
    ).all()
    dirty = False
    for inv in invites:
        prev = inv.status
        if _sync_invite_expiry(inv, now) != prev:
            dirty = True
    if dirty:
        db.commit()
    return [_serialize_invite(i) for i in invites]


@router.post(
    "/api/v1/admin/volunteers/invites",
    response_model=VolunteerInviteOut,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_volunteer_invite(
    payload: VolunteerInviteCreateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> VolunteerInviteOut:
    clean_email = (payload.email or "").strip().lower() or None
    if clean_email and ("@" not in clean_email or len(clean_email) < 5):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请填写合法的受邀邮箱，或留空生成通用单次邀请链接")

    now = utcnow()
    invite = VolunteerInvite(
        token=secrets.token_urlsafe(24),
        invite_code=_make_invite_code(db),
        email=clean_email,
        invited_name=payload.invited_name.strip(),
        note=payload.note.strip(),
        status="pending",
        invited_by_user_id=admin_user.id,
        expires_at=now + timedelta(days=payload.expires_in_days),
        created_at=now,
    )
    db.add(invite)
    db.flush()
    target_desc = clean_email or payload.invited_name.strip() or invite.invite_code
    record_staff_audit(
        db,
        admin_user,
        action="volunteer_invite_create",
        target_type="volunteer_invite",
        target_id=invite.id,
        summary=f"生成 Qmart Community Volunteer 邀请（{target_desc}，有效期 {payload.expires_in_days} 天）",
    )
    db.commit()
    loaded = db.scalar(
        select(VolunteerInvite)
        .options(selectinload(VolunteerInvite.invited_by), selectinload(VolunteerInvite.accepted_by))
        .where(VolunteerInvite.id == invite.id)
    )
    return _serialize_invite(loaded or invite)


@router.post("/api/v1/admin/volunteers/invites/{invite_id}/revoke", response_model=VolunteerInviteOut)
def admin_revoke_volunteer_invite(
    invite_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> VolunteerInviteOut:
    invite = db.scalar(
        select(VolunteerInvite)
        .options(selectinload(VolunteerInvite.invited_by), selectinload(VolunteerInvite.accepted_by))
        .where(VolunteerInvite.id == invite_id)
    )
    if invite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="邀请记录不存在")
    now = utcnow()
    prev_status = invite.status
    cur_status = _sync_invite_expiry(invite, now)
    if cur_status != prev_status:
        db.commit()
    if cur_status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"当前邀请状态为 {cur_status}，无法撤销")

    invite.status = "revoked"
    invite.revoked_at = now
    record_staff_audit(
        db,
        admin_user,
        action="volunteer_invite_revoke",
        target_type="volunteer_invite",
        target_id=invite.id,
        summary=f"撤销志愿者邀请 {invite.invite_code}（{invite.email or invite.invited_name or '通用邀请'}）",
    )
    db.commit()
    db.refresh(invite)
    return _serialize_invite(invite)


@router.post("/api/v1/admin/volunteers/{user_id}/offboard", response_model=VolunteerOffboardResponse)
def admin_offboard_volunteer(
    user_id: int,
    payload: VolunteerOffboardRequest | None = None,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> VolunteerOffboardResponse:
    """Admin offboards a Qmart Community Volunteer and immediately invalidates active sessions."""
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")

    membership = _perform_offboard(
        db,
        target_user=target,
        actor=admin_user,
        offboard_type="admin_removed",
        reason=(payload.reason if payload else ""),
    )
    return VolunteerOffboardResponse(
        ok=True,
        message=f"已为「{target.display_name}」办理志愿者离职，后台权限与在线会话已立即收回。",
        membership=_serialize_member(membership),
    )


@router.get("/api/v1/admin/volunteers/audit-logs", response_model=list[StaffAuditLogOut])
def admin_list_staff_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[StaffAuditLogOut]:
    rows = db.scalars(
        select(StaffAuditLog).order_by(desc(StaffAuditLog.created_at), desc(StaffAuditLog.id)).limit(limit)
    ).all()
    return [StaffAuditLogOut.model_validate(r) for r in rows]


# ===== Public Volunteer Invitation Preview, Registration & Acceptance =====


@router.get("/api/v1/volunteers/invites/{token}", response_model=VolunteerInvitePreviewOut)
def preview_volunteer_invite(
    token: str,
    request: Request,
    db: Session = Depends(get_db),
) -> VolunteerInvitePreviewOut:
    _enforce_invite_rate_limit(request)
    invite = _load_invite_by_token_or_code(db, token)
    if invite is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="邀请链接无效或不存在")
    now = utcnow()
    prev = invite.status
    cur = _sync_invite_expiry(invite, now)
    if cur != prev:
        db.commit()

    reason_map = {
        "pending": "",
        "accepted": "该邀请链接已被接受并绑定账号",
        "revoked": "该邀请链接已被管理员撤销",
        "expired": "该邀请链接已超过有效期，请联系管理员重新邀请",
    }
    return VolunteerInvitePreviewOut(
        valid=(cur == "pending"),
        status=cur,
        invite_code=invite.invite_code,
        invited_name=invite.invited_name,
        email_bound=bool(invite.email),
        masked_email=_mask_email(invite.email),
        inviter_name=(invite.invited_by.display_name or invite.invited_by.username) if invite.invited_by else "Qmart Admin",
        # Omit internal admin notes from unauthenticated public invite previews (A2-24).
        note="",
        expires_at=_as_utc(invite.expires_at) or now,
        reason=reason_map.get(cur, ""),
    )


@router.post(
    "/api/v1/volunteers/invites/{token}/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_and_accept_volunteer_invite(
    token: str,
    payload: VolunteerRegisterAcceptRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """New user registers directly through an Admin volunteer invitation link and becomes a volunteer."""
    _enforce_invite_rate_limit(request)
    invite = _validate_usable_invite(db, token)
    invite_id = invite.id
    invite_code = invite.invite_code
    invite_note = invite.note
    email = payload.email.strip().lower()
    username = payload.username.strip().lower()

    if invite.email and invite.email.lower() != email:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"该邀请仅限受邀邮箱（{_mask_email(invite.email)}）注册使用",
        )

    existing = db.scalar(select(User).where(or_(User.email == email, User.username == username)))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该邮箱或用户名已存在，请切换到「已有账号登录并接受邀请」",
        )

    now = utcnow()
    user = User(
        email=email,
        username=username,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="volunteer",
        token_version=1,
        auth_provider="email",
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该邮箱或用户名已存在，请切换到「已有账号登录并接受邀请」",
        ) from exc

    # Atomic conditional UPDATE eliminates TOCTOU race on single-use volunteer invites (A2-13).
    # `synchronize_session=False` avoids SQLAlchemy's in-Python evaluator comparing naive SQLite
    # datetimes against timezone-aware `now`; we expire the ORM instance right after.
    claim_res = db.execute(
        update(VolunteerInvite)
        .where(
            VolunteerInvite.id == invite_id,
            VolunteerInvite.status == "pending",
            VolunteerInvite.expires_at > now,
        )
        .values(
            status="accepted",
            accepted_by_user_id=user.id,
            accepted_at=now,
        )
        .execution_options(synchronize_session=False)
    )
    if claim_res.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该志愿者邀请已被使用、撤销或过期",
        )
    db.expire(invite)

    membership = VolunteerMembership(
        user_id=user.id,
        invite_id=invite_id,
        status="active",
        title="Qmart Community Volunteer",
        note=invite_note,
        joined_at=now,
    )
    db.add(membership)
    record_staff_audit(
        db,
        user,
        action="volunteer_join",
        target_type="volunteer",
        target_id=user.id,
        summary=f"通过邀请 {invite_code} 注册并加入 Qmart Community Volunteer",
    )
    db.commit()
    db.refresh(user)
    access_token = create_access_token(user)
    return AuthTokenResponse(access_token=access_token, user=UserOut.model_validate(user))


@router.post("/api/v1/volunteers/invites/{token}/accept", response_model=AuthTokenResponse)
def accept_volunteer_invite_existing_user(
    token: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    """Logged-in user (Email or Google) accepts a pending volunteer invite and activates volunteer role."""
    _enforce_invite_rate_limit(request)
    invite = _validate_usable_invite(db, token)
    invite_id = invite.id
    invite_code = invite.invite_code
    invite_note = invite.note
    if user.role == "admin":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="管理员账号已拥有全部权限，无需接受志愿者邀请")
    if user.role == "volunteer":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="当前账号已是在任 Qmart Community Volunteer")
    if invite.email and invite.email.lower() != user.email.lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"当前登录邮箱 ({user.email}) 与受邀邮箱 ({_mask_email(invite.email)}) 不一致，请切换正确账号后接受",
        )

    now = utcnow()
    # Atomic conditional UPDATE eliminates TOCTOU race on single-use volunteer invites (A2-13).
    # `synchronize_session=False` avoids SQLAlchemy's in-Python evaluator comparing naive SQLite
    # datetimes against timezone-aware `now`; we expire the ORM instance right after.
    claim_res = db.execute(
        update(VolunteerInvite)
        .where(
            VolunteerInvite.id == invite_id,
            VolunteerInvite.status == "pending",
            VolunteerInvite.expires_at > now,
        )
        .values(
            status="accepted",
            accepted_by_user_id=user.id,
            accepted_at=now,
        )
        .execution_options(synchronize_session=False)
    )
    if claim_res.rowcount != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="该志愿者邀请已被使用、撤销或过期",
        )
    db.expire(invite)

    user.role = "volunteer"

    membership = VolunteerMembership(
        user_id=user.id,
        invite_id=invite_id,
        status="active",
        title="Qmart Community Volunteer",
        note=invite_note,
        joined_at=now,
    )
    db.add(membership)
    record_staff_audit(
        db,
        user,
        action="volunteer_join",
        target_type="volunteer",
        target_id=user.id,
        summary=f"已有账号（{user.email}）接受邀请 {invite_code} 并加入 Qmart Community Volunteer",
    )
    db.commit()
    db.refresh(user)
    access_token = create_access_token(user)
    return AuthTokenResponse(access_token=access_token, user=UserOut.model_validate(user))


# ===== Volunteer Self-Service Profile & Resignation (离职) =====


@router.get("/api/v1/volunteers/me", response_model=VolunteerMeOut)
def get_my_volunteer_profile(
    staff_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> VolunteerMeOut:
    mem = db.scalar(
        select(VolunteerMembership)
        .options(
            selectinload(VolunteerMembership.user),
            selectinload(VolunteerMembership.invite).selectinload(VolunteerInvite.invited_by),
            selectinload(VolunteerMembership.offboarded_by),
        )
        .where(VolunteerMembership.user_id == staff_user.id)
        .order_by(desc(VolunteerMembership.id))
    )
    my_logs = db.scalars(
        select(StaffAuditLog)
        .where(StaffAuditLog.actor_user_id == staff_user.id)
        .order_by(desc(StaffAuditLog.created_at), desc(StaffAuditLog.id))
        .limit(30)
    ).all()
    total_actions = int(
        db.scalar(select(func.count(StaffAuditLog.id)).where(StaffAuditLog.actor_user_id == staff_user.id)) or 0
    )
    return VolunteerMeOut(
        user=UserOut.model_validate(staff_user),
        is_volunteer=(staff_user.role == "volunteer"),
        membership=_serialize_member(mem, {staff_user.id: total_actions}) if mem else None,
        recent_actions=[StaffAuditLogOut.model_validate(r) for r in my_logs],
    )


@router.post("/api/v1/volunteers/me/resign", response_model=VolunteerOffboardResponse)
def volunteer_self_resign(
    payload: VolunteerOffboardRequest | None = None,
    volunteer_user: User = Depends(require_volunteer),
    db: Session = Depends(get_db),
) -> VolunteerOffboardResponse:
    """Volunteer initiates self-offboarding (自主离职): immediately revokes volunteer role & sessions."""
    membership = _perform_offboard(
        db,
        target_user=volunteer_user,
        actor=volunteer_user,
        offboard_type="self_resigned",
        reason=(payload.reason if payload else ""),
    )
    return VolunteerOffboardResponse(
        ok=True,
        message="已完成 Qmart Community Volunteer 离职流程，后台审核与管理权限已即时收回，历史贡献记录已保留。感谢你的付出！",
        membership=_serialize_member(membership),
    )
