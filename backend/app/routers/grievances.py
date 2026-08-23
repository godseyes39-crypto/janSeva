from __future__ import annotations

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import get_provider
from app.config import get_settings
from app.database import get_db
from app.deps import get_current_citizen, get_current_user
from app.models import (
    Assignment,
    Attachment,
    Citizen,
    Feedback,
    Grievance,
    Officer,
    Role,
    Status,
    StatusHistory,
    User,
    utcnow,
)
from app.schemas import (
    AnalyzeRequest,
    AttachmentOut,
    FeedbackCreate,
    GrievanceCreate,
    GrievanceDetail,
    GrievanceOut,
    ReopenRequest,
    StatusHistoryOut,
    TranslateRequest,
)
from app.services.media import classify_file, extract_ocr_text, save_upload
from app.services.notifications import notify_citizen
from app.services.pipeline import process_grievance

router = APIRouter(tags=["grievances"])
settings = get_settings()


def generate_number(db: Session, city: str | None) -> str:
    year = utcnow().year
    prefix = (city or "GEN")[:2].upper()
    count = db.scalar(select(func.count(Grievance.id))) or 0
    return f"GRV-{prefix}-{year}-{count + 1:06d}"


def _visible(db: Session, user: User, grievance: Grievance) -> bool:
    if user.role in (Role.SUPER_ADMIN.value, Role.DEPARTMENT_ADMIN.value, Role.SUPER_ADMIN):
        return True
    if user.role in (Role.OFFICER.value, Role.OFFICER):
        officer = db.scalars(select(Officer).where(Officer.user_id == user.id)).first()
        return bool(officer and grievance.department_id == officer.department_id)
    citizen = db.scalars(select(Citizen).where(Citizen.user_id == user.id)).first()
    return bool(citizen and grievance.citizen_id == citizen.id)


def _detail(db: Session, grievance: Grievance) -> GrievanceDetail:
    detail = GrievanceDetail.model_validate(grievance)
    assignment = db.scalars(
        select(Assignment).where(
            Assignment.grievance_id == grievance.id, Assignment.is_current.is_(True)
        )
    ).first()
    if assignment:
        detail.assigned_officer_name = assignment.officer.user.name
    detail.related_grievances = list(
        db.scalars(
            select(Grievance.grievance_number).where(Grievance.duplicate_of_id == grievance.id)
        )
    )
    return detail


@router.post("/grievances", response_model=GrievanceOut, status_code=status.HTTP_201_CREATED)
def create_grievance(
    payload: GrievanceCreate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    citizen: Citizen = Depends(get_current_citizen),
) -> Grievance:
    grievance = Grievance(
        grievance_number=generate_number(db, citizen.city),
        citizen_id=citizen.id,
        original_text=payload.text,
        original_language=payload.language,
        address_text=payload.address_text,
        latitude=payload.latitude,
        longitude=payload.longitude,
        status=Status.SUBMITTED,
    )
    db.add(grievance)
    db.flush()
    db.add(
        StatusHistory(
            grievance_id=grievance.id,
            new_status=Status.SUBMITTED.value,
            changed_by=citizen.user_id,
            remarks="Grievance submitted by citizen",
        )
    )
    notify_citizen(db, grievance, "SUBMITTED")
    db.commit()
    db.refresh(grievance)

    # AI work happens out of band so the citizen gets an instant acknowledgement.
    background.add_task(process_grievance, grievance.id)
    return grievance


@router.post(
    "/grievances/{grievance_id}/attachments",
    response_model=AttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
def upload_attachment(
    grievance_id: str,
    background: BackgroundTasks,
    file: UploadFile = File(...),
    transcript: str | None = Form(default=None),
    reanalyze: bool = Form(default=True),
    db: Session = Depends(get_db),
    citizen: Citizen = Depends(get_current_citizen),
) -> Attachment:
    grievance = db.get(Grievance, grievance_id)
    if grievance is None or grievance.citizen_id != citizen.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")

    path, size = save_upload(file, subdir=grievance.id)
    if size > settings.max_upload_bytes:
        path.unlink(missing_ok=True)
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "File too large")

    file_type = classify_file(file.content_type)
    attachment = Attachment(
        grievance_id=grievance.id,
        file_url=f"/media/{grievance.id}/{path.name}",
        file_name=file.filename,
        file_type=file_type,
        mime_type=file.content_type,
        file_size=size,
        transcript=transcript,
    )

    provider = get_provider()
    if file_type == "IMAGE":
        attachment.ocr_text = extract_ocr_text(path)
        try:
            attachment.ai_description = provider.describe_image(str(path))
        except NotImplementedError:
            attachment.ai_description = None
        except Exception:  # pragma: no cover - provider/network failure
            attachment.ai_description = None
    elif file_type == "AUDIO" and not transcript:
        try:
            text, language = provider.transcribe(str(path), grievance.original_language)
            attachment.transcript = text
            grievance.original_language = grievance.original_language or language
        except NotImplementedError:
            attachment.transcript = None
        except Exception:  # pragma: no cover - provider/network failure
            attachment.transcript = None

    db.add(attachment)
    db.commit()
    db.refresh(attachment)

    if reanalyze:
        background.add_task(process_grievance, grievance.id)
    return attachment


