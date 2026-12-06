"""Bounded transcription orchestration; audio and transcript remain request-scoped."""

import asyncio
import logging
import secrets
import unicodedata
from dataclasses import dataclass
from typing import Literal

from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.schemas.common import DetectedLanguage, InputLanguage
from app.services.circuit_breaker import CircuitBreaker
from app.services.localization.language_detector import detect_language
from app.services.text_normalizer import normalize_text
from app.services.transcription.audio import AudioInfo
from app.services.transcription.providers import (
    TranscriptionProvider,
    map_transcription_exception,
)

log = logging.getLogger("scamtrace.transcription")

_LIMITATION = "Names, numbers and amounts can be misheard. Check the transcript before analysing."
_LANGUAGE_HINT = {
    InputLanguage.EN: "en",
    InputLanguage.HI: "hi",
    InputLanguage.KN: "kn",
    InputLanguage.TA: "ta",
    InputLanguage.TE: "te",
    InputLanguage.BN: "bn",
    InputLanguage.MR: "mr",
}


@dataclass(frozen=True)
class TranscriptionResult:
    transcript: str
    transcript_truncated: bool
    transcription_status: Literal["completed", "empty"]
    detected_language: DetectedLanguage
    language_source: Literal["detected_from_transcript", "requested", "provider"]
    duration_seconds: float | None
    limitations: list[str]


class TranscriptionService:
    def __init__(
        self,
        settings: Settings,
        provider: TranscriptionProvider | None,
    ) -> None:
        self.settings = settings
        self.provider = provider
        self._slots = asyncio.Semaphore(settings.transcribe_max_concurrency)
        self.breaker = CircuitBreaker(
            settings.transcribe_breaker_threshold,
            settings.transcribe_breaker_cooldown_seconds,
        )

    @property
    def enabled(self) -> bool:
        return self.provider is not None

    @property
    def provider_name(self) -> Literal["openai", "gemini", "none"]:
        return self.provider.name if self.provider is not None else "none"

    @property
    def model(self) -> str:
        return self.provider.model if self.provider is not None else ""

    @property
    def status(self) -> str:
        return self.breaker.state if self.enabled else "unconfigured"

    async def transcribe(
        self,
        audio: bytes,
        info: AudioInfo,
        requested_language: InputLanguage,
    ) -> TranscriptionResult:
        provider = self.provider
        if provider is None:
            raise AppError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Voice transcription is not configured.",
                503,
                retryable=False,
            )
        if not self.breaker.allow():
            raise AppError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "Voice transcription is temporarily unavailable. Please try again later.",
                503,
                retryable=True,
            )

        language_hint = _LANGUAGE_HINT.get(requested_language)
        try:
            async with self._slots:
                transcript = await self._provider_call(provider, audio, info.mime_type, language_hint)
            self.breaker.record_success()
        except Exception as exc:
            error = map_transcription_exception(exc)
            self.breaker.record_failure(error.kind)
            log.warning(
                "transcription_provider_error",
                extra={"provider": provider.name, "provider_status": error.kind},
            )
            if error.kind == "timeout":
                raise AppError(
                    ErrorCode.TIMEOUT,
                    "Transcription took too long. You can try again.",
                    504,
                    retryable=True,
                ) from None
            raise AppError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "The transcription service could not complete this request.",
                503,
                retryable=error.retryable or error.kind == "quota",
            ) from None

        if not isinstance(transcript, str):
            raise AppError(
                ErrorCode.PROVIDER_UNAVAILABLE,
                "The transcription service returned an invalid response.",
                503,
            )
        text = unicodedata.normalize("NFC", transcript)
        if not text.strip():
            return TranscriptionResult(
                transcript="",
                transcript_truncated=False,
                transcription_status="empty",
                detected_language=DetectedLanguage.UNKNOWN,
                language_source="detected_from_transcript",
                duration_seconds=info.duration_seconds,
                limitations=[_LIMITATION],
            )

        try:
            normalized = normalize_text(text, self.settings.max_text_chars, truncate=True)
        except AppError as exc:
            if exc.code != ErrorCode.INVALID_INPUT:
                raise
            normalized = None
        transcript_text = normalized.text if normalized else ""
        detected = detect_language(transcript_text).language
        language_source: Literal["detected_from_transcript", "requested", "provider"] = (
            "detected_from_transcript"
        )
        if detected == DetectedLanguage.UNKNOWN and requested_language != InputLanguage.AUTO:
            detected = DetectedLanguage(requested_language.value)
            language_source = "requested"

        limitations = [_LIMITATION]
        if info.duration_seconds is None:
            limitations.append(
                "The recording duration could not be measured from this audio container."
            )
        return TranscriptionResult(
            transcript=transcript_text,
            transcript_truncated=normalized.truncated if normalized else False,
            transcription_status="completed" if transcript_text else "empty",
            detected_language=detected,
            language_source=language_source,
            duration_seconds=info.duration_seconds,
            limitations=limitations,
        )

    async def _provider_call(
        self,
        provider: TranscriptionProvider,
        audio: bytes,
        mime_type: str,
        language: str | None,
    ) -> str:
        attempts = self.settings.transcribe_max_retries + 1
        for attempt in range(attempts):
            try:
                return await asyncio.wait_for(
                    provider.transcribe(audio, mime_type, language),
                    timeout=self.settings.transcribe_timeout_seconds + 2,
                )
            except Exception as exc:
                error = map_transcription_exception(exc)
                if not error.retryable or attempt == attempts - 1:
                    raise error from None
                await asyncio.sleep(0.25 * (2**attempt) + secrets.randbelow(200) / 1000)
        raise AppError(ErrorCode.PROVIDER_UNAVAILABLE, "Transcription is unavailable.", 503)
