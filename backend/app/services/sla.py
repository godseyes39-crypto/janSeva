"""SLA deadline calculation, breach detection and automatic escalation."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.taxonomy import DEFAULT_SLA_HOURS
from app.models import (
    OPEN_STATUSES,
    Assignment,
    Escalation,
    Grievance,
    Officer,
    SLARule,
    Status,
    StatusHistory,
    utcnow,
)
from app.services.notifications import notify, notify_citizen

logger = logging.getLogger(__name__)
MAX_ESCALATION_LEVEL = 3


def sla_hours(db: Session, category_id: str | None, priority: str) -> tuple[int, int]:
    rule = db.scalars(
        select(SLARule).where(
            SLARule.category_id == category_id,
            SLARule.priority == priority,
            SLARule.is_active.is_(True),
        )
    ).first()
    if rule:
        return rule.resolution_hours, rule.escalation_hours or rule.resolution_hours
    hours = DEFAULT_SLA_HOURS.get(priority, 120)
    return hours, hours


def compute_deadline(db: Session, grievance: Grievance) -> datetime:
    resolution_hours, _ = sla_hours(db, grievance.category_id, str(grievance.priority or "MEDIUM"))
    return grievance.submitted_at + timedelta(hours=resolution_hours)


def _current_assignment(db: Session, grievance_id: str) -> Assignment | None:
    return db.scalars(
        select(Assignment).where(
            Assignment.grievance_id == grievance_id, Assignment.is_current.is_(True)
        )
    ).first()


def escalate(db: Session, grievance: Grievance, reason: str) -> Escalation | None:
    """Move a breached grievance to the next escalation level in its department."""
    if grievance.escalation_level >= MAX_ESCALATION_LEVEL:
        return None

    current = _current_assignment(db, grievance.id)
    next_level = grievance.escalation_level + 1
    supervisor = db.scalars(
        select(Officer).where(
            Officer.department_id == grievance.department_id,
            Officer.escalation_level == next_level + 1,
            Officer.is_available.is_(True),
        )
    ).first()

    escalation = Escalation(
        grievance_id=grievance.id,
        from_officer_id=current.officer_id if current else None,
        to_officer_id=supervisor.id if supervisor else None,
        reason=reason,
        escalation_level=next_level,
    )
    db.add(escalation)

    grievance.escalation_level = next_level
    old_status = str(grievance.status)
    grievance.status = Status.ESCALATED
    db.add(
        StatusHistory(
            grievance_id=grievance.id,
            old_status=old_status,
            new_status=Status.ESCALATED.value,
            remarks=reason,
        )
    )

    if supervisor:
        if current:
            current.is_current = False
        db.add(
            Assignment(
                grievance_id=grievance.id,
                officer_id=supervisor.id,
                assignment_reason=reason,
            )
        )
        notify(db, supervisor.user.id, grievance, "ESCALATED")

    notify_citizen(db, grievance, "ESCALATED")
    return escalation


def run_sla_sweep(db: Session, now: datetime | None = None) -> dict[str, int]:
    """Escalate every open grievance whose deadline has passed. Returns a summary."""
    now = now or utcnow()
    open_statuses = [status.value for status in OPEN_STATUSES]
    breached = list(
        db.scalars(
            select(Grievance).where(
                Grievance.status.in_(open_statuses),
                Grievance.deadline.is_not(None),
                Grievance.deadline < now,
                Grievance.duplicate_of_id.is_(None),
            )
        )
    )
    escalated = 0
    for grievance in breached:
        overdue_hours = int((now - grievance.deadline).total_seconds() // 3600)
        result = escalate(
            db,
            grievance,
            f"SLA breached by {overdue_hours}h (deadline {grievance.deadline:%Y-%m-%d %H:%M} UTC)",
        )
        if result:
            escalated += 1
    db.commit()
    return {"checked": len(breached), "escalated": escalated}
