"""Create the schema and load demo reference data, staff accounts and sample grievances.

Run with: python -m app.seed
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.taxonomy import CATEGORIES, DEPARTMENTS, SLA_HOURS
from app.database import Base, SessionLocal, engine
from app.models import (
    Category,
    Citizen,
    Department,
    Officer,
    Role,
    RoutingRule,
    SLARule,
    Subcategory,
    User,
    Ward,
)
from app.security import hash_password
from app.services.pipeline import process_grievance

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEMO_PASSWORD = "Password@123"

WARDS = [
    {"name": "Pune Ward 12 - Kothrud", "code": "PN-12", "city": "Pune",
     "bbox": (18.48, 18.54, 73.78, 73.84)},
    {"name": "Pune Ward 8 - Shivajinagar", "code": "PN-08", "city": "Pune",
     "bbox": (18.51, 18.56, 73.83, 73.88)},
    {"name": "Pune Ward 21 - Hadapsar", "code": "PN-21", "city": "Pune",
     "bbox": (18.46, 18.52, 73.90, 73.98)},
]

SAMPLE_GRIEVANCES = [
    {
        "text": "माझ्या परिसरामध्ये गेल्या तीन दिवसांपासून पाणी येत नाही. कृपया तातडीने कार्यवाही करावी.",
        "address": "Kothrud, Pune",
        "lat": 18.507,
        "lon": 73.807,
    },
    {
        "text": "Main road near the market has a very large pothole and two accidents already "
                "happened this week. This is dangerous for the entire ward.",
        "address": "Shivajinagar, Pune",
        "lat": 18.531,
        "lon": 73.851,
    },
    {
        "text": "हमारे मोहल्ले में तीन दिनों से कूड़ा नहीं उठाया गया है, बहुत गंदगी है।",
        "address": "Hadapsar, Pune",
        "lat": 18.499,
        "lon": 73.933,
    },
    {
        "text": "Streetlight in front of house number 42 is not working since last week.",
        "address": "Kothrud, Pune",
        "lat": 18.509,
        "lon": 73.812,
    },
    {
        "text": "Main water pipeline has burst and water is flooding into houses. Emergency!",
        "address": "Shivajinagar, Pune",
        "lat": 18.533,
        "lon": 73.855,
    },
    {
        "text": "There is a huge pothole on the main road near the market causing accidents.",
        "address": "Shivajinagar, Pune",
        "lat": 18.5312,
        "lon": 73.8513,
    },
]


def _user(db: Session, name: str, mobile: str, email: str, role: Role, language: str = "en") -> User:
    existing = db.scalars(select(User).where(User.mobile == mobile)).first()
    if existing:
        return existing
    user = User(
        name=name,
        mobile=mobile,
        email=email,
        password_hash=hash_password(DEMO_PASSWORD),
        role=role,
        preferred_language=language,
    )
    db.add(user)
    db.flush()
    return user


def seed(with_samples: bool = True) -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.scalars(select(Department)).first():
            logger.info("Database already seeded; skipping reference data")
        else:
            departments = {}
            for item in DEPARTMENTS:
                department = Department(
                    code=item["code"], name=item["name"], district="Pune"
                )
                db.add(department)
                db.flush()
                departments[item["code"]] = department

            wards = []
            for item in WARDS:
                min_lat, max_lat, min_lon, max_lon = item["bbox"]
                ward = Ward(
                    name=item["name"],
                    code=item["code"],
                    city=item["city"],
                    district="Pune",
                    state="Maharashtra",
                    min_lat=min_lat,
                    max_lat=max_lat,
                    min_lon=min_lon,
                    max_lon=max_lon,
                )
                db.add(ward)
                wards.append(ward)
            db.flush()

            categories = {}
            for item in CATEGORIES:
                category = Category(
                    code=item["code"],
                    name=item["name"],
                    department_id=departments[item["department"]].id,
                )
                db.add(category)
                db.flush()
                categories[item["code"]] = category
                for sub in item.get("subcategories", []):
                    db.add(
                        Subcategory(
                            category_id=category.id, code=sub["code"], name=sub["name"]
                        )
                    )

            for (category_code, priority), hours in SLA_HOURS.items():
                db.add(
                    SLARule(
                        category_id=categories[category_code].id,
                        priority=priority,
                        resolution_hours=hours,
                        escalation_hours=max(1, hours // 2),
                    )
                )

            # Officers: level 1 handles cases, levels 2 and 3 receive escalations.
            officer_specs = [
                ("Sunil Patil", "9000000001", "WATER", wards[0], 1, "Junior Engineer"),
                ("Asha More", "9000000002", "WATER", wards[1], 1, "Junior Engineer"),
                ("Rajesh Kulkarni", "9000000003", "WATER", None, 2, "Executive Engineer"),
                ("Vikram Shinde", "9000000004", "PWD", wards[1], 1, "Site Engineer"),
                ("Neha Joshi", "9000000005", "PWD", None, 2, "Deputy Engineer"),
                ("Imran Shaikh", "9000000006", "SANITATION", wards[2], 1, "Sanitary Inspector"),
                ("Meera Rane", "9000000007", "SANITATION", None, 2, "Ward Officer"),
                ("Prakash Gaikwad", "9000000008", "ELECTRICITY", wards[0], 1, "Lineman Supervisor"),
                ("Sneha Kadam", "9000000009", "ELECTRICITY", None, 2, "Assistant Engineer"),
                ("Anil Deshmukh", "9000000010", "GENERAL", None, 1, "Grievance Officer"),
            ]
            for name, mobile, department_code, ward, level, designation in officer_specs:
                user = _user(
                    db, name, mobile, f"{mobile}@gov.example", Role.OFFICER
                )
                db.add(
                    Officer(
                        user_id=user.id,
                        department_id=departments[department_code].id,
                        ward_id=ward.id if ward else None,
                        designation=designation,
                        employee_code=f"EMP-{mobile[-4:]}",
                        escalation_level=level,
                    )
                )
            db.flush()

            # Ward-specific rule: water complaints in ward 12 go to the water department.
            db.add(
                RoutingRule(
                    category_id=categories["WATER"].id,
                    department_id=departments["WATER"].id,
                    ward_id=wards[0].id,
                    priority_order=10,
                )
            )
            for category in categories.values():
                db.add(
                    RoutingRule(
                        category_id=category.id,
                        department_id=category.department_id,
                        priority_order=100,
                    )
                )

            admin_user = _user(
                db, "Department Admin", "9111111111", "dept.admin@gov.example",
                Role.DEPARTMENT_ADMIN,
            )
            db.add(
                Officer(
                    user_id=admin_user.id,
                    department_id=departments["GENERAL"].id,
                    designation="Department Administrator",
                    employee_code="EMP-ADMIN1",
                    escalation_level=3,
                )
            )
            _user(db, "Super Admin", "9222222222", "super.admin@gov.example", Role.SUPER_ADMIN)
            db.commit()
            logger.info("Reference data, officers and admins created")

        citizen_user = db.scalars(select(User).where(User.mobile == "9333333333")).first()
        if citizen_user is None:
            citizen_user = _user(
                db, "Ramesh Patil", "9333333333", "citizen@example.com", Role.CITIZEN, "mr"
            )
            db.add(
                Citizen(
                    user_id=citizen_user.id,
                    address="Kothrud",
                    city="Pune",
                    district="Pune",
                    state="Maharashtra",
                    pincode="411038",
                )
            )
            db.commit()

        if with_samples:
            from app.models import Grievance, Status, StatusHistory
            from app.routers.grievances import generate_number

            citizen = db.scalars(
                select(Citizen).where(Citizen.user_id == citizen_user.id)
            ).first()
            if db.scalars(select(Grievance)).first() is None:
                ids = []
                for sample in SAMPLE_GRIEVANCES:
                    grievance = Grievance(
                        grievance_number=generate_number(db, citizen.city),
                        citizen_id=citizen.id,
                        original_text=sample["text"],
                        address_text=sample["address"],
                        latitude=sample["lat"],
                        longitude=sample["lon"],
                        status=Status.SUBMITTED,
                    )
                    db.add(grievance)
                    db.flush()
                    db.add(
                        StatusHistory(
                            grievance_id=grievance.id,
                            new_status=Status.SUBMITTED.value,
                            remarks="Seeded sample grievance",
                        )
                    )
                    ids.append(grievance.id)
                db.commit()
                for grievance_id in ids:
                    process_grievance(grievance_id)
                logger.info("Created %s sample grievances", len(ids))

        logger.info("Seed complete. Demo password for every account: %s", DEMO_PASSWORD)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
