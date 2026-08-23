"""End-to-end grievance processing pipeline.

Runs as a background job after intake so the citizen never waits for AI:
text/OCR/transcript merge -> language detection -> translation -> AI analysis ->
duplicate detection -> hybrid routing -> assignment -> SLA deadline -> notifications.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import get_provider
from app.database import SessionLocal
from app.models import (
    AIAnalysis,
    Assignment,
    AuditLog,
    Category,
    ComplaintEmbedding,
    Grievance,
    Status,
    StatusHistory,
    Subcategory,
)
from app.services import routing as routing_service
from app.services.duplicates import find_duplicate
from app.services.notifications import notify, notify_citizen
from app.services.sla import compute_deadline

logger = logging.getLogger(__name__)


def _analysis_text(grievance: Grievance) -> str:
    parts = [grievance.original_text or ""]
    for attachment in grievance.attachments:
        if attachment.transcript:
            parts.append(attachment.transcript)
        if attachment.ocr_text:
            parts.append(attachment.ocr_text)
        if attachment.ai_description:
            parts.append(attachment.ai_description)
    if grievance.address_text:
        parts.append(grievance.address_text)
    return "\n".join(part for part in parts if part).strip()


def process_grievance(grievance_id: str, db: Session | None = None) -> Grievance | None:
    owns_session = db is None
    db = db or SessionLocal()
    try:
        grievance = db.get(Grievance, grievance_id)
        if grievance is None:
            return None

        provider = get_provider()
        grievance.status = Status.ANALYZING
        db.flush()

        text = _analysis_text(grievance)
        result = provider.analyze(text)

        category = db.scalars(
            select(Category).where(Category.code == result.category_code)
        ).first()
        subcategory = None
        if result.subcategory_code:
            subcategory = db.scalars(
                select(Subcategory).where(Subcategory.code == result.subcategory_code)
            ).first()

        ward = routing_service.resolve_ward(db, grievance.latitude, grievance.longitude)
        decision = routing_service.route(
            db, category, subcategory.id if subcategory else None, result.priority, ward
        )

        reasons = result.reasons + decision.reasons
        routing_reason = "\n".join(f"• {reason}" for reason in reasons)

        grievance.original_language = result.detected_language
        grievance.translated_text = result.translated_text
        grievance.summary = result.summary
        grievance.sentiment = result.sentiment
        grievance.severity = result.severity
        grievance.priority = result.priority
        grievance.ai_confidence = result.confidence
        grievance.ai_routing_reason = routing_reason
        grievance.category_id = category.id if category else None
        grievance.subcategory_id = subcategory.id if subcategory else None
        grievance.ward_id = ward.id if ward else None
        grievance.department_id = decision.department.id if decision.department else None

        db.add(
            AIAnalysis(
                grievance_id=grievance.id,
                detected_language=result.detected_language,
                translated_text=result.translated_text,
                category_id=category.id if category else None,
                subcategory_id=subcategory.id if subcategory else None,
                predicted_department_id=decision.department.id if decision.department else None,
                priority=result.priority,
                severity=result.severity,
                urgency_score=result.urgency,
                affected_population=int(result.affected_people),
                location_risk=result.location_risk,
                priority_score=result.priority_score,
                sentiment=result.sentiment,
                summary=result.summary,
                confidence=result.confidence,
                routing_reason=routing_reason,
                model_name=result.model_name,
                model_version=result.model_version,
                raw_response=result.raw,
            )
        )

        embedding = provider.embed(result.translated_text or text)
        existing = db.scalars(
            select(ComplaintEmbedding).where(ComplaintEmbedding.grievance_id == grievance.id)
        ).first()
        if existing:
            existing.embedding = embedding
        else:
            db.add(
                ComplaintEmbedding(
                    grievance_id=grievance.id,
                    embedding=embedding,
                    model_name=result.model_name,
                )
            )
        db.flush()

        master, score = find_duplicate(db, grievance, embedding)
        grievance.duplicate_score = round(score, 3)
        if master is not None:
            grievance.duplicate_of_id = master.id
            grievance.status = Status.CLOSED
            grievance.ai_routing_reason = (
                f"{routing_reason}\n• Detected as duplicate of {master.grievance_number} "
                f"(similarity {score:.2f})"
            )
            db.add(
                StatusHistory(
                    grievance_id=grievance.id,
                    old_status=Status.ANALYZING.value,
                    new_status=Status.CLOSED.value,
                    remarks=f"Merged into master grievance {master.grievance_number}",
                )
            )
            notify_citizen(
                db,
                grievance,
                "DUPLICATE",
                f"Track master grievance {master.grievance_number} for updates.",
            )
            db.commit()
            return grievance

        grievance.deadline = compute_deadline(db, grievance)

        if decision.officer is not None:
            db.query(Assignment).filter(
                Assignment.grievance_id == grievance.id, Assignment.is_current.is_(True)
            ).update({"is_current": False})
            db.add(
                Assignment(
                    grievance_id=grievance.id,
                    officer_id=decision.officer.id,
                    assignment_reason=routing_reason,
                )
            )
            grievance.status = Status.ASSIGNED
            notify(db, decision.officer.user_id, grievance, "ASSIGNED")
        else:
            grievance.status = Status.SUBMITTED

        db.add(
            StatusHistory(
                grievance_id=grievance.id,
                old_status=Status.ANALYZING.value,
                new_status=grievance.status.value
                if hasattr(grievance.status, "value")
                else str(grievance.status),
                remarks="Automatic AI analysis and routing",
            )
        )
        db.add(
            AuditLog(
                action="AI_ROUTING",
                entity_type="grievance",
                entity_id=grievance.id,
                new_data={
                    "category": result.category_code,
                    "priority": result.priority,
                    "department": decision.department.code if decision.department else None,
                    "officer_id": decision.officer.id if decision.officer else None,
                    "confidence": result.confidence,
                },
            )
        )
        notify_citizen(db, grievance, "ASSIGNED" if decision.officer else "SUBMITTED")
        db.commit()
        db.refresh(grievance)
        return grievance
    except Exception:
        db.rollback()
        logger.exception("Grievance processing failed for %s", grievance_id)
        raise
    finally:
        if owns_session:
            db.close()
