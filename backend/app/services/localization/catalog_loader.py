"""Loads the static message catalogs (`app/data/i18n/<lang>.json`) once and caches them.

The English catalog is the source of truth for keys. Its `coach` section is the existing
`app/data/coach/situations.json` (shared with the frontend's offline copy), so English coach
wording lives in exactly one place.

`translate_english(text, lang)` maps an English message produced by the pipeline (a limitation,
note or reason) to the same message in `lang`, using the English catalog's `messages` section as
msgids. Templates such as "Only the first {max_chars} characters..." are matched with their
placeholder values carried over unchanged. Unknown text returns None (caller keeps English and
marks the output `partial`).
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
I18N_DIR = DATA_DIR / "i18n"
_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


@lru_cache
def load_catalog(lang: str) -> dict[str, Any] | None:
    """Catalog for `lang`, or None when the language has no catalog file."""
    path = I18N_DIR / f"{lang}.json"
    if not path.is_file():
        return None
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    if lang == "en":
        data = dict(data)
        data["coach"] = json.loads((DATA_DIR / "coach" / "situations.json")
                                   .read_text(encoding="utf-8"))
    return data


def available_catalogs() -> list[str]:
    return sorted(p.stem for p in I18N_DIR.glob("*.json"))


def flatten(node: Any, prefix: str = "") -> dict[str, Any]:
    """Flatten nested dicts/lists to dotted keys (lists keep their indices)."""
    out: dict[str, Any] = {}
    if isinstance(node, dict):
        for key, value in node.items():
            out.update(flatten(value, f"{prefix}{key}."))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            out.update(flatten(value, f"{prefix}{index}."))
    else:
        out[prefix[:-1]] = node
    return out


def fill(template: str, **values: object) -> str:
    """Substitute `{name}` placeholders without interpreting any other braces."""
    return _PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), m.group(0))), template)


@lru_cache
def _english_index() -> tuple[dict[str, str], tuple[tuple[re.Pattern[str], str], ...]]:
    en = load_catalog("en")
    assert en is not None
    exact: dict[str, str] = {}
    templates: list[tuple[re.Pattern[str], str]] = []
    for key, text in en["messages"].items():
        if _PLACEHOLDER.search(text):
            parts = _PLACEHOLDER.split(text)
            # split() alternates literal, name, literal, ...
            regex = "".join(re.escape(p) if i % 2 == 0 else f"(?P<{p}>.+?)"
                            for i, p in enumerate(parts))
            templates.append((re.compile(f"^{regex}$", re.DOTALL), key))
        else:
            exact[text] = key
    return exact, tuple(templates)


def message_key(english: str) -> tuple[str, dict[str, str]] | None:
    """(key, placeholder values) for a known English message, else None."""
    exact, templates = _english_index()
    if english in exact:
        return exact[english], {}
    for pattern, key in templates:
        match = pattern.match(english)
        if match:
            return key, match.groupdict()
    return None


def translate_english(english: str, lang: str) -> str | None:
    """`english` rendered in `lang` via the messages catalog, or None if unknown."""
    if lang == "en":
        return english
    found = message_key(english)
    catalog = load_catalog(lang)
    if found is None or catalog is None:
        return None
    key, values = found
    template = catalog.get("messages", {}).get(key)
    return fill(template, **values) if template else None
