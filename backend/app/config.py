from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "JanSeva AI"
    api_prefix: str = "/api/v1"
    database_url: str = f"sqlite:///{BASE_DIR / 'janseva.db'}"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    refresh_token_days: int = 14

    storage_dir: Path = BASE_DIR / "storage"
    max_upload_bytes: int = 15 * 1024 * 1024

    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # AI provider: "heuristic" (offline, default) or "openai".
    ai_provider: str = "heuristic"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    openai_transcribe_model: str = "whisper-1"

    # Tuned for the offline lexical embedding; raise towards 0.85 when using
    # semantic embeddings from the OpenAI provider.
    duplicate_threshold: float = 0.45
    duplicate_window_days: int = 30
    sla_worker_interval_seconds: int = 300
    sla_worker_enabled: bool = True


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    return settings
