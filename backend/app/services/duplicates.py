from __future__ import annotations

import math
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ComplaintEmbedding, Grievance, Status, utcnow

settings = get_settings()
NEARBY_DEGREES = 0.01  # ~1.1 km


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def find_duplicate(
    db: Session, grievance: Grievance, embedding: list[float]
) -> tuple[Grievance | None, float]:
    """Nearest open grievance in the same category/area above the similarity threshold."""
    since = utcnow() - timedelta(days=settings.duplicate_window_days)
    query = (
        select(Grievance, ComplaintEmbedding)
        .join(ComplaintEmbedding, ComplaintEmbedding.grievance_id == Grievance.id)
        .where(
            Grievance.id != grievance.id,
            Grievance.duplicate_of_id.is_(None),
            Grievance.submitted_at >= since,
            Grievance.status.notin_([Status.CLOSED.value, Status.REJECTED.value]),
        )
    )
    if grievance.category_id:
        query = query.where(Grievance.category_id == grievance.category_id)

    best: tuple[Grievance | None, float] = (None, 0.0)
    for candidate, candidate_embedding in db.execute(query):
        score = cosine(embedding, candidate_embedding.embedding)
        if grievance.latitude is not None and candidate.latitude is not None:
            near = (
                abs(grievance.latitude - candidate.latitude) <= NEARBY_DEGREES
                and abs((grievance.longitude or 0) - (candidate.longitude or 0)) <= NEARBY_DEGREES
            )
            score = score * (1.05 if near else 0.85)
        if score > best[1]:
            best = (candidate, min(score, 1.0))

    if best[0] is not None and best[1] >= settings.duplicate_threshold:
        return best
    return None, best[1]
