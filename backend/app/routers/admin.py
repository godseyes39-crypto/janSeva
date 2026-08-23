from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import (
    AuditLog,
    Category,
    Department,
    Officer,
    Role,
    RoutingRule,
    SLARule,
    User,
    Ward,
)
from app.schemas import (
    CategoryOut,
    DepartmentOut,
    OfficerOut,
    RoutingRuleCreate,
    RoutingRuleOut,
    SLARuleCreate,
    SLARuleOut,
    UserOut,
    WardOut,
)
from app.services.sla import run_sla_sweep

router = APIRouter(prefix="/admin", tags=["admin"])
admin_only = require_roles(Role.DEPARTMENT_ADMIN, Role.SUPER_ADMIN)
super_admin_only = require_roles(Role.SUPER_ADMIN)


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db)) -> list[Department]:
    return list(db.scalars(select(Department).order_by(Department.name)))


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.name)))


@router.get("/wards", response_model=list[WardOut])
def list_wards(db: Session = Depends(get_db)) -> list[Ward]:
    return list(db.scalars(select(Ward).order_by(Ward.name)))


@router.get("/officers", response_model=list[OfficerOut])
def list_officers(
    department_id: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(admin_only),
) -> list[Officer]:
    query = select(Officer)
    if department_id:
        query = query.where(Officer.department_id == department_id)
    return list(db.scalars(query))


@router.get("/users", response_model=list[UserOut])
def list_users(
    role: Role | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(super_admin_only),
) -> list[User]:
    query = select(User)
    if role:
        query = query.where(User.role == role.value)
    return list(db.scalars(query.order_by(User.created_at.desc()).limit(500)))


@router.put("/users/{user_id}/active", response_model=UserOut)
def set_user_active(
    user_id: str,
    is_active: bool,
    db: Session = Depends(get_db),
    admin: User = Depends(super_admin_only),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    user.is_active = is_active
    db.add(
        AuditLog(
            user_id=admin.id,
            action="USER_ACTIVE_TOGGLE",
            entity_type="user",
            entity_id=user.id,
            new_data={"is_active": is_active},
        )
    )
    db.commit()
    db.refresh(user)
    return user


# ------------------------------------------------------------- routing rules
@router.get("/routing-rules", response_model=list[RoutingRuleOut])
def list_routing_rules(
    db: Session = Depends(get_db), _: User = Depends(admin_only)
) -> list[RoutingRule]:
    return list(db.scalars(select(RoutingRule).order_by(RoutingRule.priority_order)))


@router.post(
    "/routing-rules", response_model=RoutingRuleOut, status_code=status.HTTP_201_CREATED
)
def create_routing_rule(
    payload: RoutingRuleCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(admin_only),
) -> RoutingRule:
    rule = RoutingRule(**payload.model_dump())
    db.add(rule)
    db.add(
        AuditLog(
            user_id=admin.id,
            action="ROUTING_RULE_CREATE",
            entity_type="routing_rule",
            new_data=payload.model_dump(),
        )
    )
    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/routing-rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_routing_rule(
    rule_id: str, db: Session = Depends(get_db), admin: User = Depends(admin_only)
) -> None:
    rule = db.get(RoutingRule, rule_id)
    if rule is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Routing rule not found")
    rule.is_active = False
    db.add(
        AuditLog(
            user_id=admin.id,
            action="ROUTING_RULE_DISABLE",
            entity_type="routing_rule",
            entity_id=rule_id,
        )
    )
    db.commit()


# ----------------------------------------------------------------- SLA rules
@router.get("/sla-rules", response_model=list[SLARuleOut])
def list_sla_rules(db: Session = Depends(get_db), _: User = Depends(admin_only)) -> list[SLARule]:
    return list(db.scalars(select(SLARule)))


@router.post("/sla-rules", response_model=SLARuleOut, status_code=status.HTTP_201_CREATED)
def create_sla_rule(
    payload: SLARuleCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(admin_only),
) -> SLARule:
    existing = db.scalars(
        select(SLARule).where(
            SLARule.category_id == payload.category_id, SLARule.priority == payload.priority
        )
    ).first()
    if existing:
        existing.resolution_hours = payload.resolution_hours
        existing.escalation_hours = payload.escalation_hours
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return existing
    rule = SLARule(**payload.model_dump())
    db.add(rule)
    db.add(
        AuditLog(
            user_id=admin.id,
            action="SLA_RULE_CREATE",
            entity_type="sla_rule",
            new_data=payload.model_dump(),
        )
    )
    db.commit()
    db.refresh(rule)
    return rule


@router.post("/sla/run-sweep")
def trigger_sla_sweep(db: Session = Depends(get_db), _: User = Depends(admin_only)) -> dict:
    """Manually run the escalation sweep (also runs periodically in the background)."""
    return run_sla_sweep(db)


@router.get("/audit-logs")
def audit_logs(
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(super_admin_only),
) -> list[dict]:
    logs = db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit))
    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "old_data": log.old_data,
            "new_data": log.new_data,
            "created_at": log.created_at,
        }
        for log in logs
    ]
