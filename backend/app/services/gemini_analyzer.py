"""Gemini provider adapter (official `google-genai` SDK) implementing `ContextAnalyzer`.

The provider-neutral contract (models, prompts, error kinds) lives in `llm_provider`; names are
re-exported here so existing imports keep working.
"""

import asyncio
import json
import logging
import secrets

import httpx
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.services.llm_provider import (
    OCR_INSTRUCTION,
    OCR_USER_PROMPT,
    SYSTEM_INSTRUCTION,
    ContextAnalyzer,
    LlmFinding,
    LlmOutput,
    OcrOutput,
    ProviderError,
    ProviderErrorKind,
    build_prompt,
    build_system_instruction,
    classify_exception,
)

__all__ = [
    "OCR_INSTRUCTION", "SYSTEM_INSTRUCTION", "ContextAnalyzer", "GeminiAnalyzer", "LlmFinding",
    "LlmOutput", "OcrOutput", "ProviderError", "ProviderErrorKind", "build_prompt", "map_exception",
]

log = logging.getLogger("scamtrace.gemini")


def map_exception(exc: BaseException) -> ProviderError:
    """Translate any SDK/network exception to a content-free ProviderError."""
    if isinstance(exc, TimeoutError | httpx.TimeoutException):
        return ProviderError("timeout", retryable=True)
    if isinstance(exc, genai_errors.APIError):
        raw_code = getattr(exc, "code", 0)
        code = raw_code if isinstance(raw_code, int) else 0
        if code == 429 or "resource_exhausted" in str(getattr(exc, "status", "") or "").lower():
            return ProviderError("quota")
        if code in (401, 403):
            return ProviderError("auth")
        if code == 404:
            return ProviderError("model_not_found")
        if code in (408, 504):
            return ProviderError("timeout", retryable=True)
        if code >= 500:
            return ProviderError("unavailable", retryable=True)
        if code == 400:
            return ProviderError("malformed")
        return classify_exception(exc)
    if isinstance(exc, httpx.TransportError | ConnectionError | OSError):
        # A 429 can be wrapped in a transport-level error; never report it as plain unavailable.
        generic = classify_exception(exc)
        return generic if generic.kind == "quota" else ProviderError("unavailable", retryable=True)
    return classify_exception(exc)


class GeminiAnalyzer:
    name = "gemini"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())

    def _config(self, instruction: str, schema: type[BaseModel]) -> types.GenerateContentConfig:
        s = self._settings
        return types.GenerateContentConfig(
            system_instruction=instruction,
            temperature=0.0,
            max_output_tokens=s.llm_max_tokens,
            response_mime_type="application/json",
            response_schema=schema,
            http_options=types.HttpOptions(timeout=int(s.llm_timeout * 1000)),
        )

    async def _call(
        self, contents: object, instruction: str, schema: type[BaseModel],
    ) -> BaseModel:
        s = self._settings
        attempts = s.llm_retries + 1
        last: ProviderError = ProviderError("unavailable")
        for attempt in range(attempts):
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=s.gemini_model, contents=contents,  # type: ignore[arg-type]
                        config=self._config(instruction, schema),
                    ),
                    timeout=s.llm_timeout + 2,
                )
                return self._parse(response, schema)
            except ProviderError as exc:
                last = exc
            except Exception as exc:
                last = map_exception(exc)
            log.warning("provider_error", extra={
                "provider": "gemini", "provider_status": last.kind, "event": "gemini_call"})
            if not last.retryable or attempt == attempts - 1:
                break
            await asyncio.sleep(0.4 * (2 ** attempt) + secrets.randbelow(200) / 1000)
        raise last

    @staticmethod
    def _parse(response: types.GenerateContentResponse, schema: type[BaseModel]) -> BaseModel:
        feedback = response.prompt_feedback
        if feedback is not None and feedback.block_reason is not None:
            raise ProviderError("safety_block")
        candidates = response.candidates or []
        if not candidates:
            raise ProviderError("empty")
        finish = candidates[0].finish_reason
        if finish is not None and finish.name in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII",
                                                  "IMAGE_SAFETY", "IMAGE_PROHIBITED_CONTENT"):
            raise ProviderError("safety_block")
        raw = response.text
        if not raw or not raw.strip():
            raise ProviderError("empty")
        try:
            return schema.model_validate(json.loads(raw))
        except (ValueError, ValidationError):
            raise ProviderError("malformed") from None

    async def analyze(
        self, text: str, rule_categories: list[str], response_language: str = "en",
    ) -> LlmOutput:
        result = await self._call(build_prompt(text, rule_categories),
                                  build_system_instruction(response_language), LlmOutput)
        assert isinstance(result, LlmOutput)
        return result

    async def ocr(self, image_bytes: bytes, mime_type: str) -> OcrOutput:
        parts = [types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                 OCR_USER_PROMPT]
        result = await self._call(parts, OCR_INSTRUCTION, OcrOutput)
        assert isinstance(result, OcrOutput)
        return result
