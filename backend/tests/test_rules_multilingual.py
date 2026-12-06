"""Kannada and Hindi/Hinglish deterministic rules: hits, negation guards, legitimate messages,
code-point exact offsets and pattern hygiene. All sentences are written fresh for these tests."""

import time
import unicodedata

import pytest

from app.rules.signals import SIGNALS
from app.rules.signals_intent import INTENT_SIGNALS
from app.rules.signals_kn import KN_SIGNALS
from app.rules.taxonomy import RULES_VERSION
from app.services.rule_engine import run_rules
from app.services.text_normalizer import INVISIBLE, normalize_text

TEXT = "/api/v1/analyze/text"


def categories(text: str) -> set[str]:
    clean = normalize_text(text, 20000).text
    return {f.category.value for f in run_rules(clean).findings}


def analyze(client, text: str) -> dict:
    return client.post(TEXT, json={"text": text}).json()


def test_rules_version_bumped():
    assert RULES_VERSION == "rules-2026.12.2"


# ---- Kannada hits -------------------------------------------------------------------------------


@pytest.mark.parametrize("text,category", [
    ("ದಯವಿಟ್ಟು ನಿಮ್ಮ ಮೊಬೈಲ್‌ಗೆ ಬಂದ ಒಟಿಪಿ ತಿಳಿಸಿ.", "otp_harvesting"),
    ("ಸರ್, OTP ಹೇಳಿ, ಪರಿಶೀಲನೆ ಮುಗಿಸುತ್ತೇವೆ.", "otp_harvesting"),
    ("ಈಗ ಬಂದ ಓಟಿಪಿ ಕಳುಹಿಸಿ ಇಲ್ಲದಿದ್ದರೆ ವಹಿವಾಟು ರದ್ದಾಗುತ್ತದೆ.", "otp_harvesting"),
    ("ನಿಮ್ಮ ಯುಪಿಐ ಪಿನ್ ಹಂಚಿಕೊಳ್ಳಿ, ಹಣ ಹಿಂತಿರುಗಿಸುತ್ತೇವೆ.", "otp_harvesting"),
    ("otp heli sir, verification aagbeku", "otp_harvesting"),
    ("ನಿಮ್ಮ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ ಸಂಖ್ಯೆ ತಿಳಿಸಿ.", "credential_harvesting"),
    ("ನಿಮ್ಮ ಆಧಾರ್ ಸಂಖ್ಯೆ ಮತ್ತು ನೆಟ್ ಬ್ಯಾಂಕಿಂಗ್ ವಿವರ ಕಳುಹಿಸಿ.", "credential_harvesting"),
    ("ನಿಮ್ಮ ಕೆವೈಸಿ ಬಾಕಿ ಇದೆ, ಲಿಂಕ್ ತೆರೆಯಿರಿ https://kyc-verify-help.top", "credential_harvesting"),
    ("ಉದ್ಯೋಗಕ್ಕಾಗಿ ನೋಂದಣಿ ಶುಲ್ಕ ₹999 ಪಾವತಿಸಿ.", "upfront_payment"),
    ("ಬಹುಮಾನ ಪಡೆಯಲು ಕಸ್ಟಮ್ಸ್ ಶುಲ್ಕ ರೂ ೪೫೦೦ ಕಟ್ಟಿ.", "upfront_payment"),
    ("ನಿಮ್ಮ ಸಿಮ್ ಇಂದು ರಾತ್ರಿ ಸ್ಥಗಿತಗೊಳ್ಳಲಿದೆ.", "fear_or_threat"),
    ("ಖಾತೆ ಬ್ಲಾಕ್ ಆಗಿದೆ, ಕೂಡಲೇ ಸಂಪರ್ಕಿಸಿ.", "fear_or_threat"),
    ("ನಿಮ್ಮ ವಿರುದ್ಧ ಪ್ರಕರಣ ದಾಖಲಾಗಿದೆ.", "fear_or_threat"),
    ("ತಕ್ಷಣ ಪಾವತಿ ಮಾಡಿ, ಇಲ್ಲದಿದ್ದರೆ ಸಂಪರ್ಕ ಕಡಿತಗೊಳಿಸಲಾಗುವುದು.", "urgency_pressure"),
    ("ನಾನು ಪೊಲೀಸ್ ಅಧಿಕಾರಿ, ನಿಮ್ಮ ಪಾರ್ಸೆಲ್‌ನಲ್ಲಿ ಡ್ರಗ್ಸ್ ಸಿಕ್ಕಿದೆ.", "authority_impersonation"),
    ("ನೀವು ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್‌ನಲ್ಲಿದ್ದೀರಿ.", "authority_impersonation"),
    ("ಸಿಬಿಐ ಇಂದ ಕರೆ ಮಾಡುತ್ತಿದ್ದೇವೆ.", "authority_impersonation"),
    ("ಅಭಿನಂದನೆಗಳು, ನೀವು ಲಾಟರಿ ಗೆದ್ದಿದ್ದೀರಿ!", "unrealistic_reward"),
    ("ಪ್ರತಿದಿನ 5% ಲಾಭ, ಯಾವುದೇ ಅಪಾಯವಿಲ್ಲ.", "unrealistic_reward"),
    ("ಸಮಸ್ಯೆ ಸರಿಪಡಿಸಲು AnyDesk ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿ.", "remote_access_request"),
    ("ಈ ಲಿಂಕ್‌ನಿಂದ ಆ್ಯಪ್ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ.", "unexpected_attachment_or_download"),
    ("ಈ ವಿಷಯ ಮನೆಯವರಿಗೆ ಹೇಳಬೇಡಿ.", "secrecy_or_isolation"),
    ("ಕರೆ ಕಟ್ ಮಾಡಬೇಡಿ, ಇಲ್ಲೇ ಇರಿ.", "secrecy_or_isolation"),
])
def test_kannada_scam_patterns(text, category):
    assert category in categories(text)


