"""Offline, dependency-free AI provider.

It gives the whole pipeline (language detection, translation, classification,
priority scoring, summarisation, embeddings) a deterministic implementation so the
platform runs and can be demonstrated without any external API key. Swap in the
OpenAI provider via ``AI_PROVIDER=openai`` for production-grade quality.
"""

from __future__ import annotations

import hashlib
import math
import re

from app.ai.base import AnalysisResult
from app.ai.taxonomy import (
    CATEGORIES,
    GLOSSARY,
    HINDI_MARKERS,
    MARATHI_MARKERS,
    NEGATIVE_TERMS,
    SCALE_TERMS,
    STRONG_NEGATIVE_TERMS,
    URGENCY_TERMS,
    category_by_code,
)

EMBEDDING_DIM = 256
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
WORD_RE = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "this", "that", "these",
    "those", "there", "here", "of", "in", "on", "at", "to", "for", "from", "and", "or",
    "but", "very", "has", "have", "had", "it", "its", "we", "our", "my", "i", "please",
    "already", "also", "with", "by", "as", "so", "not", "no", "do", "does", "did",
}
BIGRAM_WEIGHT = 0.4


def _tokens(text: str) -> list[str]:
    return WORD_RE.findall(text.lower())


def _count_terms(text: str, terms) -> float:
    lowered = text.lower()
    total = 0.0
    if isinstance(terms, dict):
        for term, weight in terms.items():
            if term in lowered:
                total += weight
    else:
        for term in terms:
            if term in lowered:
                total += 1.0
    return total


def priority_from_score(score: float) -> str:
    if score >= 8.0:
        return "CRITICAL"
    if score >= 6.0:
        return "HIGH"
    if score >= 3.0:
        return "MEDIUM"
    return "LOW"


