"""Hybrid routing engine: AI classification + deterministic government rules.

The AI only proposes a category/priority. The department and officer are always
decided by explicit routing rules, so routing stays auditable and overridable.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    OPEN_STATUSES,
    Assignment,
    Category,
    Department,
    Grievance,
    Officer,
    RoutingRule,
    Ward,
)


@dataclass
class RoutingDecision:
    department: Department | None
    officer: Officer | None
    ward: Ward | None
    reasons: list[str] = field(default_factory=list)
    rule_id: str | None = None


def resolve_ward(db: Session, latitude: float | None, longitude: float | None) -> Ward | None:
    """Bounding-box point-in-ward lookup (PostGIS ST_Contains equivalent)."""
    if latitude is None or longitude is None:
        return None
    return db.scalars(
        select(Ward).where(
            Ward.min_lat <= latitude,
            Ward.max_lat >= latitude,
            Ward.min_lon <= longitude,
            Ward.max_lon >= longitude,
        )
    ).first()


def _officer_load(db: Session, officer_id: str) -> int:
    return (
        db.scalar(
            select(func.count(Assignment.id))
            .join(Grievance, Grievance.id == Assignment.grievance_id)
            .where(
                Assignment.officer_id == officer_id,
                Assignment.is_current.is_(True),
                Grievance.status.in_([status.value for status in OPEN_STATUSES]),
            )
        )
        or 0
    )


def pick_officer(
    db: Session,
    department_id: str,
    ward_id: str | None,
    escalation_level: int = 1,
) -> tuple[Officer | None, str]:
    """Least-loaded available officer, preferring the officer of the complaint's ward."""
    candidates = list(
        db.scalars(
            select(Officer).where(
                Officer.department_id == department_id,
                Officer.is_available.is_(True),
                Officer.escalation_level == escalation_level,
            )
        )
    )
    if not candidates:
        return None, "No available officer at this level in the department"

    ward_matches = [officer for officer in candidates if ward_id and officer.ward_id == ward_id]
    pool = ward_matches or candidates
    pool_with_load = [(officer, _officer_load(db, officer.id)) for officer in pool]
    pool_with_load = [
        (officer, load) for officer, load in pool_with_load if load < officer.max_active_cases
    ] or pool_with_load
    pool_with_load.sort(key=lambda item: item[1])
    officer, load = pool_with_load[0]
    scope = "ward officer" if ward_matches else "department officer"
    return officer, f"Selected least-loaded {scope} ({load} active cases)"


def route(
    db: Session,
    category: Category | None,
    subcategory_id: str | None,
    priority: str,
    ward: Ward | None,
) -> RoutingDecision:
    reasons: list[str] = []
    ward_id = ward.id if ward else None

    query = select(RoutingRule).where(RoutingRule.is_active.is_(True))
    if category:
        query = query.where(
            (RoutingRule.category_id == category.id) | (RoutingRule.category_id.is_(None))
        )
    rules = list(db.scalars(query))

    def rule_score(rule: RoutingRule) -> tuple[int, int]:
        specificity = 0
        if rule.subcategory_id and rule.subcategory_id == subcategory_id:
            specificity += 4
        if rule.category_id and category and rule.category_id == category.id:
            specificity += 3
        if rule.ward_id and rule.ward_id == ward_id:
            specificity += 2
        if rule.priority and rule.priority == priority:
            specificity += 1
        return (-specificity, rule.priority_order)

    applicable = [
        rule
        for rule in rules
        if (rule.ward_id in (None, ward_id)) and (rule.priority in (None, priority))
        and (rule.subcategory_id in (None, subcategory_id))
    ]
    applicable.sort(key=rule_score)

    department: Department | None = None
    officer: Officer | None = None
    rule_id: str | None = None

    if applicable:
        rule = applicable[0]
        rule_id = rule.id
        department = rule.department
        reasons.append(
            f"Matched routing rule #{rule.priority_order} -> {department.name}"
            + (f" for ward {ward.name}" if rule.ward_id and ward else "")
        )
        if rule.target_officer_id:
            officer = db.get(Officer, rule.target_officer_id)
            if officer:
                reasons.append("Rule pins this case to a specific officer")
    elif category and category.department_id:
        department = db.get(Department, category.department_id)
        if department:
            reasons.append(
                f"No explicit rule matched; category '{category.name}' maps to {department.name}"
            )

    if department is None:
        department = db.scalars(select(Department).where(Department.code == "GENERAL")).first()
        if department:
            reasons.append("Fell back to General Administration for manual triage")

    if department and officer is None:
        officer, officer_reason = pick_officer(db, department.id, ward_id)
        reasons.append(officer_reason)

    if ward:
        reasons.append(f"Location resolved to ward '{ward.name}'")

    return RoutingDecision(
        department=department, officer=officer, ward=ward, reasons=reasons, rule_id=rule_id
    )
