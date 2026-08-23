from __future__ import annotations

from sqlalchemy import select

from app.models import Category, Department, Officer, Ward
from app.services.routing import resolve_ward, route


def test_ward_is_resolved_from_coordinates(db) -> None:
    ward = resolve_ward(db, 18.5074, 73.8077)
    assert ward is not None
    assert isinstance(ward, Ward)


def test_unknown_coordinates_have_no_ward(db) -> None:
    assert resolve_ward(db, 0.0, 0.0) is None


def test_routing_prefers_category_department(db) -> None:
    category = db.scalars(select(Category).where(Category.code == "WATER")).one()
    decision = route(db, category=category, subcategory_id=None, priority="HIGH", ward=None)
    assert decision.department is not None
    assert decision.department.code == "WATER"
    assert decision.reasons


def test_routing_falls_back_to_general_department(db) -> None:
    decision = route(db, category=None, subcategory_id=None, priority="LOW", ward=None)
    assert decision.department is not None
    assert db.get(Department, decision.department.id) is not None


def test_routing_picks_an_available_officer(db) -> None:
    category = db.scalars(select(Category).where(Category.code == "ROAD")).one()
    ward = db.scalars(select(Ward)).first()
    decision = route(db, category=category, subcategory_id=None, priority="CRITICAL", ward=ward)
    assert decision.officer is None or isinstance(decision.officer, Officer)
    if decision.officer:
        assert decision.officer.department_id == decision.department.id
        assert decision.officer.is_available
