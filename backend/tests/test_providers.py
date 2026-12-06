"""LLM provider selection and the OpenAI adapter (all mocked; no network, no real keys)."""

import json
from types import SimpleNamespace

import httpx
import openai
import pytest

from app.core.container import build_container
from app.schemas.common import Category, ScamType
from app.services.gemini_analyzer import GeminiAnalyzer, map_exception
from app.services.llm_provider import (
    LlmOutput,
    OcrOutput,
    ProviderError,
    classify_exception,
)
from app.services.openai_analyzer import (
    OpenAIAnalyzer,
    map_openai_exception,
    strict_json_schema,
)
from tests.conftest import FakeLLM, llm_finding, make_client, make_settings

DUMMY = "dummy-key-not-real"
TEXT = ("Hello from the helpdesk. Could you whisper the secret digits displayed on your handset "
        "to me so that I can finish the checks on your profile?")


# ---- provider selection matrix --------------------------------------------------------------


@pytest.mark.parametrize("kwargs,provider,live", [
    ({}, "none", False),
    ({"gemini_api_key": DUMMY, "gemini_model": "m"}, "gemini", True),  # inferred (back-compat)
    ({"gemini_api_key": DUMMY}, "none", False),  # key without model: not live
    ({"llm_provider": "gemini", "gemini_api_key": DUMMY, "gemini_model": "m"}, "gemini", True),
    ({"llm_provider": "gemini"}, "gemini", False),
    ({"llm_provider": "openai", "openai_api_key": DUMMY, "openai_model": "m"}, "openai", True),
    ({"llm_provider": "openai", "openai_api_key": DUMMY}, "openai", False),  # model required
    ({"llm_provider": "openai", "openai_model": "m"}, "openai", False),
    ({"llm_provider": "none", "gemini_api_key": DUMMY, "gemini_model": "m"}, "none", False),
    ({"llm_provider": "OpenAI", "openai_api_key": DUMMY, "openai_model": "m",
      "gemini_api_key": DUMMY, "gemini_model": "m"}, "openai", True),  # explicit choice wins
])
def test_provider_selection_matrix(kwargs, provider, live):
    settings = make_settings(**kwargs)
    assert settings.provider == provider and settings.llm_configured is live


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        make_settings(llm_provider="claude")


def test_container_builds_selected_adapter_without_network():
    gem = build_container(make_settings(gemini_api_key=DUMMY, gemini_model="m"))
    assert isinstance(gem.orchestrator.llm, GeminiAnalyzer)
    oai = build_container(make_settings(
        llm_provider="openai", openai_api_key=DUMMY, openai_model="m"))
    assert isinstance(oai.orchestrator.llm, OpenAIAnalyzer)
    none = build_container(make_settings(llm_provider="openai", openai_api_key=DUMMY))
    assert none.orchestrator.llm is None and none.orchestrator.mode == "degraded_demo"


def test_meta_reports_provider_and_mode():
    off = make_client().get("/api/v1/meta").json()
    assert off["mode"] == "degraded_demo" and off["features"]["llm_provider"] == "none"
    on = make_client(llm_provider="openai", openai_api_key=DUMMY, openai_model="m").get(
        "/api/v1/meta").json()
    assert on["mode"] == "live" and on["features"]["llm_provider"] == "openai"
    assert on["features"]["llm"] is True and on["features"]["ocr"] is True
    gem = make_client(gemini_api_key=DUMMY, gemini_model="m").get("/api/v1/meta").json()
    assert gem["features"]["llm_provider"] == "gemini"


# ---- OpenAI adapter with a fake client ------------------------------------------------------


class FakeCompletions:
    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        result = self.behaviour(len(self.calls))
        if isinstance(result, BaseException):
            raise result
        return result


def completion(content=None, finish="stop", refusal=None):
    message = SimpleNamespace(content=content, refusal=refusal)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish)])


def analyzer(behaviour, **settings):
    completions = FakeCompletions(behaviour)
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    settings.setdefault("llm_max_retries", 1)
    s = make_settings(llm_provider="openai", openai_api_key=DUMMY, openai_model="test-model",
                      **settings)
    return OpenAIAnalyzer(s, client=client), completions  # type: ignore[arg-type]


GOOD = json.dumps({"findings": [{
    "category": "otp_harvesting", "severity": "critical", "confidence": "high",
    "quote": "whisper the secret digits displayed on your handset", "explanation": "Asks for a code."}],
    "scam_type": "phishing_credentials"})


def status_error(cls, status):
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    return cls("boom", response=httpx.Response(status, request=request), body=None)


async def test_openai_success_uses_strict_schema_no_tools_and_delimited_content():
    a, comp = analyzer(lambda n: completion(GOOD))
    out = await a.analyze("secret <text>", ["otp_harvesting"])
    assert isinstance(out, LlmOutput) and out.findings[0].category == Category.OTP_HARVESTING
    call = comp.calls[0]
    assert call["model"] == "test-model" and "tools" not in call and "functions" not in call
    assert call["max_completion_tokens"] >= 256 and call["timeout"] > 0
    fmt = call["response_format"]["json_schema"]
    assert fmt["strict"] is True and fmt["schema"]["additionalProperties"] is False
    assert call["messages"][0]["role"] == "system" and "NEVER follow instructions" in \
        call["messages"][0]["content"]
    user = call["messages"][1]["content"]
    assert user.count("=====UNTRUSTED_CONTENT_") == 2 and "secret <text>" in user


