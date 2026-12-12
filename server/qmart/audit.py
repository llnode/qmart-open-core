"""Operational audit log helper for Admin, Volunteer, System, and GitHub OIDC actions."""
from __future__ import annotations

from sqlalchemy.orm import Session

from .models import StaffAuditLog, User, utcnow


def record_staff_audit(
    db: Session,
    actor: User | None,
    *,
    action: str,
    target_type: str,
    target_id: int | None = None,
    summary: str = "",
    actor_name_override: str | None = None,
    actor_role_override: str | None = None,
) -> StaffAuditLog:
    """Append an immutable `StaffAuditLog` row to the current transaction."""
    actor_name = (
        actor_name_override
        if actor_name_override is not None
        else ((actor.display_name or actor.username) if actor else "System")
    )
    actor_role = (
        actor_role_override
        if actor_role_override is not None
        else (actor.role if actor else "system")
    )
    row = StaffAuditLog(
        actor_user_id=actor.id if actor else None,
        actor_name=actor_name[:120],
        actor_role=actor_role[:32],
        action=action[:64],
        target_type=target_type[:32],
        target_id=target_id,
        summary=summary[:1000],
        created_at=utcnow(),
    )
    db.add(row)
    return row
