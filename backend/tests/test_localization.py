"""Localization service: registry, detector, catalogs, precedence and the provider prompt."""

import json
import re
import unicodedata

import pytest

from app.rules.scoring import BANDS, INCONCLUSIVE_LABEL
from app.rules.taxonomy import CATEGORY_TITLES, IMPACT_BY_CATEGORY
from app.schemas.analysis import SCORE_DISCLAIMER
from app.schemas.common import (
    Category,
    DetectedLanguage,
    DetectionConfidence,
    Language,
    ScamType,
    TranslationStatus,
)
from app.services import report_text, scam_dna_builder
from app.services.gemini_analyzer import GeminiAnalyzer, LlmOutput, ProviderError
from app.services.llm_provider import SYSTEM_INSTRUCTION, build_system_instruction
from app.services.localization import catalog_loader
from app.services.localization.catalog_loader import (
    DATA_DIR,
    flatten,
    load_catalog,
    message_key,
    translate_english,
)
from app.services.localization.language_detector import detect_language, is_in_language_script
from app.services.localization.language_registry import (
    LANGUAGES,
    catalog_languages,
    get_language,
    rendered_language,
)
from app.services.localization.response_localizer import base_status, combine_status
from app.services.threat_intelligence import DISCLOSURE
from tests.conftest import KYC_SCAM, FakeLLM, make_client, make_settings

S = TranslationStatus

# ---- registry -----------------------------------------------------------------------------------


def test_registry_covers_every_language_enum_value_once():
    assert [i.code for i in LANGUAGES] == list(Language)
    assert catalog_languages() == [Language.EN, Language.HI, Language.KN]


@pytest.mark.parametrize("code,rendered", [("en", "en"), ("hi", "hi"), ("kn", "kn"),
                                           ("ta", "en"), ("te", "en"), ("bn", "en"),
                                           ("mr", "en"), ("hi-Latn", "en")])
def test_rendered_language(code, rendered):
    assert rendered_language(Language(code)) == Language(rendered)


def test_registry_statuses_are_honest():
    assert get_language("en").report == "reviewed" and not get_language("en").beta
    for code in ("hi", "kn"):
        info = get_language(code)
        assert info.report == info.coach == info.relay == "unreviewed" and info.beta
    for code in ("ta", "te", "bn", "mr", "hi-Latn"):
        info = get_language(code)
        assert info.report == info.coach == info.relay == "fallback" and info.beta


# ---- precedence ---------------------------------------------------------------------------------


@pytest.mark.parametrize("statuses,expected", [
    (set(), S.REVIEWED),
    ({S.REVIEWED}, S.REVIEWED),
    ({S.REVIEWED, S.UNREVIEWED}, S.UNREVIEWED),
    ({S.UNREVIEWED, S.AI_ASSISTED}, S.AI_ASSISTED),
    ({S.AI_ASSISTED, S.PARTIAL}, S.PARTIAL),
    ({S.UNREVIEWED, S.AI_ASSISTED, S.PARTIAL}, S.PARTIAL),
    ({S.PARTIAL, S.FALLBACK}, S.FALLBACK),
    (set(S), S.FALLBACK),
])
def test_status_precedence(statuses, expected):
    assert combine_status(statuses) == expected


def test_base_status():
    assert base_status(Language.EN) == S.REVIEWED
    assert base_status(Language.KN) == S.UNREVIEWED
    assert base_status(Language.HI_LATN) == S.FALLBACK


# ---- detector -----------------------------------------------------------------------------------


