"""Bounded in-memory audio validation for the transcription endpoint."""

import io
import wave
from dataclasses import dataclass
from typing import Literal

from app.core.errors import AppError, ErrorCode

AudioFormat = Literal["webm", "ogg", "mp4", "wav", "mp3"]

_FORMAT_MIME: dict[AudioFormat, str] = {
    "webm": "audio/webm",
    "ogg": "audio/ogg",
    "mp4": "audio/mp4",
    "wav": "audio/wav",
    "mp3": "audio/mpeg",
}


@dataclass(frozen=True)
class AudioInfo:
    format: AudioFormat
    mime_type: str
    duration_seconds: float | None


def _wav_duration(data: bytes) -> float:
    try:
        with wave.open(io.BytesIO(data), "rb") as stream:
            frame_count = stream.getnframes()
            frame_rate = stream.getframerate()
            frame_bytes = stream.getnchannels() * stream.getsampwidth()
            if frame_count <= 0 or frame_rate <= 0 or frame_bytes <= 0:
                raise ValueError
            duration = frame_count / frame_rate
            if len(stream.readframes(frame_count)) < frame_count * frame_bytes:
                raise ValueError
            return duration
    except (EOFError, OSError, ValueError, wave.Error):
        raise AppError(
            ErrorCode.INVALID_INPUT, "The audio file is incomplete or invalid.", 422
        ) from None


def inspect_audio(data: bytes, max_seconds: int) -> AudioInfo:
    """Identify an allowed container from its bytes; never trust the submitted MIME or filename."""
    if len(data) < 1024:
        raise AppError(ErrorCode.INVALID_INPUT, "The audio file is empty or too short.", 422)

    audio_format: AudioFormat
    duration: float | None = None
    if data.startswith(b"\x1a\x45\xdf\xa3"):
        audio_format = "webm"
    elif data.startswith(b"OggS") and len(data) >= 27 and data[4] == 0:
        audio_format = "ogg"
    elif len(data) >= 12 and data[4:8] == b"ftyp":
        box_size = int.from_bytes(data[:4], "big")
        if box_size < 12 or box_size > len(data):
            raise AppError(ErrorCode.INVALID_INPUT, "The audio file is incomplete or invalid.", 422)
        audio_format = "mp4"
    elif data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        audio_format = "wav"
        duration = _wav_duration(data)
        if duration > max_seconds:
            raise AppError(ErrorCode.INPUT_TOO_LARGE, "The recording is too long.", 413)
    elif data.startswith(b"ID3") or (
        len(data) >= 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0
    ):
        audio_format = "mp3"
    else:
        raise AppError(
            ErrorCode.UNSUPPORTED_MEDIA_TYPE, "Use a supported audio recording.", 415
        )

    return AudioInfo(audio_format, _FORMAT_MIME[audio_format], duration)
