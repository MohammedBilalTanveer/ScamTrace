"""The supported languages and what is honestly available for each of them.

`report`, `coach` and `relay` describe the static catalog for that product area:

* ``reviewed``   - source text (English) or a catalog checked by a native speaker;
* ``unreviewed`` - a catalog exists but was drafted without native-speaker review;
* ``fallback``   - no catalog: English is shown with an explicit notice.

`detection` describes deterministic rule coverage for content written in that language
(``strong`` | ``basic`` | ``none``). It never claims more than the rules in `app/rules/` cover.
"""

from dataclasses import dataclass
from typing import Literal

from app.schemas.common import Language

CatalogStatus = Literal["reviewed", "unreviewed", "fallback"]
DetectionCoverage = Literal["strong", "basic", "none"]


@dataclass(frozen=True)
class LanguageInfo:
    code: Language
    native_label: str
    english_label: str
    script: str
    report: CatalogStatus
    coach: CatalogStatus
    relay: CatalogStatus
    detection: DetectionCoverage
    beta: bool

    @property
    def has_catalog(self) -> bool:
        return self.report != "fallback"


# Hindi and Kannada catalogs were drafted by AI agents and have NOT been reviewed by a native
# speaker: they must stay "unreviewed" until a fluent reviewer signs them off.
LANGUAGES: tuple[LanguageInfo, ...] = (
    LanguageInfo(Language.EN, "English", "English", "Latin",
                 "reviewed", "reviewed", "reviewed", "strong", False),
    LanguageInfo(Language.HI, "हिन्दी", "Hindi", "Devanagari",
                 "unreviewed", "unreviewed", "unreviewed", "basic", True),
    LanguageInfo(Language.KN, "ಕನ್ನಡ", "Kannada", "Kannada",
                 "unreviewed", "unreviewed", "unreviewed", "basic", True),
    LanguageInfo(Language.TA, "தமிழ்", "Tamil", "Tamil",
                 "fallback", "fallback", "fallback", "basic", True),
    LanguageInfo(Language.TE, "తెలుగు", "Telugu", "Telugu",
                 "fallback", "fallback", "fallback", "basic", True),
    LanguageInfo(Language.BN, "বাংলা", "Bengali", "Bengali",
                 "fallback", "fallback", "fallback", "none", True),
    LanguageInfo(Language.MR, "मराठी", "Marathi", "Devanagari",
                 "fallback", "fallback", "fallback", "none", True),
    LanguageInfo(Language.HI_LATN, "Hinglish", "Hindi (Latin script)", "Latin",
                 "fallback", "fallback", "fallback", "basic", True),
)

_BY_CODE: dict[str, LanguageInfo] = {info.code.value: info for info in LANGUAGES}


def get_language(code: Language | str) -> LanguageInfo:
    return _BY_CODE[str(code)]


def catalog_languages() -> list[Language]:
    """Response languages with a report catalog (meta `languages`, v1 meaning)."""
    return [info.code for info in LANGUAGES if info.has_catalog]


def rendered_language(requested: Language) -> Language:
    """The language text will actually be written in: the request, or English on fallback."""
    return requested if get_language(requested).has_catalog else Language.EN