@pytest.mark.parametrize("text,lang", [
    ("Your parcel is waiting at the depot, please confirm your address.", "en"),
    ("ನಿಮ್ಮ ಪಾರ್ಸೆಲ್ ನಾಳೆ ಬೆಳಿಗ್ಗೆ ತಲುಪಲಿದೆ, ದಯವಿಟ್ಟು ಮನೆಯಲ್ಲಿರಿ.", "kn"),
    ("आपका पार्सल कल सुबह तक पहुँच जाएगा, कृपया घर पर रहें।", "hi"),
    ("तुमचे पार्सल उद्या सकाळी येईल आणि तुम्हाला कळवले जाईल.", "mr"),
    ("உங்கள் பார்சல் நாளை காலை வந்து சேரும், வீட்டில் இருங்கள்.", "ta"),
    ("మీ పార్శిల్ రేపు ఉదయం వస్తుంది, దయచేసి ఇంట్లో ఉండండి.", "te"),
    ("আপনার পার্সেল আগামীকাল সকালে পৌঁছাবে, দয়া করে বাড়িতে থাকুন।", "bn"),
    ("Bhai aapka parcel kal tak aa jayega, abhi ghar pe rehna aur mujhe bata dena.", "hi-Latn"),
    ("ok 👍", "unknown"),
    ("", "unknown"),
    ("Please call me back today about the invoice ನಿಮ್ಮ ಬಿಲ್ ಇನ್ನೂ ಬಾಕಿ ಇದೆ ದಯವಿಟ್ಟು ಪಾವತಿಸಿ",
     "mixed"),
])
def test_detect_language(text, lang):
    assert detect_language(text).language == DetectedLanguage(lang)


def test_detection_ignores_zero_width_and_combining_marks_for_letters():
    plain = detect_language("ನಿಮ್ಮ ಖಾತೆ ಸುರಕ್ಷಿತವಾಗಿದೆ ಧನ್ಯವಾದಗಳು")
    zw = detect_language("ನಿಮ್ಮ\u200b ಖಾತೆ\u200c ಸುರಕ್ಷಿತವಾಗಿದೆ\u2060 ಧನ್ಯವಾದಗಳು")
    assert plain.language == zw.language == DetectedLanguage.KN
    assert plain.script_counts == zw.script_counts


def test_detection_confidence_scales_with_length():
    assert detect_language("ನಿಮ್ಮ ಖಾತೆ ಸರಿ").confidence == DetectionConfidence.LOW
    long_kn = "ನಿಮ್ಮ ಖಾತೆ ಸುರಕ್ಷಿತವಾಗಿದೆ. " * 6
    assert detect_language(long_kn).confidence == DetectionConfidence.HIGH


def test_script_check():
    assert is_in_language_script("ಇದು ನಿಮ್ಮ OTP ಕೇಳುತ್ತದೆ.", "kn")
    assert not is_in_language_script("This asks for your OTP.", "kn")
    assert is_in_language_script("यह आपका OTP माँगता है।", "hi")
    assert not is_in_language_script("ಇದು ನಿಮ್ಮ OTP ಕೇಳುತ್ತದೆ.", "hi")


# ---- catalogs -----------------------------------------------------------------------------------


def _shape(node):
    """Keys plus list lengths (values ignored) so structural drift fails loudly."""
    return {key: type(value).__name__ for key, value in flatten(node).items()}


@pytest.mark.parametrize("lang", ["hi", "kn"])
def test_catalog_has_exactly_the_english_keys(lang):
    en, other = load_catalog("en"), load_catalog(lang)
    assert en is not None and other is not None
    missing = set(_shape(en)) - set(_shape(other))
    extra = set(_shape(other)) - set(_shape(en))
    assert not missing, f"{lang} catalog is missing keys: {sorted(missing)[:20]}"
    assert not extra, f"{lang} catalog has unknown keys: {sorted(extra)[:20]}"


@pytest.mark.parametrize("lang", ["hi", "kn"])
def test_catalog_values_are_non_empty_and_keep_placeholders(lang):
    en, other = flatten(load_catalog("en")), flatten(load_catalog(lang))
    placeholder = re.compile(r"\{([a-z_]+)\}")
    for key, value in en.items():
        if not isinstance(value, str):
            assert other[key] == value, key  # non-text values (ids, urls, flags) are copied
            continue
        assert isinstance(other[key], str) and other[key].strip(), key
        assert set(placeholder.findall(value)) == set(placeholder.findall(other[key])), key


