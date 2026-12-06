"""Unit tests: risk engine, confidence, evidence validation, Scam DNA, Gemini adapter, intel."""

import base64
import hashlib
import json
from types import SimpleNamespace

import httpx
import pytest

from app.core.config import Settings
from app.schemas.analysis import Evidence, Finding
from app.schemas.common import (
    Category,
    Certainty,
    Confidence,
    EvidenceSource,
    IntelStatus,
    Severity,
    StageName,
    Verdict,
)
from app.services.evidence_validator import locate_quote, sanitize_model_text
from app.services.gemini_analyzer import GeminiAnalyzer, ProviderError, map_exception
from app.services.risk_engine import compute_confidence, compute_risk
from app.services.rule_engine import RawFinding
from app.services.scam_dna_builder import build_scam_dna
from app.services.threat_intelligence import (
    GoogleSafeBrowsingProvider,
    NoneProvider,
    url_expressions,
)


def raw(cat, sev=Severity.HIGH, conf=Confidence.HIGH, src=EvidenceSource.RULE_ENGINE, start=0):
    return RawFinding(cat, sev, conf, "t", "e", "a", src, quote="q", start=start,
                      end=None if start is None else start + 1)


# ---- risk -----------------------------------------------------------------------------------


def test_empty_is_zero_and_no_strong_indicators():
    r = compute_risk([])
    assert r.score == 0 and r.verdict == Verdict.NO_STRONG_INDICATORS


def test_same_category_is_not_double_counted():
    one = compute_risk([raw(Category.UPFRONT_PAYMENT)]).score
    many = compute_risk([raw(Category.UPFRONT_PAYMENT, start=i) for i in range(5)]).score
    assert one == many


def test_severity_scales_contribution():
    low = compute_risk([raw(Category.FEAR_OR_THREAT, Severity.LOW)]).score
    high = compute_risk([raw(Category.FEAR_OR_THREAT, Severity.HIGH)]).score
    assert low < high


def test_score_capped_at_100():
    every = [raw(c) for c in Category]
    assert compute_risk(every).score == 100


def test_corroboration_bonus_requires_request_and_pressure():
    request_only = compute_risk([raw(Category.OTP_HARVESTING)]).score
    both = compute_risk([raw(Category.OTP_HARVESTING), raw(Category.URGENCY_PRESSURE)]).score
    assert both > request_only + 9


def test_explicit_otp_request_alone_is_at_least_suspicious():
    assert compute_risk([raw(Category.OTP_HARVESTING, Severity.CRITICAL)]).verdict in (
        Verdict.SUSPICIOUS, Verdict.HIGH_RISK)


def test_malicious_reputation_match_dominates():
    assert compute_risk([raw(Category.MALICIOUS_REPUTATION_MATCH, Severity.CRITICAL)]).score >= 60


def test_llm_low_confidence_not_scored_but_medium_is():
    low = raw(Category.OTP_HARVESTING, src=EvidenceSource.LLM_CONTEXTUAL, conf=Confidence.LOW)
    med = raw(Category.OTP_HARVESTING, src=EvidenceSource.LLM_CONTEXTUAL, conf=Confidence.MEDIUM)
    assert compute_risk([low]).score == 0 and compute_risk([med]).score > 0


def test_coercion_bonus_for_official_with_threat():
    base = compute_risk([raw(Category.AUTHORITY_IMPERSONATION), raw(Category.FEAR_OR_THREAT)])
    assert base.score >= 59


@pytest.mark.parametrize("score,verdict", [(0, Verdict.NO_STRONG_INDICATORS), (19, Verdict.NO_STRONG_INDICATORS),
                                           (20, Verdict.SOME_CONCERNS), (39, Verdict.SOME_CONCERNS),
                                           (40, Verdict.SUSPICIOUS), (69, Verdict.SUSPICIOUS),
                                           (70, Verdict.HIGH_RISK), (100, Verdict.HIGH_RISK)])
def test_band_boundaries(score, verdict):
    from app.services.risk_engine import band_for
    assert band_for(score)[0] == verdict


# ---- confidence is separate from risk -------------------------------------------------------


def conf(findings, **kw):
    base = {"findings": findings, "text_len": 200, "extraction_complete": True, "llm_used": False,
            "llm_agreed": False, "intel_status": IntelStatus.NOT_REQUESTED}
    base.update(kw)
    return compute_confidence(**base)


def test_high_risk_can_have_low_confidence_when_input_is_tiny():
    f = [raw(Category.OTP_HARVESTING)]
    assert compute_risk(f).score >= 40 and conf(f, text_len=15) == Confidence.LOW


def test_incomplete_extraction_caps_confidence_low():
    assert conf([raw(Category.OTP_HARVESTING), raw(Category.URGENCY_PRESSURE)],
                extraction_complete=False) == Confidence.LOW


