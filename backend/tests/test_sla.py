from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select

from app.models import Escalation, Grievance, Status, utcnow
from app.services.sla import compute_deadline, run_sla_sweep, sla_hours


def test_sla_hours_are_tighter_for_critical(db) -> None:
    critical_resolution, _ = sla_hours(db, None, "CRITICAL")
    low_resolution, _ = sla_hours(db, None, "LOW")
    assert critical_resolution < low_resolution


def test_compute_deadline_uses_sla_hours(db) -> None:
    grievance = db.scalars(select(Grievance)).first()
    deadline = compute_deadline(db, grievance)
    assert deadline is not None
    assert deadline > grievance.submitted_at


def test_sweep_escalates_breached_grievance(db) -> None:
    grievance = db.scalars(
        select(Grievance).where(Grievance.status == Status.ASSIGNED.value)
    ).first()
    assert grievance is not None
    grievance.deadline = utcnow() - timedelta(hours=5)
    db.commit()

    summary = run_sla_sweep(db)
    assert summary["escalated"] >= 1

    db.refresh(grievance)
    assert grievance.status == Status.ESCALATED.value
    assert grievance.escalation_level >= 1
    assert db.scalars(
        select(Escalation).where(Escalation.grievance_id == grievance.id)
    ).first()
