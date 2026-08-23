from __future__ import annotations

from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import (
    Category,
    Department,
    Feedback,
    Grievance,
    Role,
    RoutingFeedback,
    Status,
    User,
    utcnow,
)
from app.schemas import AnalyticsOverview, CountItem, HotspotItem

router = APIRouter(prefix="/analytics", tags=["analytics"])
staff_only = require_roles(Role.OFFICER, Role.DEPARTMENT_ADMIN, Role.SUPER_ADMIN)

PENDING_STATUSES = [Status.SUBMITTED.value, Status.ANALYZING.value, Status.ASSIGNED.value]
PROGRESS_STATUSES = [
    Status.ACKNOWLEDGED.value,
    Status.IN_PROGRESS.value,
    Status.WAITING_FOR_INFORMATION.value,
    Status.REOPENED.value,
    Status.ESCALATED.value,
]
DONE_STATUSES = [Status.RESOLVED.value, Status.CLOSED.value]


@router.get("/overview", response_model=AnalyticsOverview)
def overview(
    department_id: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(staff_only),
) -> AnalyticsOverview:
    query = select(Grievance)
    if department_id:
        query = query.where(Grievance.department_id == department_id)
    grievances = list(db.scalars(query))

    by_status: Counter[str] = Counter()
    by_priority: Counter[str] = Counter()
    by_department: Counter[str] = Counter()
    by_category: Counter[str] = Counter()
    resolution_hours: list[float] = []
    now = utcnow()
    overdue = 0

    department_names = {
        department.id: department.name for department in db.scalars(select(Department))
    }
    category_names = {category.id: category.name for category in db.scalars(select(Category))}

    for grievance in grievances:
        by_status[str(grievance.status)] += 1
        if grievance.priority:
            by_priority[str(grievance.priority)] += 1
        if grievance.department_id:
            by_department[department_names.get(grievance.department_id, "Unknown")] += 1
        if grievance.category_id:
            by_category[category_names.get(grievance.category_id, "Unknown")] += 1
        if grievance.resolved_at:
            resolution_hours.append(
                (grievance.resolved_at - grievance.submitted_at).total_seconds() / 3600
            )
        elif (
            grievance.deadline
            and grievance.deadline < now
            and str(grievance.status) not in DONE_STATUSES
        ):
            overdue += 1

    total = len(grievances)
    resolved = sum(by_status.get(status, 0) for status in DONE_STATUSES)
    duplicates = sum(1 for grievance in grievances if grievance.duplicate_of_id)

    feedback_total = db.scalar(select(func.count(RoutingFeedback.id))) or 0
    feedback_correct = (
        db.scalar(
            select(func.count(RoutingFeedback.id)).where(RoutingFeedback.was_correct.is_(True))
        )
        or 0
    )

    return AnalyticsOverview(
        total=total,
        pending=sum(by_status.get(status, 0) for status in PENDING_STATUSES),
        in_progress=sum(by_status.get(status, 0) for status in PROGRESS_STATUSES),
        resolved=resolved,
        critical=by_priority.get("CRITICAL", 0),
        overdue=overdue,
        duplicates=duplicates,
        average_resolution_hours=(
            round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else None
        ),
        resolution_rate=round(resolved / total * 100, 2) if total else 0.0,
        by_status=[CountItem(label=key, count=value) for key, value in by_status.most_common()],
        by_priority=[
            CountItem(label=key, count=value) for key, value in by_priority.most_common()
        ],
        by_department=[
            CountItem(label=key, count=value) for key, value in by_department.most_common()
        ],
        by_category=[
            CountItem(label=key, count=value) for key, value in by_category.most_common()
        ],
        ai_accuracy=(
            round(feedback_correct / feedback_total * 100, 2) if feedback_total else None
        ),
    )


@router.get("/hotspots", response_model=list[HotspotItem])
def hotspots(
    precision: int = 3,
    db: Session = Depends(get_db),
    _: User = Depends(staff_only),
) -> list[HotspotItem]:
    """Cluster geotagged grievances on a coordinate grid to surface problem areas."""
    grievances = list(
        db.scalars(select(Grievance).where(Grievance.latitude.is_not(None)))
    )
    category_names = {category.id: category.name for category in db.scalars(select(Category))}
    buckets: dict[tuple[float, float], list[Grievance]] = defaultdict(list)
    for grievance in grievances:
        key = (round(grievance.latitude, precision), round(grievance.longitude or 0, precision))
        buckets[key].append(grievance)

    items: list[HotspotItem] = []
    for (latitude, longitude), group in buckets.items():
        categories = Counter(
            category_names.get(grievance.category_id, "Unknown") for grievance in group
        )
        wards = Counter(grievance.ward.name for grievance in group if grievance.ward)
        items.append(
            HotspotItem(
                latitude=latitude,
                longitude=longitude,
                count=len(group),
                top_category=categories.most_common(1)[0][0] if categories else None,
                ward=wards.most_common(1)[0][0] if wards else None,
            )
        )
    items.sort(key=lambda item: item.count, reverse=True)
    return items


@router.get("/satisfaction")
def satisfaction(db: Session = Depends(get_db), _: User = Depends(staff_only)) -> dict:
    ratings = list(db.scalars(select(Feedback.rating)))
    if not ratings:
        return {"count": 0, "average_rating": None, "distribution": {}}
    distribution = Counter(ratings)
    return {
        "count": len(ratings),
        "average_rating": round(sum(ratings) / len(ratings), 2),
        "distribution": {str(key): distribution[key] for key in sorted(distribution)},
    }
