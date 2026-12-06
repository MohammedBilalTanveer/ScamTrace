"""Typed application settings, loaded from environment variables (never from code)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_env: str = "development"
    app_version: str = "0.1.0"

    # Gemini (server-side only)
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = ""
    gemini_timeout_seconds: float = Field(default=20.0, gt=0, le=120)
    gemini_max_retries: int = Field(default=1, ge=0, le=3)
    gemini_max_output_tokens: int = Field(default=1500, ge=256, le=8192)
    llm_concurrency: int = Field(default=4, ge=1, le=32)

    # Threat intelligence
    threat_intel_provider: Literal["none", "google_safe_browsing"] = "none"
    google_safe_browsing_api_key: SecretStr = SecretStr("")
    intel_timeout_seconds: float = Field(default=4.0, gt=0, le=30)
    intel_cache_ttl_seconds: int = Field(default=600, ge=0, le=86400)

    database_url: str = ""  # Reserved. The MVP is stateless; nothing is persisted.

    # HTTP boundary
    frontend_origins: str = "http://localhost:5173"
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = Field(default=20, ge=1, le=10000)
    max_text_chars: int = Field(default=20000, ge=100, le=200000)
    max_url_chars: int = Field(default=2048, ge=64, le=8192)
    max_upload_bytes: int = Field(default=8 * 1024 * 1024, ge=1024, le=32 * 1024 * 1024)
    max_email_bytes: int = Field(default=512 * 1024, ge=1024, le=8 * 1024 * 1024)
    max_image_pixels: int = Field(default=25_000_000, ge=10_000)
    max_image_side: int = Field(default=8000, ge=64)
    log_level: str = "INFO"

    @field_validator("frontend_origins")
    @classmethod
    def _no_wildcard(cls, value: str) -> str:
        if "*" in value:
            raise ValueError("FRONTEND_ORIGINS must list exact origins; wildcards are not allowed")
        return value

    @property
    def origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.frontend_origins.split(",") if o.strip()]

    @property
    def llm_configured(self) -> bool:
        return bool(self.gemini_api_key.get_secret_value() and self.gemini_model)

    @property
    def intel_configured(self) -> bool:
        return (
            self.threat_intel_provider == "google_safe_browsing"
            and bool(self.google_safe_browsing_api_key.get_secret_value())
        )

    @property
    def max_body_bytes(self) -> int:
        """Hard cap on any request body (largest legitimate payload plus multipart overhead)."""
        return max(self.max_upload_bytes, self.max_email_bytes, self.max_text_chars * 4) + 65536


@lru_cache
def get_settings() -> Settings:
    return Settings()
