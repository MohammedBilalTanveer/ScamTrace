"""Typed application settings, loaded from environment variables (never from code)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_env: str = "development"
    app_version: str = "0.1.0"

    # AI contextual check provider: gemini | openai | none. Empty = infer (gemini when its key and
    # model are set, otherwise none) so existing Gemini-only deployments keep working unchanged.
    llm_provider: str = ""
    # Provider-neutral overrides; unset falls back to the GEMINI_* values below.
    llm_timeout_seconds: float | None = Field(default=None, gt=0, le=120)
    llm_max_retries: int | None = Field(default=None, ge=0, le=3)
    llm_max_output_tokens: int | None = Field(default=None, ge=256, le=16384)

    # OpenAI (server-side only). No default model: OPENAI_MODEL is required for provider=openai.
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = ""
    openai_transcribe_model: str = ""

    # Gemini (server-side only)
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = ""
    gemini_transcribe_model: str = ""
    gemini_timeout_seconds: float = Field(default=20.0, gt=0, le=120)
    gemini_max_retries: int = Field(default=1, ge=0, le=3)
    gemini_max_output_tokens: int = Field(default=1500, ge=256, le=8192)
    llm_concurrency: int = Field(default=4, ge=1, le=32)
    # Circuit breaker: after this many consecutive provider failures, skip the provider for the
    # cooldown and return rules-only (partial) results.
    llm_breaker_threshold: int = Field(default=3, ge=1, le=50)
    llm_breaker_cooldown_seconds: float = Field(default=60.0, ge=0, le=3600)

    # Audio transcription is a separate, opt-in capability and never inherits the analysis provider.
    transcribe_provider: Literal["openai", "gemini", "none"] = "none"
    transcribe_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    transcribe_max_retries: int = Field(default=1, ge=0, le=2)
    transcribe_max_concurrency: int = Field(default=2, ge=1, le=16)
    transcribe_rate_limit_per_minute: int = Field(default=6, ge=1, le=1000)
    transcribe_breaker_threshold: int = Field(default=3, ge=1, le=50)
    transcribe_breaker_cooldown_seconds: float = Field(default=60.0, ge=0, le=3600)
    max_audio_bytes: int = Field(default=5 * 1024 * 1024, ge=1024, le=32 * 1024 * 1024)
    max_audio_seconds: int = Field(default=120, ge=1, le=600)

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

    @field_validator("llm_provider")
    @classmethod
    def _known_provider(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in {"", "gemini", "openai", "none"}:
            raise ValueError("LLM_PROVIDER must be gemini, openai or none")
        return value

    @property
    def provider(self) -> str:
        """The provider in effect: 'gemini', 'openai' or 'none' (no AI check)."""
        if self.llm_provider:
            return self.llm_provider
        return "gemini" if self.gemini_api_key.get_secret_value() and self.gemini_model else "none"

    @property
    def llm_configured(self) -> bool:
        """Live mode only when the selected provider has both a key and a model."""
        if self.provider == "gemini":
            return bool(self.gemini_api_key.get_secret_value() and self.gemini_model)
        if self.provider == "openai":
            return bool(self.openai_api_key.get_secret_value() and self.openai_model)
        return False

    @property
    def llm_timeout(self) -> float:
        return self.llm_timeout_seconds or self.gemini_timeout_seconds

    @property
    def llm_retries(self) -> int:
        return self.gemini_max_retries if self.llm_max_retries is None else self.llm_max_retries

    @property
    def llm_max_tokens(self) -> int:
        if self.llm_max_output_tokens:
            return self.llm_max_output_tokens
        # OpenAI reasoning models spend part of this budget on hidden reasoning.
        return 4096 if self.provider == "openai" else self.gemini_max_output_tokens

    @property
    def intel_configured(self) -> bool:
        return (
            self.threat_intel_provider == "google_safe_browsing"
            and bool(self.google_safe_browsing_api_key.get_secret_value())
        )

    @property
    def openai_transcription_configured(self) -> bool:
        return bool(self.openai_api_key.get_secret_value() and self.openai_transcribe_model)

    @property
    def gemini_transcription_configured(self) -> bool:
        return bool(self.gemini_api_key.get_secret_value() and self.gemini_transcribe_model)

    @property
    def max_body_bytes(self) -> int:
        """Hard cap on any request body (largest legitimate payload plus multipart overhead)."""
        return max(
            self.max_upload_bytes, self.max_email_bytes, self.max_audio_bytes, self.max_text_chars * 4
        ) + 65536


@lru_cache
def get_settings() -> Settings:
    return Settings()
