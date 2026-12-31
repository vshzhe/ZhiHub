from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-only-change-me-please-32-chars-min"


class Settings(BaseSettings):
    """Runtime configuration, read from ZHIHUB_* environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_prefix="ZHIHUB_",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ZhiHub"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://zhihub:zhihub@localhost:5432/zhihub"
    valkey_url: str = "redis://localhost:6379/0"
    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen3:4b"
    ollama_embedding_model: str = "bge-m3"

    session_secret: SecretStr = SecretStr(_DEV_SECRET)
    session_cookie_name: str = "zhihub_session"
    session_ttl_seconds: int = Field(default=60 * 60 * 24 * 7, ge=300)
    cookie_secure: bool = False

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    data_dir: Path = Path("data")
    audit_anchor_dir: Path = Path("data/anchors")
    audit_anchor_interval: int = Field(default=100, ge=10)
    max_upload_bytes: int = Field(default=25 * 1024 * 1024, ge=1024)

    model_profile: Literal["light", "quality"] = "light"

    @property
    def secret_value(self) -> str:
        return self.session_secret.get_secret_value()

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def validate_for_runtime(self) -> None:
        """Fail fast on obviously unsafe production configuration."""
        if not self.is_production:
            return
        if self.secret_value in {_DEV_SECRET, "replace-with-at-least-32-random-characters"}:
            raise RuntimeError("ZHIHUB_SESSION_SECRET must be changed in production")
        if len(self.secret_value) < 32:
            raise RuntimeError("ZHIHUB_SESSION_SECRET must be at least 32 characters")
        if not self.cookie_secure:
            raise RuntimeError("ZHIHUB_COOKIE_SECURE=true is required in production")
