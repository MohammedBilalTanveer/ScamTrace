"""Family Safety Relay: privacy-masked, plain-language warning text.

Mask first, then localise. `\\d` in these patterns is Unicode-aware, so Devanagari (०-९),
Kannada (೦-೯) and other Indic digits are masked exactly like ASCII digits. Masking is
best-effort: it never guarantees that all personal data has been removed.
"""

import re

from app.schemas.common import Language, TranslationStatus
from app.schemas.content import FamilySummaryRequest, FamilySummaryResponse
from app.services.localization.catalog_loader import load_catalog
from app.services.localization.language_detector import is_in_language_script
from app.services.localization.language_registry import (
    catalog_languages,
    get_language,
    rendered_language,
)

_MASKS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"https?://\S+|\bwww\.\S+", re.I), "[link removed]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[email removed]"),
    (re.compile(r"\b[\w.-]{2,}@[a-z]{2,}\b", re.I), "[UPI ID removed]"),
    (re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)"), "[number removed]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[ID removed]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[ID removed]"),
    (re.compile(r"(?<!\d)\d{9,18}(?!\d)"), "[account number removed]"),
    # Codes typed with separators ("4 8 2 9", "೪ ೮ ೨ ೯ ೧ ೩", "४-८-२-९").
    (re.compile(r"(?<!\d)\d(?:[ .-]\d){3,7}(?!\d)"), "[code removed]"),
    # Codes split into small groups ("482 913", "४८२ ९१३", "48-29-13"): 4+ digits in total.
    (re.compile(r"(?<!\d)\d{2,4}(?:[ .-]\d{2,4}){1,3}(?!\d)"), "[code removed]"),
    (re.compile(r"(?<!\d)\d{4,8}(?!\d)"), "[code removed]"),
)
SUPPORTED = tuple(catalog_languages())  # languages with an authored Relay catalog


def mask_personal_data(text: str) -> str:
    for pattern, replacement in _MASKS:
        text = pattern.sub(replacement, text)
    return text


def build_family_summary(req: FamilySummaryRequest) -> FamilySummaryResponse:
    lang = rendered_language(req.language)
    copy = load_catalog(lang.value)
    assert copy is not None
    relay = copy["relay"]
    info = get_language(req.language)
    if info.relay == "fallback":
        status = TranslationStatus.FALLBACK
        en = load_catalog("en")
        assert en is not None
        note: str | None = en["relay"]["fallback_note"]
    else:
        status = TranslationStatus(info.relay)
        note = None
    tactics = [relay["tactic"][c.value] for c in dict.fromkeys(req.findings_categories)
               if c.value in relay["tactic"]][:4]
    masked = mask_personal_data(req.summary.strip())
    if lang == Language.EN:
        body = masked  # v1 behaviour: the (English) analysis summary, masked
    elif is_in_language_script(masked, lang.value):
        body = masked  # summary already written in this language (e.g. a localised report)
    else:
        # An English summary is not machine-translated: use the fixed localised line instead.
        body = relay["generic_body"]
    parts = [relay["title"], body, *tactics, relay["never"], relay["next"]]
    return FamilySummaryResponse(
        text="\n".join(p for p in parts if p), masked=True, language=lang,
        translation_note=note, translation_status=status)
