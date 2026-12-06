"""Build the v2.0 MULTILINGUAL benchmark: dataset_v2_0_dev.jsonl + dataset_v2_0_holdout.jsonl.

Deterministic: the same cases_data_v20.py always yields byte-identical output (seeded, no clock).
Split is ~40% dev / ~60% holdout, stratified by (language, label) so every group is represented
in the holdout. Offsets are Unicode code-point indices, half-open [start, end), computed
programmatically (Python str indexing is by code point) per docs/API_CONTRACT.md section 1.

The HOLDOUT must never be copied into backend/ or described case-by-case; do not tune against it.
The dev file may be shared for tuning. Refuses overlap with every earlier dataset's text.

Usage: python build_dataset_v20.py
"""
from __future__ import annotations

import json
import random
import unicodedata
from collections import defaultdict
from pathlib import Path

from build_dataset import AMBIGUOUS_ACTION, LEGIT_ACTION, spans_for
from cases_data import CATEGORY_ACTIONS
from cases_data_v20 import AMBIGUOUS, LEGITIMATE, SUSPICIOUS

HERE = Path(__file__).parent
DATASET_VERSION = "2.0.0"
DEV_FRACTION = 0.4
SEED = 2000
EARLIER = ("dataset_v1.jsonl", "dataset_v1_1_dev.jsonl", "dataset_v1_1_holdout.jsonl", "dataset_v1_2_holdout.jsonl")


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def main() -> None:
    rows: list[dict] = []
    for lang, cat, text, quotes, limited in SUSPICIOUS:
        text = nfc(text)
        rows.append({"label": "suspicious", "category": cat, "language": lang, "text": text,
                     "evidence": spans_for(text, [nfc(q) for q in quotes]),
                     "expected_action": CATEGORY_ACTIONS[cat], "confidence_limited": limited})
    for lang, text in LEGITIMATE:
        rows.append({"label": "legitimate", "category": "none_detected", "language": lang,
                     "text": nfc(text), "evidence": [],
                     "expected_action": LEGIT_ACTION, "confidence_limited": False})
    for lang, text in AMBIGUOUS:
        rows.append({"label": "ambiguous", "category": "other", "language": lang,
                     "text": nfc(text), "evidence": [],
                     "expected_action": AMBIGUOUS_ACTION, "confidence_limited": True})

    seen: set[str] = set()
    for name in EARLIER:
        for line in (HERE / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                seen.add(json.loads(line)["text"])
    dups = [r["text"][:30] for r in rows if r["text"] in seen]
    if dups:
        raise SystemExit(f"overlap with earlier datasets: {dups}")
    if len({r["text"] for r in rows}) != len(rows):
        raise SystemExit("duplicate text inside v2.0 source cases")

    # Stratified deterministic split by (language, label).
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        groups[(r["language"], r["label"])].append(i)
    rng = random.Random(SEED)
    dev_idx: set[int] = set()
    for key in sorted(groups):
        idx = groups[key][:]
        rng.shuffle(idx)
        dev_idx.update(idx[: int(DEV_FRACTION * len(idx) + 0.5)])

    for split, prefix, is_dev in (("v2.0-dev", "v20d", True), ("v2.0-holdout", "v20h", False)):
        part = [r for i, r in enumerate(rows) if (i in dev_idx) == is_dev]
        random.Random(SEED + (1 if is_dev else 2)).shuffle(part)
        out = HERE / ("dataset_v2_0_dev.jsonl" if is_dev else "dataset_v2_0_holdout.jsonl")
        with out.open("w", encoding="utf-8", newline="\n") as fh:
            for n, r in enumerate(part, 1):
                fh.write(json.dumps({"id": f"{prefix}-{n:03d}", "dataset_version": DATASET_VERSION,
                                     "split": split, **r}, ensure_ascii=False) + "\n")
        print(f"wrote {len(part)} cases -> {out.name}")


if __name__ == "__main__":
    main()