class HeuristicProvider:
    name = "heuristic"
    version = "1.0"

    # ---------------------------------------------------------------- language
    def detect_language(self, text: str) -> str:
        if not DEVANAGARI.search(text):
            return "en"
        marathi = sum(1 for marker in MARATHI_MARKERS if marker in text)
        hindi = sum(1 for marker in HINDI_MARKERS if marker in text)
        if marathi > hindi:
            return "mr"
        if hindi > marathi:
            return "hi"
        return "mr"

    def translate(self, text: str, source: str, target: str) -> str:
        if source == target:
            return text
        if target != "en":
            # The offline provider only translates into the canonical language.
            return text
        translated = text
        for term in sorted(GLOSSARY, key=len, reverse=True):
            translated = translated.replace(term, f" {GLOSSARY[term]} ")
        translated = re.sub(r"[\u0900-\u097F]+", " ", translated)
        translated = re.sub(r"\s+", " ", translated).strip(" .,")
        return translated or text

    # ------------------------------------------------------------ classification
    def _score_categories(self, text: str) -> list[tuple[dict, float]]:
        lowered = text.lower()
        scored: list[tuple[dict, float]] = []
        for category in CATEGORIES:
            score = 0.0
            for keyword in category["keywords"]:
                if keyword in lowered:
                    score += 1.0 + min(len(keyword.split()), 2) * 0.5
            scored.append((category, score))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored

    def _pick_subcategory(self, category: dict, text: str) -> str | None:
        lowered = text.lower()
        best: tuple[str, float] | None = None
        for sub in category.get("subcategories", []):
            score = sum(1.0 for keyword in sub["keywords"] if keyword in lowered)
            if score and (best is None or score > best[1]):
                best = (sub["code"], score)
        return best[0] if best else None

    # ------------------------------------------------------------------ scoring
    def _sentiment(self, text: str) -> str:
        negative = _count_terms(text, NEGATIVE_TERMS)
        strong = _count_terms(text, STRONG_NEGATIVE_TERMS)
        if strong:
            return "HIGHLY_NEGATIVE"
        if negative >= 2:
            return "NEGATIVE"
        if negative == 1:
            return "NEUTRAL"
        return "NEUTRAL"

    def _summary(self, text: str, category: dict) -> str:
        clean = re.sub(r"\s+", " ", text).strip()
        sentences = re.split(r"(?<=[.!?।])\s+", clean)
        head = " ".join(sentences[:2]).strip()
        if len(head) > 240:
            head = head[:237].rstrip() + "..."
        return f"{category['name']}: {head}" if head else category["name"]

    def analyze(self, text: str) -> AnalysisResult:
        language = self.detect_language(text)
        translated = self.translate(text, language, "en")
        combined = f"{text}\n{translated}"

        scored = self._score_categories(combined)
        top_category, top_score = scored[0]
        runner_up_score = scored[1][1] if len(scored) > 1 else 0.0
        if top_score == 0.0:
            top_category = category_by_code("OTHER")

        subcategory = self._pick_subcategory(top_category, combined)

        urgency_raw = _count_terms(combined, URGENCY_TERMS)
        scale_raw = _count_terms(combined, SCALE_TERMS)
        duration = self._duration_boost(combined)

        severity = min(10.0, top_category["base_severity"] + urgency_raw * 0.6 + duration)
        urgency = min(10.0, 2.0 + urgency_raw * 1.2 + duration)
        affected_people = min(10.0, 2.0 + scale_raw * 1.5)
        location_risk = min(10.0, 3.0 + scale_raw * 0.8 + urgency_raw * 0.4)

        priority_score = round(
            severity * 0.40 + urgency * 0.30 + affected_people * 0.20 + location_risk * 0.10, 2
        )
        priority = priority_from_score(priority_score)

        if top_score == 0.0:
            confidence = 0.35
        else:
            margin = (top_score - runner_up_score) / top_score
            confidence = round(min(0.97, 0.55 + 0.25 * margin + min(top_score, 6.0) * 0.05), 2)

        reasons = [
            f"Detected language: {language}",
            f"Matched {int(top_score)} keyword signal(s) for category '{top_category['name']}'",
            f"Priority score {priority_score} -> {priority}"
            f" (severity {severity:.1f}, urgency {urgency:.1f},"
            f" affected {affected_people:.1f}, location risk {location_risk:.1f})",
        ]
        if subcategory:
            reasons.append(f"Subcategory identified as '{subcategory}'")

        return AnalysisResult(
            detected_language=language,
            translated_text=translated,
            category_code=top_category["code"],
            subcategory_code=subcategory,
            summary=self._summary(translated if language != "en" else text, top_category),
            sentiment=self._sentiment(combined),
            severity=round(severity, 2),
            urgency=round(urgency, 2),
            affected_people=round(affected_people, 2),
            location_risk=round(location_risk, 2),
            priority_score=priority_score,
            priority=priority,
            confidence=confidence,
            reasons=reasons,
            model_name=self.name,
            model_version=self.version,
            raw={"category_scores": {c["code"]: s for c, s in scored if s}},
        )

    def _duration_boost(self, text: str) -> float:
        match = re.search(r"(\d+)\s*(day|days|week|weeks|month|months|दिवस|दिन|महिने|महीने)", text)
        if not match:
            return 0.0
        amount = int(match.group(1))
        unit = match.group(2)
        if unit in {"week", "weeks"}:
            amount *= 7
        if unit in {"month", "months", "महिने", "महीने"}:
            amount *= 30
        return min(3.0, amount * 0.3)

    # --------------------------------------------------------------- embeddings
    def embed(self, text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIM
        tokens = [token for token in _tokens(text) if token not in STOPWORDS and len(token) > 1]
        grams = [(token, 1.0) for token in tokens]
        grams += [
            (f"{a}_{b}", BIGRAM_WEIGHT) for a, b in zip(tokens, tokens[1:], strict=False)
        ]
        for gram, weight in grams:
            digest = hashlib.md5(gram.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign * weight
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]

    # ------------------------------------------------------------------- media
    def transcribe(self, audio_path: str, language_hint: str | None = None) -> tuple[str, str]:
        raise NotImplementedError(
            "Offline provider cannot transcribe audio. Use the browser speech-to-text in the "
            "citizen app, or set AI_PROVIDER=openai for server-side transcription."
        )

    def describe_image(self, image_path: str) -> str:
        raise NotImplementedError(
            "Offline provider cannot describe images. Set AI_PROVIDER=openai for vision analysis."
        )
