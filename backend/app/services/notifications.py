from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Grievance, Notification

TEMPLATES: dict[str, tuple[str, str]] = {
    "SUBMITTED": (
        "Grievance submitted",
        "Your grievance {number} has been submitted successfully and is being analysed.",
    ),
    "ASSIGNED": (
        "Grievance assigned",
        "Your grievance {number} has been assigned to the {department}.",
    ),
    "IN_PROGRESS": (
        "Work in progress",
        "Your grievance {number} is currently being investigated.",
    ),
    "WAITING_FOR_INFORMATION": (
        "Information required",
        "The officer needs more information about grievance {number}.",
    ),
    "RESOLVED": (
        "Grievance resolved",
        "Your grievance {number} has been marked as resolved. Please share your feedback.",
    ),
    "REJECTED": ("Grievance rejected", "Your grievance {number} has been rejected."),
    "REOPENED": ("Grievance reopened", "Your grievance {number} has been reopened."),
    "ESCALATED": (
        "Grievance escalated",
        "Grievance {number} exceeded its resolution deadline and has been escalated.",
    ),
    "DUPLICATE": (
        "Similar grievance found",
        "Your grievance {number} was linked to an existing case reported for the same issue.",
    ),
    "CLOSED": ("Grievance closed", "Your grievance {number} has been closed."),
}


def notify(
    db: Session,
    user_id: str,
    grievance: Grievance | None,
    event: str,
    extra: str | None = None,
) -> Notification:
    title, message = TEMPLATES.get(event, ("Update", "Grievance {number} was updated."))
    context = {
        "number": grievance.grievance_number if grievance else "",
        "department": grievance.department.name if grievance and grievance.department else "the department",
    }
    body = message.format(**context)
    if extra:
        body = f"{body} {extra}"
    notification = Notification(
        user_id=user_id,
        grievance_id=grievance.id if grievance else None,
        title=title,
        message=body,
        notification_type=event,
    )
    db.add(notification)
    return notification


def notify_citizen(db: Session, grievance: Grievance, event: str, extra: str | None = None) -> None:
    citizen = grievance.citizen
    if citizen:
        notify(db, citizen.user_id, grievance, event, extra)