@router.get("/citizens/grievances", response_model=list[GrievanceOut])
def my_grievances(
    status_filter: Status | None = None,
    db: Session = Depends(get_db),
    citizen: Citizen = Depends(get_current_citizen),
) -> list[Grievance]:
    query = select(Grievance).where(Grievance.citizen_id == citizen.id)
    if status_filter:
        query = query.where(Grievance.status == status_filter.value)
    return list(db.scalars(query.order_by(Grievance.submitted_at.desc())))


@router.get("/grievances/{grievance_id}", response_model=GrievanceDetail)
def get_grievance(
    grievance_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> GrievanceDetail:
    grievance = db.get(Grievance, grievance_id)
    if grievance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if not _visible(db, user, grievance):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this grievance")
    return _detail(db, grievance)


@router.get("/grievances/by-number/{number}", response_model=GrievanceDetail)
def get_grievance_by_number(
    number: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> GrievanceDetail:
    grievance = db.scalars(
        select(Grievance).where(Grievance.grievance_number == number)
    ).first()
    if grievance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if not _visible(db, user, grievance):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this grievance")
    return _detail(db, grievance)


@router.get("/grievances/{grievance_id}/timeline", response_model=list[StatusHistoryOut])
def timeline(
    grievance_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[StatusHistory]:
    grievance = db.get(Grievance, grievance_id)
    if grievance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if not _visible(db, user, grievance):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not allowed to view this grievance")
    return list(
        db.scalars(
            select(StatusHistory)
            .where(StatusHistory.grievance_id == grievance_id)
            .order_by(StatusHistory.created_at)
        )
    )


@router.post("/grievances/{grievance_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    grievance_id: str,
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    citizen: Citizen = Depends(get_current_citizen),
) -> dict:
    grievance = db.get(Grievance, grievance_id)
    if grievance is None or grievance.citizen_id != citizen.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if grievance.status not in (Status.RESOLVED, Status.CLOSED):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Feedback is only allowed after resolution"
        )
    existing = db.scalars(select(Feedback).where(Feedback.grievance_id == grievance_id)).first()
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "Feedback already submitted")

    db.add(
        Feedback(
            grievance_id=grievance_id,
            citizen_id=citizen.id,
            rating=payload.rating,
            resolved_successfully=payload.resolved_successfully,
            comment=payload.comment,
        )
    )
    if grievance.status == Status.RESOLVED and payload.resolved_successfully:
        grievance.status = Status.CLOSED
        db.add(
            StatusHistory(
                grievance_id=grievance_id,
                old_status=Status.RESOLVED.value,
                new_status=Status.CLOSED.value,
                changed_by=citizen.user_id,
                remarks="Closed after citizen feedback",
            )
        )
    db.commit()
    return {"message": "Feedback recorded"}


@router.post("/grievances/{grievance_id}/reopen", response_model=GrievanceOut)
def reopen(
    grievance_id: str,
    payload: ReopenRequest,
    db: Session = Depends(get_db),
    citizen: Citizen = Depends(get_current_citizen),
) -> Grievance:
    grievance = db.get(Grievance, grievance_id)
    if grievance is None or grievance.citizen_id != citizen.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grievance not found")
    if grievance.status not in (Status.RESOLVED, Status.CLOSED, Status.REJECTED):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only closed grievances can be reopened")

    old_status = str(grievance.status)
    grievance.status = Status.REOPENED
    grievance.resolved_at = None
    db.add(
        StatusHistory(
            grievance_id=grievance_id,
            old_status=old_status,
            new_status=Status.REOPENED.value,
            changed_by=citizen.user_id,
            remarks=payload.reason,
        )
    )
    notify_citizen(db, grievance, "REOPENED")
    db.commit()
    db.refresh(grievance)
    return grievance


# --------------------------------------------------------------- AI utilities
@router.post("/ai/analyze")
def analyze_text(payload: AnalyzeRequest, _: User = Depends(get_current_user)) -> dict:
    """Preview the AI analysis without creating a grievance."""
    result = get_provider().analyze(payload.text)
    return result.__dict__


@router.post("/ai/translate")
def translate_text(payload: TranslateRequest, _: User = Depends(get_current_user)) -> dict:
    provider = get_provider()
    source = payload.source or provider.detect_language(payload.text)
    return {
        "source": source,
        "target": payload.target,
        "text": provider.translate(payload.text, source, payload.target),
    }


@router.post("/ai/transcribe")
def transcribe_audio(
    file: UploadFile = File(...), language: str | None = Form(default=None),
    _: User = Depends(get_current_user),
) -> dict:
    path, _size = save_upload(file, subdir="transcribe")
    try:
        text, detected = get_provider().transcribe(str(path), language)
    except NotImplementedError as exc:
        raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, str(exc)) from exc
    return {"text": text, "language": detected}
