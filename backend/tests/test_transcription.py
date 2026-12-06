import io
import wave

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.container import build_container
from app.main import create_app
from app.services.llm_provider import ProviderError


class FakeTranscriber:
    name = "openai"
    model = "test-transcription-model"

    def __init__(self, transcript: str = "Your account will be blocked today. Share your OTP.") -> None:
        self.transcript = transcript
        self.calls: list[tuple[bytes, str, str | None]] = []
        self.error: ProviderError | None = None

    async def transcribe(self, audio: bytes, mime_type: str, language: str | None) -> str:
        self.calls.append((audio, mime_type, language))
        if self.error:
            raise self.error
        return self.transcript


def make_client(transcriber=None, **overrides) -> TestClient:
    settings = Settings(
        _env_file=None,
        app_env="test",
        frontend_origins="http://localhost:5173",
        rate_limit_enabled=False,
        **overrides,
    )
    container = build_container(settings, transcriber=transcriber)
    return TestClient(create_app(settings, container=container))


def wav_bytes(seconds: int = 1) -> bytes:
    stream = io.BytesIO()
    with wave.open(stream, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(8000)
        audio.writeframes(b"\0\0" * (8000 * seconds))
    return stream.getvalue()


def test_transcribe_returns_reviewable_text_without_analysing_it():
    transcriber = FakeTranscriber("  Your\u200b bank account needs review.  ")
    client = make_client(transcriber)
    response = client.post(
        "/api/v1/transcribe",
        files={"file": ("untrusted-name.wav", wav_bytes(), "application/octet-stream")},
        data={"input_language": "kn"},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["transcript"] == "Your bank account needs review."
    assert result["transcription_status"] == "completed"
    assert result["requested_language"] == "kn"
    assert result["detected_language"] == "en"
    assert result["language_source"] == "detected_from_transcript"
    assert result["provider"] == "openai"
    assert result["audio_format"] == "wav"
    assert result["duration_seconds"] == 1
    assert transcriber.calls == [(wav_bytes(), "audio/wav", "kn")]


def test_empty_provider_transcript_is_reported_as_empty_not_an_error():
    client = make_client(FakeTranscriber(" \n "))
    response = client.post(
        "/api/v1/transcribe",
        files={"file": ("recording.wav", wav_bytes(), "audio/wav")},
    )

    assert response.status_code == 200
    assert response.json()["transcription_status"] == "empty"
    assert response.json()["transcript"] == ""


def test_invalid_audio_is_rejected_before_provider_call():
    transcriber = FakeTranscriber()
    client = make_client(transcriber)
    response = client.post(
        "/api/v1/transcribe",
        files={"file": ("recording.wav", b"x" * 2048, "audio/wav")},
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert transcriber.calls == []


def test_too_short_audio_is_rejected():
    client = make_client(FakeTranscriber())
    response = client.post(
        "/api/v1/transcribe",
        files={"file": ("recording.wav", b"RIFF....WAVE" + b"x" * 100, "audio/wav")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_INPUT"


def test_measured_wav_duration_is_bounded():
    client = make_client(FakeTranscriber(), max_audio_seconds=1)
    response = client.post(
        "/api/v1/transcribe",
        files={"file": ("recording.wav", wav_bytes(seconds=2), "audio/wav")},
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "INPUT_TOO_LARGE"


def test_unconfigured_provider_returns_explicit_safe_error():
    response = make_client().post(
        "/api/v1/transcribe",
        files={"file": ("recording.wav", wav_bytes(), "audio/wav")},
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "PROVIDER_UNAVAILABLE"
    assert response.json()["error"]["retryable"] is False


def test_provider_failure_does_not_expose_exception_text():
    transcriber = FakeTranscriber()
    transcriber.error = ProviderError("quota")
    response = make_client(transcriber).post(
        "/api/v1/transcribe",
        files={"file": ("recording.wav", wav_bytes(), "audio/wav")},
    )

    assert response.status_code == 503
    assert response.json()["error"]["retryable"] is True
    assert "quota" not in response.text.lower()


def test_meta_discloses_configured_transcription_provider():
    response = make_client(FakeTranscriber()).get("/api/v1/meta")

    assert response.status_code == 200
    meta = response.json()
    assert meta["features"]["voice_transcription"] is True
    assert meta["features"]["transcription_provider"] == "openai"
    assert meta["transcription_status"] == "ok"
    assert meta["privacy"]["transcription_disclosure"]
    assert "voice" in meta["input_modes"]


def test_voice_transcript_source_uses_normal_analysis_with_explicit_provenance():
    response = make_client().post(
        "/api/v1/analyze/text",
        json={
            "text": "Your bank account will be blocked today. Share the OTP you receive.",
            "input_source": "voice_transcript",
        },
    )

    assert response.status_code == 200
    report = response.json()
    assert report["extraction"]["method"] == "voice_transcript"
    assert any("voice recording transcript" in item.lower() for item in report["limitations"])
    assert all(
        finding["evidence"] is None
        or report["extraction"]["text"][
            finding["evidence"]["start"]:finding["evidence"]["end"]
        ] == finding["evidence"]["quote"]
        for finding in report["findings"]
        if finding["evidence"] and finding["evidence"]["start"] is not None
    )
