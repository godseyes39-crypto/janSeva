from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_officer, get_current_user
from app.models import (
    Assignment,
    AuditLog,
    Grievance,
    Officer,
    Priority,
    Role,
    RoutingFeedback,
    Status,
    StatusHistory,
    User,
    utcnow,
)
from app.schemas import GrievanceOut, ReassignRequest, StatusUpdate
from app.services.notifications import notify, notify_citizen
from app.services.sla import compute_deadline

router = APIRouter(prefix="/officer", tags=["officer"])

TERMINAL_STATUSES = {Status.RESOLVED, Status.REJECTED, Status.CLOSED}


@router.get("/grievances", response_model=list[GrievanceOut])
def list_grievances(
    status_filter: Status | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
    only_mine: bool = True,
    overdue: bool = False,
    search: str | None = None,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
    officer: Officer = Depends(get_current_officer),
) -> list[Grievance]:
    query = select(Grievance).where(Grievance.department_id == officer.department_id)
    if only_mine:
        query = query.join(Assignment, Assignment.grievance_id == Grievance.id).where(
            Assignment.officer_id == officer.id, Assignment.is_current.is_(True)
        )
    if status_filter:
        query = query.where(Grievance.status == status_filter.value)
    if priority:
        query = query.where(Grievance.priority == priority.value)
    if overdue:
        query = query.where(
            Grievance.deadline.is_not(None),
            Grievance.deadline < utcnow(),
            Grievance.status.notin_([s.value for s in TERMINAL_STATUSES]),
        )
    if search:
        pattern = f"%{search}%"
        query = query.where(
            Grievance.grievance_number.ilike(pattern)
            | Grievance.original_text.ilike(pattern)
            | Grievance.translated_text.ilike(pattern)
        )
    query = query.order_by(Grievance.deadline.is_(None), Grievance.deadline).limit(limit)
    return list(db.scalars(query))


def _load_for_officer(db: Session, grievance_id: str, officer: Officer) -> Grievance:
    grievance = db.get(Grievance, grievance_id)
    if grievance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if grievance.department_id != officer.department_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Grievance belongs to another department")
    return grievance


@router.put("/grievances/{grievance_id}/status", response_model=GrievanceOut)
def update_status(
    grievance_id: str,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    officer: Officer = Depends(get_current_officer),
    user: User = Depends(get_current_user),
) -> Grievance:
    grievance = _load_for_officer(db, grievance_id, officer)
    old_status = str(grievance.status)
    grievance.status = payload.status

    if payload.status in TERMINAL_STATUSES:
        grievance.resolved_at = utcnow()
        assignment = db.scalars(
            select(Assignment).where(
                Assignment.grievance_id == grievance.id, Assignment.is_current.is_(True)
            )
        ).first()
        if assignment:
            assignment.completed_at = utcnow()
    if payload.status == Status.ACKNOWLEDGED:
        assignment = db.scalars(
            select(Assignment).where(
                Assignment.grievance_id == grievance.id, Assignment.is_current.is_(True)
            )
        ).first()
        if assignment and assignment.accepted_at is None:
            assignment.accepted_at = utcnow()

    db.add(
        StatusHistory(
            grievance_id=grievance.id,
            old_status=old_status,
            new_status=payload.status.value,
            changed_by=user.id,
            remarks=payload.remarks,
        )
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="STATUS_CHANGE",
            entity_type="grievance",
            entity_id=grievance.id,
            old_data={"status": old_status},
            new_data={"status": payload.status.value, "remarks": payload.remarks},
        )
    )
    notify_citizen(db, grievance, payload.status.value, payload.remarks)
    db.commit()
    db.refresh(grievance)
    return grievance


@router.put("/grievances/{grievance_id}/reassign", response_model=GrievanceOut)
def reassign(
    grievance_id: str,
    payload: ReassignRequest,
    db: Session = Depends(get_db),
    officer: Officer = Depends(get_current_officer),
    user: User = Depends(get_current_user),
) -> Grievance:
    """Human override of AI routing. The override is stored as model feedback."""
    grievance = db.get(Grievance, grievance_id)
    if grievance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if (
        user.role not in (Role.DEPARTMENT_ADMIN.value, Role.SUPER_ADMIN.value)
        and grievance.department_id != officer.department_id
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Grievance belongs to another department")

    ai_department_id = grievance.department_id
    ai_category_id = grievance.category_id

    if payload.category_id:
        grievance.category_id = payload.category_id
    if payload.department_id:
        grievance.department_id = payload.department_id
    target_officer = None
    if payload.officer_id:
        target_officer = db.get(Officer, payload.officer_id)
        if target_officer is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Officer not found")
        grievance.department_id = target_officer.department_id

    db.query(Assignment).filter(
        Assignment.grievance_id == grievance.id, Assignment.is_current.is_(True)
    ).update({"is_current": False})
    if target_officer:
        db.add(
            Assignment(
                grievance_id=grievance.id,
                officer_id=target_officer.id,
                assigned_by=user.id,
                assignment_reason=payload.reason,
            )
        )
        grievance.status = Status.ASSIGNED
        notify(db, target_officer.user_id, grievance, "ASSIGNED")

    grievance.deadline = compute_deadline(db, grievance)
    db.add(
        RoutingFeedback(
            grievance_id=grievance.id,
            ai_department_id=ai_department_id,
            corrected_department_id=grievance.department_id,
            ai_category_id=ai_category_id,
            corrected_category_id=grievance.category_id,
            was_correct=(
                ai_department_id == grievance.department_id
                and ai_category_id == grievance.category_id
            ),
            reason=payload.reason,
            changed_by=user.id,
        )
    )
    db.add(
        StatusHistory(
            grievance_id=grievance.id,
            old_status=str(grievance.status),
            new_status=str(grievance.status),
            changed_by=user.id,
            remarks=f"Reassigned: {payload.reason}",
        )
    )
    db.add(
        AuditLog(
            user_id=user.id,
            action="REASSIGN",
            entity_type="grievance",
            entity_id=grievance.id,
            old_data={"department_id": ai_department_id, "category_id": ai_category_id},
            new_data={
                "department_id": grievance.department_id,
                "category_id": grievance.category_id,
                "officer_id": payload.officer_id,
                "reason": payload.reason,
            },
        )
    )
    notify_citizen(db, grievance, "ASSIGNED")
    db.commit()
    db.refresh(grievance)
    return grievance


@router.post("/grievances/{grievance_id}/accept", response_model=GrievanceOut)
def accept_assignment(
    grievance_id: str,
    db: Session = Depends(get_db),
    officer: Officer = Depends(get_current_officer),
    user: User = Depends(get_current_user),
) -> Grievance:
    grievance = _load_for_officer(db, grievance_id, officer)
    assignment = db.scalars(
        select(Assignment).where(
            Assignment.grievance_id == grievance.id,
            Assignment.officer_id == officer.id,
            Assignment.is_current.is_(True),
        )
    ).first()
    if assignment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No active assignment for this officer")
    assignment.accepted_at = utcnow()
    old_status = str(grievance.status)
    grievance.status = Status.ACKNOWLEDGED
    db.add(
        StatusHistory(
            grievance_id=grievance.id,
            old_status=old_status,
            new_status=Status.ACKNOWLEDGED.value,
            changed_by=user.id,
            remarks="Officer accepted the assignment",
        )
    )
    notify_citizen(db, grievance, "ACKNOWLEDGED")
    db.commit()
    db.refresh(grievance)
    return grievance