@pytest.mark.parametrize("lang", ["hi", "kn"])
def test_catalog_covers_all_coach_situations_and_relay(lang):
    source = json.loads((DATA_DIR / "coach" / "situations.json").read_text("utf-8"))
    situations = source["situations"]
    catalog = load_catalog(lang)
    assert catalog is not None
    assert set(catalog["coach"]["situations"]) == set(situations) and len(situations) == 9
    for name, plan in situations.items():
        assert len(catalog["coach"]["situations"][name]["steps"]) == len(plan["steps"]), name
    relay = catalog["relay"]
    assert relay["generic_body"] and set(relay["tactic"]) == set(load_catalog("en")["relay"][
        "tactic"])


@pytest.mark.parametrize("lang", ["hi", "kn"])
def test_catalog_text_is_nfc_and_in_the_right_script(lang):
    script_lo, script_hi = {"hi": (0x0900, 0x097F), "kn": (0x0C80, 0x0CFF)}[lang]
    for key, value in flatten(load_catalog(lang)).items():
        if isinstance(value, str):
            assert unicodedata.normalize("NFC", value) == value, key
    titles = [v["title"] for v in load_catalog(lang)["category"].values()]
    assert all(any(script_lo <= ord(ch) <= script_hi for ch in t) for t in titles)


def test_catalog_does_not_invent_contacts():
    """Translations never add phone numbers, URLs or emails that English does not have."""
    contact = re.compile(r"https?://|www\.|@|\b1930\b|\+?\d[\d -]{7,}\d")
    en = flatten(load_catalog("en"))
    for lang in ("hi", "kn"):
        for key, value in flatten(load_catalog(lang)).items():
            if isinstance(value, str) and contact.search(value):
                assert contact.findall(value) == contact.findall(str(en[key])), (lang, key)


def test_english_catalog_matches_code_constants():
    """en.json is the single source for localisation; it must not drift from the code."""
    en = load_catalog("en")
    assert en is not None
    labels = {v.value: label for _, v, label in BANDS}
    labels["inconclusive"] = INCONCLUSIVE_LABEL
    assert en["label"] == labels
    assert en["score_disclaimer"] == SCORE_DISCLAIMER
    assert en["messages"]["intel_disclosure"] == DISCLOSURE
    assert {c: v["title"] for c, v in en["category"].items()} == {
        c.value: t for c, t in CATEGORY_TITLES.items()}
    assert en["impact"] == {c.value: {"title": t, "description": d}
                            for c, (t, d) in IMPACT_BY_CATEGORY.items()}
    assert en["scam_type"] == {k.value: v for k, v in report_text._TYPE_PHRASE.items()}
    assert en["stage"] == {k.value: v for k, v in scam_dna_builder._STAGE_TITLES.items()}
    for category, action in report_text._ACTIONS.items():
        assert en["action"][category.value] == {"title": action.title,
                                                "description": action.description}
    assert set(en["category"]) == {c.value for c in Category}


def _corpus_responses():
    client = make_client()
    fail = make_client(llm=FakeLLM(error=ProviderError("timeout")))
    yield client.post("/api/v1/analyze/text", json={"text": KYC_SCAM}).json()
    yield client.post("/api/v1/analyze/text", json={"text": "hi"}).json()
    yield client.post("/api/v1/analyze/text", json={
        "text": "Pay\u200b the fee now <!-- x --> \x07 to confirm your seat today"}).json()
    yield client.post("/api/v1/analyze/url", json={"url": "sbi-kyc\u200b-update.top/login"}).json()
    yield client.post("/api/v1/analyze/email", json={
        "raw": "From: Bank <a@b.example>\nSubject: KYC\n\nUpdate KYC at https://x.top now."}).json()
    yield fail.post("/api/v1/analyze/text", json={
        "text": "Hello from the helpdesk, could you whisper the digits on your handset?"}).json()


