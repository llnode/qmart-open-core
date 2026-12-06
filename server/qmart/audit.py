"""Operational staff audit log helper for Admin & Qmart Community Volunteer actions."""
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
) -> StaffAuditLog:
    row = StaffAuditLog(
        actor_user_id=actor.id if actor else None,
        actor_name=(actor.display_name or actor.username) if actor else "System",
        actor_role=actor.role if actor else "system",
        action=action[:64],
        target_type=target_type[:32],
        target_id=target_id,
        summary=summary[:1000],
        created_at=utcnow(),
    )
    db.add(row)
    return row
