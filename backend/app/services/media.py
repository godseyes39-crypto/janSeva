"""Attachment storage plus optional OCR / vision enrichment."""

from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic"}
AUDIO_TYPES = {"audio/webm", "audio/mpeg", "audio/mp4", "audio/wav", "audio/x-wav", "audio/ogg"}


def classify_file(mime_type: str | None) -> str:
    if mime_type in IMAGE_TYPES:
        return "IMAGE"
    if mime_type in AUDIO_TYPES:
        return "AUDIO"
    if mime_type == "application/pdf":
        return "DOCUMENT"
    return "OTHER"


def save_upload(upload: UploadFile, subdir: str) -> tuple[Path, int]:
    target_dir = settings.storage_dir / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(upload.filename or "file").suffix[:10]
    path = target_dir / f"{uuid.uuid4().hex}{suffix}"
    with path.open("wb") as handle:
        shutil.copyfileobj(upload.file, handle)
    return path, path.stat().st_size


def extract_ocr_text(image_path: Path) -> str | None:
    """OCR via pytesseract when installed; returns None when unavailable."""
    try:
        import pytesseract  # type: ignore[import-not-found]
        from PIL import Image  # type: ignore[import-not-found]
    except ImportError:
        logger.info("OCR skipped: pytesseract/Pillow not installed")
        return None
    try:
        text = pytesseract.image_to_string(Image.open(image_path), lang="eng+hin+mar")
    except Exception:
        logger.exception("OCR failed for %s", image_path)
        return None
    text = text.strip()
    return text or None