def test_no_findings_confidence_low_without_llm_medium_with():
    assert conf([]) == Confidence.LOW
    assert conf([], llm_used=True) == Confidence.MEDIUM


def test_corroborated_findings_raise_confidence():
    f = [raw(Category.OTP_HARVESTING), raw(Category.URGENCY_PRESSURE), raw(Category.FEAR_OR_THREAT)]
    assert conf(f) == Confidence.HIGH
    assert conf([raw(Category.URGENCY_PRESSURE, Severity.LOW, Confidence.MEDIUM, start=None)],
                text_len=40) == Confidence.LOW


# ---- evidence validation --------------------------------------------------------------------


def test_locate_quote_cases():
    text = "pay now. pay now. unique phrase here"
    assert locate_quote(text, "unique phrase", 18, 31) == (True, 18, 31)  # verified offsets
    assert locate_quote(text, "unique phrase", 0, 5) == (True, 18, 31)  # wrong offsets repaired
    assert locate_quote(text, "pay now") == (True, None, None)  # ambiguous: no marker
    assert locate_quote(text, "never said this")[0] is False
    assert locate_quote(text, "   ")[0] is False
    assert locate_quote(text, "unique phrase", 500, 600) == (True, 18, 31)  # out of bounds


def test_sanitize_model_text():
    out = sanitize_model_text("line1\n\n\tline2\x00" + "x" * 1000, 50)
    assert "\n" not in out and "\x00" not in out and len(out) <= 50


# ---- Scam DNA -------------------------------------------------------------------------------


def finding(i, cat):
    return Finding(id=f"finding_{i:03d}", category=cat, severity=Severity.HIGH,
                   confidence=Confidence.HIGH, title=f"title {cat.value}", explanation="e",
                   evidence=Evidence(quote="q", start=0, end=1, source=EvidenceSource.USER_TEXT),
                   recommended_action="a", source=EvidenceSource.RULE_ENGINE)


def test_dna_only_supported_stages_in_order_and_impact_inferred():
    stages = build_scam_dna([finding(1, Category.UNREALISTIC_REWARD),
                             finding(2, Category.URGENCY_PRESSURE),
                             finding(3, Category.UPFRONT_PAYMENT)])
    names = [s.stage for s in stages]
    assert names == [StageName.LURE, StageName.PRESSURE, StageName.REQUESTED_ACTION,
                     StageName.POTENTIAL_IMPACT]
    assert stages[-1].certainty == Certainty.INFERRED and stages[0].certainty == Certainty.SUPPORTED
    assert all(s.finding_ids or s.stage == StageName.POTENTIAL_IMPACT for s in stages)


def test_dna_never_invents_stages():
    assert build_scam_dna([]) == []
    only_pressure = build_scam_dna([finding(1, Category.URGENCY_PRESSURE)])
    assert [s.stage for s in only_pressure] == [StageName.PRESSURE]


# ---- Gemini adapter (no network) ------------------------------------------------------------


@pytest.mark.parametrize("exc,kind", [
    (TimeoutError(), "timeout"), (httpx.ReadTimeout("x"), "timeout"),
    (httpx.ConnectError("x"), "unavailable"), (ConnectionResetError(), "unavailable"),
    (RuntimeError("?"), "unavailable"),
])
def test_map_exception_basic(exc, kind):
    assert map_exception(exc).kind == kind


@pytest.mark.parametrize("code,kind", [(429, "quota"), (401, "auth"), (403, "auth"),
                                       (404, "model_not_found"), (503, "unavailable"),
                                       (504, "timeout"), (400, "malformed")])
def test_map_exception_api_codes(code, kind):
    from google.genai import errors
    assert map_exception(errors.APIError(code, {"error": {"message": "secret detail"}})).kind == kind


def test_provider_error_carries_no_provider_text():
    from google.genai import errors
    mapped = map_exception(errors.APIError(429, {"error": {"message": "key AIza-LEAK"}}))
    assert "AIza" not in str(mapped) and "AIza" not in repr(mapped.__dict__)


def fake_response(text=None, block=None, finish=None, candidates=True):
    cand = SimpleNamespace(finish_reason=SimpleNamespace(name=finish) if finish else None)
    return SimpleNamespace(
        prompt_feedback=SimpleNamespace(block_reason=block) if block else None,
        candidates=[cand] if candidates else [], text=text)


