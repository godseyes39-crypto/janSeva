from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class AnalysisResult:
    """Structured AI output for a single grievance."""

    detected_language: str
    translated_text: str
    category_code: str
    subcategory_code: str | None
    summary: str
    sentiment: str
    severity: float
    urgency: float
    affected_people: float
    location_risk: float
    priority_score: float
    priority: str
    confidence: float
    reasons: list[str] = field(default_factory=list)
    model_name: str = "heuristic"
    model_version: str = "1.0"
    raw: dict = field(default_factory=dict)


class AIProvider(Protocol):
    name: str

    def detect_language(self, text: str) -> str: ...

    def translate(self, text: str, source: str, target: str) -> str: ...

    def analyze(self, text: str) -> AnalysisResult: ...

    def embed(self, text: str) -> list[float]: ...

    def transcribe(self, audio_path: str, language_hint: str | None = None) -> tuple[str, str]:
        """Returns (transcript, detected_language)."""
        ...

    def describe_image(self, image_path: str) -> str: ...
