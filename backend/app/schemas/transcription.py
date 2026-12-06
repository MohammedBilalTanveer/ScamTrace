"""Typed response model for the additive audio transcription endpoint."""

from typing import Literal

from pydantic import BaseModel

from app.schemas.common import DetectedLanguage, InputLanguage


class TranscriptionResponse(BaseModel):
    request_id: str
    transcription_status: Literal["completed", "empty"]
    transcript: str
    transcript_truncated: bool
    requested_language: InputLanguage
    detected_language: DetectedLanguage
    language_source: Literal["detected_from_transcript", "requested", "provider"]
    provider: Literal["openai", "gemini"]
    model: str
    audio_format: Literal["webm", "ogg", "mp4", "wav", "mp3"]
    duration_seconds: float | None
    limitations: list[str]
