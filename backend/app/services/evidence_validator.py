"""Verifies that every quoted piece of evidence really appears in the analysed text."""

import re

MAX_QUOTE_CHARS = 300
_WS = re.compile(r"\s+")


def clean_quote(quote: str) -> str:
    return quote.strip()[:MAX_QUOTE_CHARS]


def locate_quote(
    text: str, quote: str, start: int | None = None, end: int | None = None,
) -> tuple[bool, int | None, int | None]:
    """Return (exists, start, end).

    * offsets given and `text[start:end] == quote`          -> verified offsets
    * otherwise exact quote found exactly once               -> its offsets
    * quote found several times (ambiguous)                  -> exists, offsets None
    * quote absent / empty                                    -> not exists (caller drops finding)
    """
    quote = clean_quote(quote)
    if not quote:
        return False, None, None
    if (start is not None and end is not None and 0 <= start < end <= len(text)
            and text[start:end] == quote):
        return True, start, end
    first = text.find(quote)
    if first < 0:
        return False, None, None
    if text.find(quote, first + 1) < 0:
        return True, first, first + len(quote)
    return True, None, None


def offsets_valid(text: str, quote: str, start: int | None, end: int | None) -> bool:
    return (start is not None and end is not None and 0 <= start < end <= len(text)
            and text[start:end] == quote)


def sanitize_model_text(value: str, max_chars: int = 300) -> str:
    """Make model prose safe to display: single line, no control chars, bounded length."""
    value = re.sub(r"[\x00-\x1f\x7f]", " ", value)
    return _WS.sub(" ", value).strip()[:max_chars]
