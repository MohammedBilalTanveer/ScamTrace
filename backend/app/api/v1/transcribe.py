"""Consent-driven audio transcription; analysis remains a separate user-confirmed request."""

from fastapi import APIRouter, Depends, Request

from app.core.context import current_request_id
from app.core.errors import AppError, ErrorCode
from app.core.rate_limit import enforce_transcription_rate_limit
from app.schemas.common import InputLanguage
from app.schemas.transcription import TranscriptionResponse
from app.services.transcription.audio import inspect_audio
from app.services.transcription.multipart import parse_audio_form

router = APIRouter(
    tags=["transcription"],
    dependencies=[Depends(enforce_transcription_rate_limit)],
)


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe(request: Request) -> TranscriptionResponse:
    container = request.app.state.container
    service = container.transcription
    if not service.enabled:
        raise AppError(
            ErrorCode.PROVIDER_UNAVAILABLE,
            "Voice transcription is not configured.",
            503,
            retryable=False,
        )

    audio, requested_language = await parse_audio_form(request, container.settings.max_audio_bytes)
    try:
        language = InputLanguage(requested_language)
    except ValueError:
        raise AppError(ErrorCode.INVALID_INPUT, "Check the audio language selection.", 422) from None

    info = inspect_audio(audio, container.settings.max_audio_seconds)
    result = await service.transcribe(audio, info, language)
    return TranscriptionResponse(
        request_id=current_request_id(),
        transcription_status=result.transcription_status,
        transcript=result.transcript,
        transcript_truncated=result.transcript_truncated,
        requested_language=language,
        detected_language=result.detected_language,
        language_source=result.language_source,
        provider=service.provider_name,
        model=service.model,
        audio_format=info.format,
        duration_seconds=result.duration_seconds,
        limitations=result.limitations,
    )
