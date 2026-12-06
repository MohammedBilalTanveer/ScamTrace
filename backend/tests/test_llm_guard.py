"""LLM false-positive guard and backend-computed confidence (Gemini is always mocked here)."""

from app.schemas.common import Category, Confidence, EvidenceSource, IntelStatus, ScamType, Severity
from app.services.gemini_analyzer import LlmOutput
from app.services.risk_engine import compute_confidence, compute_risk
from app.services.rule_engine import RawFinding
from tests.conftest import FakeLLM, llm_finding, make_client

BANDS_OK_FOR_LEGIT = ("no_strong_indicators", "some_concerns")


def analyze(client, text):
    response = client.post("/api/v1/analyze/text", json={"text": text})
    assert response.status_code == 200
    return response.json()


def _raw(category, severity=Severity.HIGH, source=EvidenceSource.RULE_ENGINE, corroborated=True):
    return RawFinding(category, severity, Confidence.HIGH, "t", "e", "a", source, quote="q",
                      start=0, end=1, corroborated=corroborated)


# ---- confidence cap -------------------------------------------------------------------------


def test_llm_only_high_confidence_on_short_message_is_capped():
    text = "Your profile could use a little refresh, have a look soon dear"
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.SOCIAL_ENGINEERING, "have a look soon", Severity.HIGH,
        Confidence.HIGH)], scam_type=ScamType.PHISHING_CREDENTIALS))
    data = analyze(make_client(llm=llm), text)
    assert data["confidence"] in ("low", "medium")
    assert data["verdict"] in BANDS_OK_FOR_LEGIT


def test_model_reported_confidence_never_raises_overall_confidence():
    findings = [_raw(Category.OTP_HARVESTING, source=EvidenceSource.LLM_CONTEXTUAL),
                _raw(Category.URGENCY_PRESSURE, source=EvidenceSource.LLM_CONTEXTUAL),
                _raw(Category.FEAR_OR_THREAT, source=EvidenceSource.LLM_CONTEXTUAL)]
    assert compute_confidence(
        findings=findings, text_len=300, extraction_complete=True, llm_used=True, llm_agreed=True,
        intel_status=IntelStatus.NOT_REQUESTED) != Confidence.HIGH


def test_degraded_llm_call_caps_confidence_at_medium():
    findings = [_raw(Category.OTP_HARVESTING), _raw(Category.URGENCY_PRESSURE),
                _raw(Category.FEAR_OR_THREAT)]
    kwargs = {"findings": findings, "text_len": 300, "extraction_complete": True, "llm_used": False,
              "llm_agreed": False, "intel_status": IntelStatus.NOT_REQUESTED}
    assert compute_confidence(**kwargs) == Confidence.HIGH
    assert compute_confidence(**kwargs, llm_attempted=True) == Confidence.MEDIUM


def test_short_single_line_without_link_is_not_high_confidence():
    findings = [_raw(Category.OTP_HARVESTING), _raw(Category.URGENCY_PRESSURE),
                _raw(Category.FEAR_OR_THREAT)]
    text = "Send your OTP now or your account will be blocked today for sure."
    assert compute_confidence(
        findings=findings, text_len=len(text), extraction_complete=True, llm_used=False,
        llm_agreed=False, intel_status=IntelStatus.NOT_REQUESTED, text=text) != Confidence.HIGH


def test_rule_backed_complete_input_can_still_reach_high_confidence():
    findings = [_raw(Category.OTP_HARVESTING), _raw(Category.URGENCY_PRESSURE),
                _raw(Category.FEAR_OR_THREAT)]
    text = ("Dear customer,\nYour account will be blocked today unless you act. Please share the "
            "OTP you receive with our agent immediately so that we can restore access to it.")
    assert compute_confidence(
        findings=findings, text_len=len(text), extraction_complete=True, llm_used=True,
        llm_agreed=True, intel_status=IntelStatus.NOT_REQUESTED, text=text) == Confidence.HIGH


# ---- LLM-only false-positive guard ----------------------------------------------------------


def test_llm_only_moderate_findings_on_legit_style_message_stay_in_some_concerns():
    text = ("Hello Anita, your order from the bookstore has shipped and should arrive on Friday. "
            "The courier will call before delivery. Thank you for shopping with us this week.")
    llm = FakeLLM(LlmOutput(findings=[
        llm_finding(Category.FEAR_OR_THREAT, "will call before delivery", Severity.HIGH),
        llm_finding(Category.UNREALISTIC_REWARD, "Thank you for shopping with us", Severity.HIGH),
        llm_finding(Category.SOCIAL_ENGINEERING, "Hello Anita", Severity.HIGH),
        llm_finding(Category.URGENCY_PRESSURE, "arrive on Friday", Severity.HIGH),
    ], scam_type=ScamType.FAKE_DELIVERY))
    data = analyze(make_client(llm=llm), text)
    assert data["verdict"] in BANDS_OK_FOR_LEGIT
    assert data["risk_score"] <= 35
    assert data["findings"]  # still shown to the reader, just not allowed to dominate


