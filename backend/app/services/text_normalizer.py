"""Input normalisation. The normalised text is the single source of truth for evidence offsets."""

import re
import unicodedata
from dataclasses import dataclass, field

from app.core.errors import AppError, ErrorCode

# Control chars except \n and \t; zero-width and bidi-override characters used to hide keywords.
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
# Zero-width (U+200B-U+200F incl. ZWNJ/ZWJ), bidi embeddings/overrides/isolates, word joiner
# and invisible operators, BOM and soft hyphen.
INVISIBLE = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff\u00ad]")
_INVISIBLE = INVISIBLE
_HTML_COMMENT = re.compile(r"<!--.{0,4000}?-->", re.DOTALL)


@dataclass
class NormalizedText:
    text: str
    truncated: bool = False
    notes: list[str] = field(default_factory=list)


def normalize_text(raw: str, max_chars: int, *, truncate: bool = False) -> NormalizedText:
    """Clean `raw` for analysis.

    Raises INPUT_TOO_LARGE when over the limit unless `truncate` (used for OCR/email output).
    Raises INVALID_INPUT for empty/whitespace-only text.
    """
    notes: list[str] = []
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _CONTROL.sub("", text)
    if cleaned != text:
        notes.append("Control characters were removed before analysis.")
    text = cleaned
    stripped = _INVISIBLE.sub("", text)
    if stripped != text:
        notes.append("Invisible or direction-changing characters were removed; they are sometimes "
                     "used to hide wording.")
    text = stripped
    no_comments = _HTML_COMMENT.sub("", text)
    if no_comments != text:
        notes.append("Hidden HTML comments were removed before analysis.")
        text = no_comments
    text = unicodedata.normalize("NFC", text).strip()
    if not text:
        raise AppError(ErrorCode.INVALID_INPUT, "Please enter some text to check.", 422)
    truncated = False
    if len(text) > max_chars:
        if not truncate:
            raise AppError(ErrorCode.INPUT_TOO_LARGE,
                           f"That text is too long. The limit is {max_chars:,} characters.", 413)
        text = text[:max_chars]
        truncated = True
        notes.append(f"Only the first {max_chars:,} characters were analysed.")
    return NormalizedText(text=text, truncated=truncated, notes=notes)


def has_analyzable_content(text: str, min_chars: int) -> bool:
    """True if the text has enough letters/digits to say anything meaningful about."""
    return sum(ch.isalnum() for ch in text) >= min_chars