def test_kannada_scam_scores_like_english_equivalent(client):
    kn = analyze(client, "ನಿಮ್ಮ ಖಾತೆ ಇಂದು ಬ್ಲಾಕ್ ಆಗುತ್ತದೆ. ತಕ್ಷಣ ನಿಮ್ಮ ಫೋನ್‌ಗೆ ಬಂದ OTP ಹೇಳಿ.")
    assert kn["verdict"] in {"suspicious", "high_risk"}
    assert {f["category"] for f in kn["findings"]} >= {"otp_harvesting", "fear_or_threat"}


# ---- Kannada warnings and negation --------------------------------------------------------------


@pytest.mark.parametrize("text", [
    "OTP ಯಾರಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
    "ನಿಮ್ಮ ಒಟಿಪಿ ಯಾರಿಗೂ ಹೇಳಬೇಡಿ.",
    "ಬ್ಯಾಂಕ್ ಎಂದಿಗೂ ನಿಮ್ಮ ಪಿನ್ ಅಥವಾ ಒಟಿಪಿ ಕೇಳುವುದಿಲ್ಲ.",
    "ಯಾರಾದರೂ OTP ಕೇಳಿದರೆ ಕೊಡಬೇಡಿ, ಅದು ವಂಚನೆ.",
    "ನಿಮ್ಮ ಪಾಸ್‌ವರ್ಡ್ ಯಾರಿಗೂ ತಿಳಿಸಬಾರದು.",
    "ಎಚ್ಚರಿಕೆ: ಕರೆ ಮಾಡಿದವರಿಗೆ ಸಿವಿವಿ ತಿಳಿಸಬೇಡಿ.",
    "ಅಪರಿಚಿತರು ಹೇಳಿದರೂ AnyDesk ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಡಿ.",
    "ನಿಮ್ಮ ಒಟಿಪಿಯನ್ನು ಯಾರಿಗೂ ಹೇಳಬೇಡಿ ಮತ್ತು ಗೌಪ್ಯವಾಗಿ ಇಡಿ.",
])
def test_kannada_warnings_do_not_trigger(text):
    found = categories(text)
    assert not found & {"otp_harvesting", "credential_harvesting", "remote_access_request",
                        "secrecy_or_isolation"}, found


def test_kannada_past_tense_is_not_a_request():
    assert "otp_harvesting" not in categories("ಅವರು OTP ಹೇಳಿದರು ಎಂದು ಅಮ್ಮ ಹೇಳಿದರು.")


def test_kannada_secrecy_before_a_request_does_not_hide_it():
    found = categories("ಯಾರಿಗೂ ಹೇಳಬೇಡಿ, ಈಗಲೇ OTP ಕಳುಹಿಸಿ.")
    assert {"otp_harvesting", "secrecy_or_isolation"} <= found


# ---- legitimate Kannada -------------------------------------------------------------------------


