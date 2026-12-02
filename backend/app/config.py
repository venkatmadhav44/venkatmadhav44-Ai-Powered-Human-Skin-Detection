"""Application configuration using Pydantic Settings."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "DermaLens AI API"
    API_V1_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "dermalens-dev-secret-key-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'dermalens.db').as_posix()}"
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    UPLOAD_DIR: Path = BACKEND_DIR / "storage" / "uploads"
    HEATMAP_DIR: Path = BACKEND_DIR / "storage" / "heatmaps"
    ML_ENGINE_DIR: Path = PROJECT_ROOT / "ml_engine"


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.HEATMAP_DIR.mkdir(parents=True, exist_ok=True)
