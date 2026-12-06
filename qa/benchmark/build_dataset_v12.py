"""Build the v1.2 HOLDOUT (dataset_v1_2_holdout.jsonl) from cases_data_v12.py.

Never-measured holdout: do NOT copy it into backend/, do not share case content or ids with
other sessions, and do not tune against it. Refuses overlap with v1.0 / v1.1 texts.
Row order is a seeded shuffle so ids do not reveal label grouping.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from build_dataset import AMBIGUOUS_ACTION, LEGIT_ACTION, spans_for
from cases_data import CATEGORY_ACTIONS
from cases_data_v12 import AMBIGUOUS, LEGITIMATE, SUSPICIOUS

HERE = Path(__file__).parent


def main() -> None:
    rows: list[dict] = []
    for lang, cat, text, quotes, limited in SUSPICIOUS:
        rows.append({"label": "suspicious", "category": cat, "language": lang, "text": text,
                     "evidence": spans_for(text, quotes), "expected_action": CATEGORY_ACTIONS[cat],
                     "confidence_limited": limited})
    for lang, text in LEGITIMATE:
        rows.append({"label": "legitimate", "category": "none_detected", "language": lang, "text": text,
                     "evidence": [], "expected_action": LEGIT_ACTION, "confidence_limited": False})
    for lang, text in AMBIGUOUS:
        rows.append({"label": "ambiguous", "category": "other", "language": lang, "text": text,
                     "evidence": [], "expected_action": AMBIGUOUS_ACTION, "confidence_limited": True})
    seen: set[str] = set()
    for name in ("dataset_v1.jsonl", "dataset_v1_1_dev.jsonl", "dataset_v1_1_holdout.jsonl"):
        for line in (HERE / name).read_text(encoding="utf-8").splitlines():
            if line.strip():
                seen.add(json.loads(line)["text"])
    dups = [r["text"][:30] for r in rows if r["text"] in seen]
    if dups:
        raise SystemExit(f"overlap with earlier datasets: {dups}")
    random.Random(1202).shuffle(rows)
    with (HERE / "dataset_v1_2_holdout.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for i, r in enumerate(rows, 1):
            fh.write(json.dumps({"id": f"v12h-{i:03d}", "dataset_version": "1.2.0", "split": "v1.2-holdout", **r},
                                ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} cases -> dataset_v1_2_holdout.jsonl")


if __name__ == "__main__":
    main()
