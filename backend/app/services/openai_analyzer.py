"""OpenAI provider adapter (official `openai` SDK) implementing `ContextAnalyzer`.

Same security posture as the Gemini adapter: untrusted-data delimiting, no tools or function
calls, strict structured output (JSON schema derived from the same Pydantic models), bounded
output tokens, a request timeout, limited jittered retry on transient errors only, and error
kinds that never carry provider text. Nothing is called at construction time.
"""

import asyncio
import base64
import json
import logging
import secrets
from typing import Any

import httpx
import openai
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.services.llm_provider import (
    OCR_INSTRUCTION,
    OCR_USER_PROMPT,
    LlmOutput,
    OcrOutput,
    ProviderError,
    build_prompt,
    build_system_instruction,
    classify_exception,
)

log = logging.getLogger("scamtrace.openai")


def strict_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """JSON schema for `model` in OpenAI strict mode (closed objects, every property required)."""

    def close(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object" or "properties" in node:
                node["additionalProperties"] = False
                node["required"] = list(node.get("properties", {}))
            node.pop("title", None)
            node.pop("default", None)
            for value in node.values():
                close(value)
        elif isinstance(node, list):
            for item in node:
                close(item)

    schema = model.model_json_schema()
    close(schema)
    return schema


def map_openai_exception(exc: BaseException) -> ProviderError:
    """Translate any SDK/network exception to a content-free ProviderError."""
    if isinstance(exc, ProviderError):
        return exc
    if isinstance(exc, TimeoutError | httpx.TimeoutException | openai.APITimeoutError):
        return ProviderError("timeout", retryable=True)
    if isinstance(exc, openai.RateLimitError):
        return ProviderError("quota")  # covers both rate limits and exhausted credit (429)
    if isinstance(exc, openai.AuthenticationError | openai.PermissionDeniedError):
        return ProviderError("auth")
    if isinstance(exc, openai.NotFoundError):
        return ProviderError("model_not_found")
    if isinstance(exc, openai.BadRequestError):
        if getattr(exc, "code", None) == "model_not_found":
            return ProviderError("model_not_found")
        return ProviderError("malformed")
    if isinstance(exc, openai.InternalServerError | openai.APIConnectionError):
        return ProviderError("unavailable", retryable=True)
    if isinstance(exc, openai.APIStatusError):
        return classify_exception(exc)
    return classify_exception(exc)


class OpenAIAnalyzer:
    name = "openai"

    def __init__(self, settings: Settings, client: AsyncOpenAI | None = None) -> None:
        self._settings = settings
        # max_retries=0: retries are done here, with jitter and only for transient kinds.
        self._client = client or AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(), timeout=settings.llm_timeout,
            max_retries=0)

    async def _call(
        self, messages: list[dict[str, Any]], schema: type[BaseModel], schema_name: str,
    ) -> BaseModel:
        s = self._settings
        attempts = s.llm_retries + 1
        last = ProviderError("unavailable")
        for attempt in range(attempts):
            try:
                response = await asyncio.wait_for(
                    self._client.chat.completions.create(
                        model=s.openai_model,
                        messages=messages,  # type: ignore[arg-type]
                        response_format={  # type: ignore[arg-type]
                            "type": "json_schema",
                            "json_schema": {"name": schema_name, "strict": True,
                                            "schema": strict_json_schema(schema)},
                        },
                        max_completion_tokens=s.llm_max_tokens,
                        timeout=s.llm_timeout,
                    ),
                    timeout=s.llm_timeout + 2,
                )
                return self._parse(response, schema)
            except ProviderError as exc:
                last = exc
            except Exception as exc:
                last = map_openai_exception(exc)
            log.warning("provider_error", extra={
                "provider": "openai", "provider_status": last.kind, "event": "openai_call"})
            if not last.retryable or attempt == attempts - 1:
                break
            await asyncio.sleep(0.4 * (2 ** attempt) + secrets.randbelow(200) / 1000)
        raise last

    @staticmethod
    def _parse(response: Any, schema: type[BaseModel]) -> BaseModel:
        choices = getattr(response, "choices", None) or []
        if not choices:
            raise ProviderError("empty")
        choice = choices[0]
        message = choice.message
        if getattr(message, "refusal", None) or choice.finish_reason == "content_filter":
            raise ProviderError("safety_block")
        if choice.finish_reason == "length":
            raise ProviderError("malformed")  # truncated JSON
        raw = message.content
        if not raw or not raw.strip():
            raise ProviderError("empty")
        try:
            return schema.model_validate(json.loads(raw))
        except (ValueError, ValidationError):
            raise ProviderError("malformed") from None

    async def analyze(
        self, text: str, rule_categories: list[str], response_language: str = "en",
    ) -> LlmOutput:
        messages = [
            {"role": "system", "content": build_system_instruction(response_language)},
            {"role": "user", "content": build_prompt(text, rule_categories)},
        ]
        result = await self._call(messages, LlmOutput, "scam_analysis")
        assert isinstance(result, LlmOutput)
        return result

    async def ocr(self, image_bytes: bytes, mime_type: str) -> OcrOutput:
        data_url = f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"
        messages = [
            {"role": "system", "content": OCR_INSTRUCTION},
            {"role": "user", "content": [
                {"type": "text", "text": OCR_USER_PROMPT},
                {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
            ]},
        ]
        result = await self._call(messages, OcrOutput, "image_transcription")
        assert isinstance(result, OcrOutput)
        return result