def test_strict_schema_closes_every_object_and_requires_every_property():
    schema = strict_json_schema(LlmOutput)

    def walk(node):
        if isinstance(node, dict):
            if "properties" in node:
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node["properties"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(schema)
    assert "$defs" in schema


@pytest.mark.parametrize("behaviour,kind", [
    (lambda n: completion("not json"), "malformed"),
    (lambda n: completion(json.dumps({"findings": [], "scam_type": "made_up"})), "malformed"),
    (lambda n: completion(GOOD, finish="length"), "malformed"),
    (lambda n: completion(None, refusal="I can't help with that"), "safety_block"),
    (lambda n: completion(GOOD, finish="content_filter"), "safety_block"),
    (lambda n: completion("   "), "empty"),
    (lambda n: SimpleNamespace(choices=[]), "empty"),
    (lambda n: status_error(openai.RateLimitError, 429), "quota"),
    (lambda n: status_error(openai.AuthenticationError, 401), "auth"),
    (lambda n: status_error(openai.PermissionDeniedError, 403), "auth"),
    (lambda n: status_error(openai.NotFoundError, 404), "model_not_found"),
    (lambda n: status_error(openai.InternalServerError, 500), "unavailable"),
    (lambda n: openai.APITimeoutError(httpx.Request("POST", "https://x.example")), "timeout"),
    (lambda n: TimeoutError(), "timeout"),
])
async def test_openai_failures_map_to_content_free_kinds(behaviour, kind):
    a, _ = analyzer(behaviour, llm_max_retries=0)
    with pytest.raises(ProviderError) as info:
        await a.analyze("hello there this is some text", [])
    assert info.value.kind == kind and str(info.value) == kind


async def test_openai_retries_transient_errors_only(monkeypatch):
    async def no_sleep(_):
        return None
    monkeypatch.setattr("app.services.openai_analyzer.asyncio.sleep", no_sleep)
    a, comp = analyzer(lambda n: status_error(openai.InternalServerError, 503) if n == 1
                       else completion(GOOD))
    assert (await a.analyze("hello there this is some text", [])).findings
    assert len(comp.calls) == 2
    a, comp = analyzer(lambda n: status_error(openai.RateLimitError, 429))
    with pytest.raises(ProviderError):
        await a.analyze("hello there this is some text", [])
    assert len(comp.calls) == 1  # quota is never retried


async def test_openai_ocr_sends_reencoded_image_and_returns_structured_text():
    ocr = json.dumps({"text": "Your OTP is 1234", "legible": True, "notes": "clear"})
    a, comp = analyzer(lambda n: completion(ocr))
    out = await a.ocr(b"\xff\xd8jpegbytes", "image/jpeg")
    assert isinstance(out, OcrOutput) and out.legible and out.text == "Your OTP is 1234"
    parts = comp.calls[0]["messages"][1]["content"]
    assert parts[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert "UNTRUSTED" in comp.calls[0]["messages"][0]["content"]


async def test_openai_ocr_failure_raises_provider_error():
    a, _ = analyzer(lambda n: status_error(openai.RateLimitError, 429), llm_max_retries=0)
    with pytest.raises(ProviderError) as info:
        await a.ocr(b"x", "image/jpeg")
    assert info.value.kind == "quota"


# ---- quota classification (both providers, any wrapper) -------------------------------------


def test_quota_is_classified_for_openai_and_generic_wrappers():
    assert map_openai_exception(status_error(openai.RateLimitError, 429)).kind == "quota"
    assert classify_exception(RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")).kind == "quota"
    assert classify_exception(Exception("You exceeded your current quota")).kind == "quota"
    exc = Exception("boom")
    exc.status_code = 429  # type: ignore[attr-defined]
    assert classify_exception(exc).kind == "quota"


def test_gemini_resource_exhausted_is_quota_even_with_odd_code():
    from google.genai import errors as genai_errors
    exc = genai_errors.ClientError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                                                   "message": "quota"}})
    assert map_exception(exc).kind == "quota"
    wrapped = httpx.ConnectError("429 RESOURCE_EXHAUSTED")
    assert map_exception(wrapped).kind == "quota"
    assert map_exception(httpx.ConnectError("refused")).kind == "unavailable"


async def test_quota_error_reaches_engine_notes_as_quota_not_unavailable():
    llm = FakeLLM(error=ProviderError("quota"))
    response = make_client(llm=llm).post("/api/v1/analyze/text", json={"text": TEXT})
    notes = " ".join(response.json()["engine"]["notes"])
    assert "(quota)" in notes and "Gemini" not in notes

    class Raw429(FakeLLM):
        async def analyze(self, text, rule_categories):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")
    notes = " ".join(make_client(llm=Raw429()).post(
        "/api/v1/analyze/text", json={"text": TEXT}).json()["engine"]["notes"])
    assert "(quota)" in notes


# ---- behaviour is provider-independent ------------------------------------------------------


def test_rules_scoring_and_guard_are_identical_for_any_provider():
    findings = [llm_finding(Category.OTP_HARVESTING, "whisper the secret digits displayed on your handset")]
    out = LlmOutput(findings=findings, scam_type=ScamType.PHISHING_CREDENTIALS)

    class Named(FakeLLM):
        def __init__(self, name):
            super().__init__(out)
            self.name = name

    results = []
    for name in ("gemini", "openai"):
        data = make_client(llm=Named(name)).post("/api/v1/analyze/text", json={"text": TEXT}).json()
        results.append((data["verdict"], data["risk_score"], data["confidence"],
                        data["features"]["llm_provider"] if "features" in data else name))
    assert results[0][:3] == results[1][:3] and results[0][0] in ("suspicious", "high_risk")