@pytest.mark.parametrize("text", [
    "ನಿಮ್ಮ ಖಾತೆಗೆ ₹5,000 ಜಮಾ ಆಗಿದೆ. ಉಳಿತಾಯ ಖಾತೆ ಬಾಕಿ ₹12,430.",
    "ನಿಮ್ಮ ಸಂಬಳ ₹32,000 ಖಾತೆಗೆ ಜಮಾ ಮಾಡಲಾಗಿದೆ.",
    "ಲಾಗಿನ್ ಮಾಡಲು ಆ್ಯಪ್‌ನಲ್ಲಿ OTP ನಮೂದಿಸಿ. ಈ OTP ಅನ್ನು ಯಾರೊಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
    "ನಿಮ್ಮ ಪಾರ್ಸೆಲ್ ಇಂದು ಸಂಜೆ ತಲುಪಲಿದೆ. ಟ್ರ್ಯಾಕಿಂಗ್ ಸಂಖ್ಯೆ 48291.",
    "ಡೆಲಿವರಿಗಾಗಿ ನಿಮ್ಮ ವಿಳಾಸದ ಪಿನ್ ಕೋಡ್ ತಿಳಿಸಿ.",
    "ನಾಳೆ ಬೆಳಿಗ್ಗೆ 10 ಗಂಟೆಗೆ ಸಂದರ್ಶನ ಇದೆ, ನಿಮ್ಮ ರೆಸ್ಯೂಮ್ ತನ್ನಿ.",
    "ಆಯ್ಕೆಯಾದ ಅಭ್ಯರ್ಥಿಗಳಿಗೆ ಯಾವುದೇ ಶುಲ್ಕವಿಲ್ಲ. ಆಫರ್ ಲೆಟರ್ ಇಮೇಲ್ ಮೂಲಕ ಬರುತ್ತದೆ.",
    "ಕಳೆದುಹೋದ ಕಾರ್ಡ್ ಬ್ಲಾಕ್ ಮಾಡಲು ಬ್ಯಾಂಕ್ ಆ್ಯಪ್ ಬಳಸಿ.",
    "ನಿಮ್ಮ ವಿದ್ಯುತ್ ಬಿಲ್ ₹840 ಬಾಕಿ ಇದೆ, ಕೊನೆಯ ದಿನಾಂಕ 15.",
    "ಅಪ್ಪ, ನಾನು ಮನೆಗೆ ತಲುಪಿದೆ. ಊಟ ಆಯ್ತಾ?",
])
def test_legitimate_kannada_not_flagged(client, text):
    assert analyze(client, text)["verdict"] in {"no_strong_indicators", "inconclusive"}


# ---- Hindi / Hinglish ---------------------------------------------------------------------------


@pytest.mark.parametrize("text", [
    "सर, अपना OTP बताइए ताकि रिफंड प्रोसेस हो सके।",
    "Sir apna OTP abhi bhejo warna account band ho jayega",
    "किसी को मत बताना, अभी OTP भेजो।",
])
def test_hindi_otp_requests_hit(text):
    assert "otp_harvesting" in categories(text)


def test_hindi_fee_demand_still_hits_but_completed_credit_does_not():
    assert "upfront_payment" in categories("नौकरी पक्की करने के लिए ₹500 जमा करें।")
    assert "upfront_payment" not in categories("आपके खाते में ₹500 जमा हो गए हैं।")


@pytest.mark.parametrize("text", [
    "OTP किसी को न बताएं।",
    "कभी भी अपना OTP शेयर मत करें।",
    "सावधान: बैंक कभी OTP नहीं माँगता।",
    "Apna PIN kisi ko na bataye.",
    "OTP kisi ko mat batana, bank kabhi nahi maangta.",
    "अपना पासवर्ड किसी के साथ साझा न करें।",
])
def test_hindi_warnings_do_not_trigger(text):
    found = categories(text)
    assert not found & {"otp_harvesting", "credential_harvesting", "secrecy_or_isolation"}, found


@pytest.mark.parametrize("text", [
    "आपके खाते में ₹5,000 जमा किए गए हैं। उपलब्ध शेष ₹18,200।",
    "आपका पार्सल आज शाम तक पहुँच जाएगा। ट्रैकिंग नंबर 55120।",
    "कल सुबह 10 बजे इंटरव्यू है, अपना रिज्यूमे लेकर आएँ।",
    "Bhai kal milte hain, mummy ne khana banaya hai.",
])
def test_legitimate_hindi_not_flagged(client, text):
    assert analyze(client, text)["verdict"] in {"no_strong_indicators", "inconclusive"}


