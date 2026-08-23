"""OpenAI-backed provider. Enabled with AI_PROVIDER=openai and OPENAI_API_KEY.

Every LLM output is validated and clamped before it reaches the routing engine; when a
call fails the heuristic provider is used as a fallback so grievance intake never breaks.
"""

from __future__ import annotations

import base64
import json
import logging
import mimetypes
from pathlib import Path

import httpx

from app.ai.base import AnalysisResult
from app.ai.heuristic import HeuristicProvider, priority_from_score
from app.ai.taxonomy import CATEGORIES

logger = logging.getLogger(__name__)
API_BASE = "https://api.openai.com/v1"
VALID_CATEGORY_CODES = {category["code"] for category in CATEGORIES}
VALID_SUBCATEGORY_CODES = {
    sub["code"] for category in CATEGORIES for sub in category.get("subcategories", [])
}

ANALYSIS_PROMPT = """You are the grievance analysis engine of a government citizen
grievance platform. Analyse the citizen complaint and reply with JSON only.

Allowed category codes: {categories}
Allowed subcategory codes: {subcategories}

Return this exact schema:
{{
  "detected_language": "ISO 639-1 code",
  "translated_text": "English translation of the complaint",
  "category_code": "one allowed category code",
  "subcategory_code": "one allowed subcategory code or null",
  "summary": "two sentence factual summary in English",
  "sentiment": "POSITIVE | NEUTRAL | NEGATIVE | HIGHLY_NEGATIVE",
  "severity": 0-10,
  "urgency": 0-10,
  "affected_people": 0-10,
  "location_risk": 0-10,
  "confidence": 0-1,
  "reasons": ["short factual reason", "..."]
}}

Rules:
- Never invent facts that are not in the complaint.
- Score priority on objective safety/urgency/scale, never on how angry the citizen sounds.
- If the complaint does not fit any category, use "OTHER" with low confidence.

Complaint:
\"\"\"{text}\"\"\""""


def _clamp(value, low: float, high: float, default: float) -> float:
    try:
        return max(low, min(high, float(value)))
    except (TypeError, ValueError):
        return default


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, model: str, transcribe_model: str) -> None:
        self.api_key = api_key
        self.model = model
        self.version = model
        self.transcribe_model = transcribe_model
        self.fallback = HeuristicProvider()

    # ------------------------------------------------------------------ helpers
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    def _chat(self, messages: list[dict], json_mode: bool = True) -> str:
        payload: dict = {"model": self.model, "messages": messages, "temperature": 0}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        response = httpx.post(
            f"{API_BASE}/chat/completions", json=payload, headers=self._headers(), timeout=90
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    # ------------------------------------------------------------------- public
    def detect_language(self, text: str) -> str:
        return self.fallback.detect_language(text)

    def translate(self, text: str, source: str, target: str) -> str:
        if source == target:
            return text
        try:
            return self._chat(
                [
                    {
                        "role": "system",
                        "content": (
                            f"Translate the user text from {source} to {target}. "
                            "Reply with the translation only, preserving all facts."
                        ),
                    },
                    {"role": "user", "content": text},
                ],
                json_mode=False,
            ).strip()
        except Exception:
            logger.exception("OpenAI translation failed; falling back")
            return self.fallback.translate(text, source, target)

    def analyze(self, text: str) -> AnalysisResult:
        prompt = ANALYSIS_PROMPT.format(
            categories=", ".join(sorted(VALID_CATEGORY_CODES)),
            subcategories=", ".join(sorted(VALID_SUBCATEGORY_CODES)),
            text=text,
        )
        try:
            data = json.loads(self._chat([{"role": "user", "content": prompt}]))
        except Exception:
            logger.exception("OpenAI analysis failed; falling back to heuristic provider")
            return self.fallback.analyze(text)

        category_code = data.get("category_code")
        if category_code not in VALID_CATEGORY_CODES:
            category_code = "OTHER"
        subcategory_code = data.get("subcategory_code")
        if subcategory_code not in VALID_SUBCATEGORY_CODES:
            subcategory_code = None

        severity = _clamp(data.get("severity"), 0, 10, 5)
        urgency = _clamp(data.get("urgency"), 0, 10, 5)
        affected = _clamp(data.get("affected_people"), 0, 10, 3)
        location_risk = _clamp(data.get("location_risk"), 0, 10, 3)
        score = round(
            severity * 0.40 + urgency * 0.30 + affected * 0.20 + location_risk * 0.10, 2
        )

        return AnalysisResult(
            detected_language=data.get("detected_language") or self.detect_language(text),
            translated_text=data.get("translated_text") or text,
            category_code=category_code,
            subcategory_code=subcategory_code,
            summary=data.get("summary") or text[:240],
            sentiment=str(data.get("sentiment", "NEUTRAL")).upper(),
            severity=severity,
            urgency=urgency,
            affected_people=affected,
            location_risk=location_risk,
            priority_score=score,
            priority=priority_from_score(score),
            confidence=_clamp(data.get("confidence"), 0, 1, 0.5),
            reasons=[str(reason) for reason in data.get("reasons", [])][:6],
            model_name=self.name,
            model_version=self.model,
            raw=data,
        )

    def embed(self, text: str) -> list[float]:
        try:
            response = httpx.post(
                f"{API_BASE}/embeddings",
                json={"model": "text-embedding-3-small", "input": text},
                headers=self._headers(),
                timeout=60,
            )
            response.raise_for_status()
            return response.json()["data"][0]["embedding"]
        except Exception:
            logger.exception("OpenAI embedding failed; falling back")
            return self.fallback.embed(text)

    def transcribe(self, audio_path: str, language_hint: str | None = None) -> tuple[str, str]:
        with open(audio_path, "rb") as handle:
            files = {"file": (Path(audio_path).name, handle, "application/octet-stream")}
            data = {"model": self.transcribe_model, "response_format": "verbose_json"}
            if language_hint:
                data["language"] = language_hint
            response = httpx.post(
                f"{API_BASE}/audio/transcriptions",
                files=files,
                data=data,
                headers=self._headers(),
                timeout=180,
            )
        response.raise_for_status()
        body = response.json()
        return body.get("text", ""), body.get("language", language_hint or "en")

    def describe_image(self, image_path: str) -> str:
        mime = mimetypes.guess_type(image_path)[0] or "image/jpeg"
        encoded = base64.b64encode(Path(image_path).read_bytes()).decode()
        return self._chat(
            [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "This photo was attached to a municipal grievance. Describe the "
                                "visible civic problem, the affected object and the severity in "
                                "under 60 words. Also transcribe any legible text."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{encoded}"},
                        },
                    ],
                }
            ],
            json_mode=False,
        ).strip()
