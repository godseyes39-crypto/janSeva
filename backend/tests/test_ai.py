from __future__ import annotations

import pytest

from app.ai.heuristic import HeuristicProvider, priority_from_score
from app.services.duplicates import cosine

provider = HeuristicProvider()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("There is a big pothole on the main road", "en"),
        ("हमारे इलाके में तीन दिन से पानी नहीं आ रहा है", "hi"),
        ("आमच्या भागात कचरा उचलला जात नाही आहे", "mr"),
    ],
)
def test_detect_language(text: str, expected: str) -> None:
    assert provider.detect_language(text) == expected


def test_translation_produces_english_signal() -> None:
    translated = provider.translate("पाणी येत नाही", "mr", "en")
    assert "water" in translated.lower()


@pytest.mark.parametrize(
    ("text", "category"),
    [
        ("Huge pothole on the road near the market", "ROAD"),
        ("No water supply in our society for three days", "WATER"),
        ("Garbage has not been collected for a week", "GARBAGE"),
        ("Streetlight in our lane is not working", "STREETLIGHT"),
        ("Sewage drain is overflowing on the street", "DRAINAGE"),
    ],
)
def test_classification(text: str, category: str) -> None:
    assert provider.analyze(text).category_code == category


def test_priority_is_objective_not_sentiment_driven() -> None:
    angry_but_minor = provider.analyze(
        "This is absolutely pathetic and shameful, a streetlight bulb is fused in my lane"
    )
    calm_but_severe = provider.analyze(
        "A water pipeline has burst and is flooding houses, several families are affected"
    )
    assert calm_but_severe.priority_score > angry_but_minor.priority_score


def test_priority_bands() -> None:
    assert priority_from_score(9.0) == "CRITICAL"
    assert priority_from_score(6.5) == "HIGH"
    assert priority_from_score(4.0) == "MEDIUM"
    assert priority_from_score(1.0) == "LOW"


def test_embeddings_separate_similar_and_unrelated_text() -> None:
    a = provider.embed("Huge pothole on the main road near the market causing accidents")
    b = provider.embed("Main road near the market has a very large pothole and accidents happen")
    c = provider.embed("Streetlight in front of house number 42 is not working")
    assert cosine(a, b) > cosine(a, c)
    assert cosine(a, b) > 0.4