def test_negated_critical_ask_from_llm_is_not_promoted():
    text = "Reminder from your bank: never whisper the secret digits displayed on your handset to anyone."
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.OTP_HARVESTING, "whisper the secret digits displayed on your handset",
        Severity.CRITICAL)], scam_type=ScamType.PHISHING_CREDENTIALS))
    data = analyze(make_client(llm=llm), text)
    assert data["verdict"] in BANDS_OK_FOR_LEGIT


def test_grounded_critical_ask_from_llm_still_reaches_suspicious():
    text = ("Hello from the helpdesk. Could you whisper the secret digits displayed on your handset "
            "to me so that I can finish the checks on your profile?")
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.OTP_HARVESTING, "whisper the secret digits displayed on your handset",
        Severity.CRITICAL)], scam_type=ScamType.PHISHING_CREDENTIALS))
    data = analyze(make_client(llm=llm), text)
    assert data["verdict"] in ("suspicious", "high_risk")


def test_llm_finding_backed_by_related_rule_category_counts_fully():
    rule_only = compute_risk([_raw(Category.URGENCY_PRESSURE, Severity.HIGH)]).score
    backed = compute_risk([
        _raw(Category.URGENCY_PRESSURE, Severity.HIGH),
        _raw(Category.FEAR_OR_THREAT, Severity.HIGH, EvidenceSource.LLM_CONTEXTUAL, True),
    ]).score
    dampened = compute_risk([
        _raw(Category.URGENCY_PRESSURE, Severity.HIGH),
        _raw(Category.FEAR_OR_THREAT, Severity.HIGH, EvidenceSource.LLM_CONTEXTUAL, False),
    ]).score
    assert backed > dampened >= rule_only


def test_rule_backed_scam_with_unhelpful_llm_still_high_risk():
    llm = FakeLLM(LlmOutput(findings=[], scam_type=ScamType.NONE_DETECTED))
    text = ("Dear customer, your SBI account will be blocked today. Update KYC at "
            "https://sbi-kyc-update.xyz/login and share the OTP you receive.")
    data = analyze(make_client(llm=llm), text)
    assert data["verdict"] in ("suspicious", "high_risk")


def test_llm_only_total_never_exceeds_cap_but_scores_never_negative():
    findings = [_raw(c, Severity.CRITICAL, EvidenceSource.LLM_CONTEXTUAL, False) for c in Category
                if c != Category.MALICIOUS_REPUTATION_MATCH]
    result = compute_risk(findings)
    assert 0 <= result.score <= 35 and result.verdict.value == "some_concerns"


# ---- critical-ask floor (LLM-only) ----------------------------------------------------------


def test_grounded_llm_only_otp_ask_reaches_suspicious_with_capped_confidence():
    text = "Hello from the helpdesk. Could you whisper the secret digits displayed on your handset to me?"
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.OTP_HARVESTING, "whisper the secret digits displayed on your handset",
        Severity.MEDIUM)], scam_type=ScamType.PHISHING_CREDENTIALS))
    data = analyze(make_client(llm=llm), text)
    assert data["verdict"] in ("suspicious", "high_risk")
    assert data["confidence"] in ("low", "medium")


def test_grounded_llm_only_payment_method_and_install_asks_reach_suspicious():
    pay = ("Dear friend, kindly settle the pending balance by sending vouchers of a popular store "
           "and photographing the codes for me.")
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.SUSPICIOUS_PAYMENT_METHOD, "sending vouchers of a popular store",
        Severity.MEDIUM)], scam_type=ScamType.OTHER))
    assert analyze(make_client(llm=llm), pay)["verdict"] in ("suspicious", "high_risk")
    install = ("Hello, to see the error we kindly ask you to put the little helper program from our "
               "chat onto your phone and open it for us.")
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD, "open it for us", Severity.MEDIUM)],
        scam_type=ScamType.TECH_SUPPORT_REMOTE_ACCESS))
    assert analyze(make_client(llm=llm), install)["verdict"] in ("suspicious", "high_risk")


def test_llm_only_non_critical_categories_stay_at_most_some_concerns():
    text = ("Hello there, this is a quick note about the plan for the upcoming week and a few "
            "things that people should do soon, thanks a lot for the help.")
    llm = FakeLLM(LlmOutput(findings=[
        llm_finding(Category.URGENCY_PRESSURE, "should do soon", Severity.CRITICAL),
        llm_finding(Category.AUTHORITY_IMPERSONATION, "a quick note", Severity.CRITICAL),
        llm_finding(Category.FEAR_OR_THREAT, "upcoming week", Severity.CRITICAL),
    ], scam_type=ScamType.OTHER))
    data = analyze(make_client(llm=llm), text)
    assert data["verdict"] in BANDS_OK_FOR_LEGIT and data["risk_score"] <= 35


def test_llm_critical_ask_inside_warning_sentence_is_dropped():
    text = ("Notice: we will never ask you to whisper the secret digits displayed on your handset "
            "to anyone, including our staff.")
    llm = FakeLLM(LlmOutput(findings=[llm_finding(
        Category.OTP_HARVESTING, "whisper the secret digits displayed on your handset",
        Severity.CRITICAL)], scam_type=ScamType.PHISHING_CREDENTIALS))
    data = analyze(make_client(llm=llm), text)
    assert not any(f["source"] == "llm_contextual" for f in data["findings"])
    assert data["verdict"] in BANDS_OK_FOR_LEGIT