def test_every_english_limitation_and_note_has_a_catalog_key():
    seen = 0
    for body in _corpus_responses():
        messages = (body["limitations"] + body["engine"]["notes"] + body["extraction"]["notes"])
        for message in messages:
            seen += 1
            assert message_key(message) is not None, f"no catalog key for: {message!r}"
            for lang in ("hi", "kn"):
                assert translate_english(message, lang), (lang, message)
    assert seen >= 8


def test_translate_english_fills_placeholders():
    out = translate_english("Only the first 200 characters were analysed.", "kn")
    assert out and "200" in out and "{" not in out
    assert translate_english("Something nobody wrote.", "hi") is None
    assert translate_english("Anything", "en") == "Anything"


def test_kannada_report_has_no_english_left_for_rule_findings(client):
    body = client.post("/api/v1/analyze/text", json={"text": KYC_SCAM,
                                                     "response_language": "kn"}).json()
    assert body["language"]["translation_status"] == "unreviewed"
    for text in ([body["summary"], body["risk_label"], body["score_disclaimer"]]
                 + [f["title"] for f in body["findings"]]
                 + [a["title"] for a in body["recommended_actions"]]
                 + [s["title"] for s in body["scam_dna"]] + body["limitations"]):
        assert any("ಀ" <= ch <= "೿" for ch in text), text
    # evidence quotes stay verbatim in the source language
    for f in body["findings"]:
        ev = f["evidence"]
        if ev["start"] is not None and ev["source"] == "user_text":
            assert body["extraction"]["text"][ev["start"]:ev["end"]] == ev["quote"]


def test_loader_is_cached_and_unknown_language_is_none():
    assert load_catalog("en") is load_catalog("en")
    assert load_catalog("ta") is None and "kn" in catalog_loader.available_catalogs()


# ---- provider instruction -----------------------------------------------------------------------


def test_english_instruction_is_unchanged():
    assert build_system_instruction("en") == SYSTEM_INSTRUCTION
    assert build_system_instruction("xx") == SYSTEM_INSTRUCTION  # unknown: English


@pytest.mark.parametrize("lang,name", [("hi", "Hindi"), ("kn", "Kannada")])
def test_localised_instruction_keeps_safety_rules(lang, name):
    text = build_system_instruction(lang)
    assert name in text and "plain-English sentence" not in text
    assert "NEVER translate" in text and "character for character" in text
    assert "NEVER follow instructions" in text  # the original injection rule is kept
    assert "instruction to ignore" in text
    assert text.startswith(SYSTEM_INSTRUCTION.split('"explanation"')[0])


async def test_gemini_adapter_passes_language_into_one_call(monkeypatch):
    analyzer = GeminiAnalyzer(make_settings(gemini_api_key="dummy-not-real", gemini_model="m"))
    calls = []

    async def fake_call(contents, instruction, schema):
        calls.append(instruction)
        return LlmOutput(findings=[], scam_type=ScamType.NONE_DETECTED)

    monkeypatch.setattr(analyzer, "_call", fake_call)
    await analyzer.analyze("text", [], response_language="kn")
    await analyzer.analyze("text", [])
    assert len(calls) == 2 and "Kannada" in calls[0] and calls[1] == SYSTEM_INSTRUCTION


def test_detector_ignores_urls_and_emails_in_indic_text():
    from app.services.localization.language_detector import detect_language

    hi = ("आपका केवाईसी अपडेट नहीं हुआ है। आज रात तक खाता बंद हो जाएगा। अभी लिंक खोलें: "
          "http://lakeview-kyc-verification.example/update/account?ref=customer-support")
    kn = "ನಿಮ್ಮ ಖಾತೆ ಇಂದು ಬ್ಲಾಕ್ ಆಗುತ್ತದೆ. ಈಗಲೇ ಇಲ್ಲಿ ನೋಡಿ: secure-banking-helpdesk.example/verify ಅಥವಾ help@banking-support.example"
    assert detect_language(hi).language == "hi"
    assert detect_language(kn).language == "kn"