def test_parse_variants():
    from app.services.gemini_analyzer import LlmOutput
    good = json.dumps({"findings": [{"category": "urgency_pressure", "severity": "low",
                                     "confidence": "low", "quote": "q", "explanation": "e"}],
                       "scam_type": "other"})
    assert GeminiAnalyzer._parse(fake_response(good), LlmOutput).findings[0].quote == "q"
    for resp, kind in [(fake_response(block="SAFETY"), "safety_block"),
                       (fake_response(candidates=False), "empty"),
                       (fake_response(finish="SAFETY", text="{}"), "safety_block"),
                       (fake_response(text=""), "empty"),
                       (fake_response(text="not json"), "malformed"),
                       (fake_response(text='{"findings": [{"category": "made_up"}]}'), "malformed")]:
        with pytest.raises(ProviderError) as e:
            GeminiAnalyzer._parse(resp, LlmOutput)
        assert e.value.kind == kind


async def test_retry_only_transient_errors(monkeypatch):
    settings = Settings(_env_file=None, gemini_api_key="k", gemini_model="m", gemini_max_retries=2)
    analyzer = GeminiAnalyzer(settings)
    calls = {"n": 0}

    async def fake_generate(**_):
        calls["n"] += 1
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(analyzer._client.aio.models, "generate_content", fake_generate)
    monkeypatch.setattr("asyncio.sleep", lambda *_a, **_k: _noop())
    with pytest.raises(ProviderError) as e:
        await analyzer.analyze("hello there world", [])
    assert e.value.kind == "timeout" and calls["n"] == 3  # 1 + 2 retries

    from google.genai import errors
    calls["n"] = 0

    async def quota(**_):
        calls["n"] += 1
        raise errors.APIError(429, {})

    monkeypatch.setattr(analyzer._client.aio.models, "generate_content", quota)
    with pytest.raises(ProviderError):
        await analyzer.analyze("hello there world", [])
    assert calls["n"] == 1  # quota/auth are not retried


async def _noop():
    return None


# ---- threat intel (httpx mock transport) ----------------------------------------------------


def gsb(handler, **kw) -> GoogleSafeBrowsingProvider:
    settings = Settings(_env_file=None, threat_intel_provider="google_safe_browsing",
                        google_safe_browsing_api_key="K", **kw)
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return GoogleSafeBrowsingProvider(settings, client)


def full_hash_for(url: str) -> str:
    digest = hashlib.sha256(url_expressions(url)[0].encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


async def test_intel_match_and_url_never_sent():
    url = "http://evil.example.org/phish"
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, json={"fullHashes": [{
            "fullHash": full_hash_for(url),
            "fullHashDetails": [{"threatType": "SOCIAL_ENGINEERING"}]}]})

    result = await gsb(handler).check(url)
    assert result.status == IntelStatus.MATCH and result.threat_types == ["SOCIAL_ENGINEERING"]
    assert "evil.example.org" not in seen[0] and "phish" not in seen[0]  # only hash prefixes
    assert "hashPrefixes=" in seen[0]


async def test_intel_prefix_collision_without_full_match_is_no_match():
    def handler(_):
        other = base64.urlsafe_b64encode(hashlib.sha256(b"unrelated").digest()).decode()
        return httpx.Response(200, json={"fullHashes": [{"fullHash": other, "fullHashDetails": []}]})

    assert (await gsb(handler).check("http://a.example.com/")).status == IntelStatus.CHECKED_NO_MATCH


async def test_intel_no_match_empty_response():
    assert (await gsb(lambda _: httpx.Response(200, json={})).check(
        "http://a.example.com/")).status == IntelStatus.CHECKED_NO_MATCH


@pytest.mark.parametrize("response,status", [
    (httpx.Response(500), IntelStatus.UNAVAILABLE), (httpx.Response(429), IntelStatus.UNAVAILABLE),
    (httpx.Response(403), IntelStatus.ERROR), (httpx.Response(200, text="<html>"), IntelStatus.ERROR),
    (httpx.Response(200, json={"fullHashes": [{"nope": 1}]}), IntelStatus.ERROR),
])
async def test_intel_failure_modes(response, status):
    assert (await gsb(lambda _: response).check("http://a.example.com/")).status == status


async def test_intel_timeout_maps_to_timeout():
    def handler(_):
        raise httpx.ReadTimeout("slow")

    assert (await gsb(handler).check("http://a.example.com/")).status == IntelStatus.TIMEOUT


async def test_intel_cache_and_circuit_breaker():
    calls = {"n": 0}

    def ok(_):
        calls["n"] += 1
        return httpx.Response(200, json={})

    p = gsb(ok)
    await p.check("http://a.example.com/")
    await p.check("http://a.example.com/")
    assert calls["n"] == 1  # cached

    fails = {"n": 0}

    def bad(_):
        fails["n"] += 1
        return httpx.Response(500)

    q = gsb(bad)
    for i in range(6):
        await q.check(f"http://a{i}.example.com/")
    assert fails["n"] == 3  # breaker opened after 3 consecutive failures


async def test_none_provider_is_not_requested():
    assert (await NoneProvider().check("http://x.example/")).status == IntelStatus.NOT_REQUESTED
