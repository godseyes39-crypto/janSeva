from functools import lru_cache

from app.ai.base import AIProvider, AnalysisResult
from app.ai.heuristic import HeuristicProvider
from app.config import get_settings


@lru_cache
def get_provider() -> AIProvider:
    settings = get_settings()
    if settings.ai_provider == "openai" and settings.openai_api_key:
        from app.ai.openai_provider import OpenAIProvider

        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            transcribe_model=settings.openai_transcribe_model,
        )
    return HeuristicProvider()


__all__ = ["AIProvider", "AnalysisResult", "HeuristicProvider", "get_provider"]
