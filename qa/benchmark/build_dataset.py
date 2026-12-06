"""Build dataset_v1.jsonl from cases_data.py.

Offsets are Unicode code-point indices, half-open [start, end), matching
docs/API_CONTRACT.md (Python str indexing is by code point).

Usage:  python build_dataset.py
"""
from __future__ import annotations

import json
from pathlib import Path

from cases_data import AMBIGUOUS, CATEGORY_ACTIONS, LEGITIMATE, SUSPICIOUS

DATASET_VERSION = "1.0.0"
HERE = Path(__file__).parent
OUT = HERE / "dataset_v1.jsonl"

AMBIGUOUS_ACTION = (
    "Insufficient context. Do not act on the message; verify with the supposed sender "
    "through an independently known channel."
)
LEGIT_ACTION = "No scam indicators intended. Normal caution: use official apps/sites; never share OTPs."


def spans_for(text: str, quotes: list[str]) -> list[dict]:
    spans = []
    for q in quotes:
        start = text.find(q)
        if start < 0:
            raise ValueError(f"quote not found: {q!r} in {text!r}")
        if text.count(q) > 1:
            raise ValueError(f"quote ambiguous (appears >1 time): {q!r}")
        spans.append({"quote": q, "start": start, "end": start + len(q)})
    return spans


def split_for(index: int) -> str:
    # Every 4th case is held out: do NOT tune rules/prompts against split == "test".
    return "test" if index % 4 == 3 else "dev"


def main() -> None:
    rows: list[dict] = []
    for cat, text, quotes, limited in SUSPICIOUS:
        rows.append({
            "label": "suspicious", "category": cat, "text": text,
            "evidence": spans_for(text, quotes),
            "expected_action": CATEGORY_ACTIONS[cat],
            "confidence_limited": limited,
        })
    for text in LEGITIMATE:
        rows.append({
            "label": "legitimate", "category": "none_detected", "text": text,
            "evidence": [], "expected_action": LEGIT_ACTION, "confidence_limited": False,
        })
    for text in AMBIGUOUS:
        rows.append({
            "label": "ambiguous", "category": "other", "text": text,
            "evidence": [], "expected_action": AMBIGUOUS_ACTION, "confidence_limited": True,
        })
    with OUT.open("w", encoding="utf-8", newline="\n") as fh:
        for i, row in enumerate(rows, start=1):
            full = {"id": f"c{i:03d}", "dataset_version": DATASET_VERSION,
                    "split": split_for(i - 1), "language": "en", **row}
            fh.write(json.dumps(full, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} cases to {OUT}")


if __name__ == "__main__":
    main()