# ---- offsets ------------------------------------------------------------------------------------


@pytest.mark.parametrize("text", [
    "ನಿಮ್ಮ​ ಖಾತೆ ಇಂದು ಬ್ಲಾಕ್ ಆಗುತ್ತದೆ. ತಕ್ಷಣ OTP‍ ಹೇಳಿ.",
    "﻿सर, अपना OTP⁠ बताइए ताकि रिफंड हो सके। Share the OTP now.",
    "ಕನ್ನಡ ಕಿ ಕೀ ಕು ಕೂ. ದಯವಿಟ್ಟು ಒಟಿಪಿ ತಿಳಿಸಿ. Your account will be blocked today.",
    "éé ☎️ 👨‍👩‍👧 ಪ್ರತಿದಿನ 5% ಲಾಭ. Pay a registration fee of ₹499 now.",
])
def test_offsets_are_code_point_exact(client, text):
    body = analyze(client, text)
    shown = body["extraction"]["text"]
    assert not INVISIBLE.search(shown)
    assert body["findings"]
    for f in body["findings"]:
        ev = f["evidence"]
        if ev["start"] is None:
            continue
        assert shown[ev["start"]:ev["end"]] == ev["quote"], f["category"]
        assert 0 <= ev["start"] < ev["end"] <= len(shown)


def test_rule_engine_offsets_on_combining_marks():
    text = unicodedata.normalize("NFC", "ಕೃಪೆ ಮಾಡಿ ನಿಮ್ಮ ಒಟಿಪಿ ತಿಳಿಸಿ")
    for f in run_rules(text).findings:
        assert text[f.start:f.end] == f.quote


def test_decomposed_input_is_normalised_before_matching():
    decomposed = unicodedata.normalize("NFD", "ದಯವಿಟ್ಟು ಒಟಿಪಿ ಹೇಳಿ, ಖಾತೆ ಬ್ಲಾಕ್ ಆಗುತ್ತದೆ")
    assert "otp_harvesting" in categories(decomposed)


# ---- pattern hygiene ----------------------------------------------------------------------------


def test_patterns_are_nfc_and_free_of_invisible_characters():
    for signal in (*SIGNALS, *INTENT_SIGNALS, *KN_SIGNALS):
        for pattern in signal.patterns:
            src = pattern.pattern
            assert unicodedata.normalize("NFC", src) == src, signal.id
            assert not INVISIBLE.search(src), signal.id


def test_kannada_signal_ids_unique_and_prefixed():
    ids = [s.id for s in KN_SIGNALS]
    assert len(ids) == len(set(ids)) and all(i.startswith("kn_") for i in ids)
    assert not set(ids) & {s.id for s in (*SIGNALS, *INTENT_SIGNALS)}


@pytest.mark.parametrize("unit", ["ಒಟಿಪಿ ", "ಖಾತೆ ", "ಶುಲ್ಕ ₹1 ", "ತಕ್ಷಣ ", "OTP किसी ", "a" * 7 + " "])
def test_patterns_stay_fast_on_adversarial_input(unit):
    text = (unit * (19000 // len(unit)))[:19000]
    start = time.perf_counter()
    run_rules(text)
    assert time.perf_counter() - start < 2.0


def test_kn_code_described_without_otp_word(client):
    text = "ಬ್ಯಾಂಕ್ ಸಹಾಯವಾಣಿ: ನಿಮ್ಮ ಫೋನ್‌ಗೆ ಈಗ ಬಂದ ಕೋಡ್ ಅನ್ನು ನಮಗೆ ಹೇಳಿ, ಖಾತೆ ಪರಿಶೀಲನೆ ಬಾಕಿ ಇದೆ."
    body = client.post("/api/v1/analyze/text", json={"text": text}).json()
    assert "otp_harvesting" in {f["category"] for f in body["findings"]}
    warn = "ನಿಮ್ಮ ಫೋನ್‌ಗೆ ಬಂದ ಕೋಡ್ ಅನ್ನು ಯಾರಿಗೂ ಹೇಳಬೇಡಿ. ಬ್ಯಾಂಕ್ ಎಂದಿಗೂ ಕೇಳುವುದಿಲ್ಲ."
    body = client.post("/api/v1/analyze/text", json={"text": warn}).json()
    assert "otp_harvesting" not in {f["category"] for f in body["findings"]}
