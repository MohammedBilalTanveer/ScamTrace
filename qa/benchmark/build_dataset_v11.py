"""Build dataset v1.1 dev + holdout files from cases_data_v11.py.

Outputs (JSONL, same schema as v1.0 plus `language` values en|hi|hi-Latn|te|ta):
  dataset_v1_1_dev.jsonl      split "v1.1-dev"      (shareable with backend for tuning)
  dataset_v1_1_holdout.jsonl  split "v1.1-holdout"  (STRICTLY OUT of backend work: never copy
                                                    into backend/, never describe cases)
Stratified ~60/40 within each (label, category): items with in-group index % 5 in {1, 3} -> holdout.
v1.0 files are not touched.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from cases_data import CATEGORY_ACTIONS
from cases_data_v11 import AMBIGUOUS, LEGITIMATE, SUSPICIOUS
from build_dataset import AMBIGUOUS_ACTION, LEGIT_ACTION, spans_for

HERE = Path(__file__).parent
VERSION = "1.1.0"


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

    # refuse overlap with v1.0 texts
    v10 = {json.loads(l)["text"] for l in (HERE / "dataset_v1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    dup = [r["text"][:40] for r in rows if r["text"] in v10]
    if dup:
        raise SystemExit(f"v1.1 texts duplicate v1.0: {dup}")

    seen: dict[tuple, int] = defaultdict(int)
    dev, hold = [], []
    for r in rows:
        key = (r["label"], r["category"])
        idx = seen[key]
        seen[key] += 1
        (hold if idx % 5 in (1, 3) else dev).append(r)

    for name, part, split, prefix in (("dataset_v1_1_dev.jsonl", dev, "v1.1-dev", "v11d"),
                                      ("dataset_v1_1_holdout.jsonl", hold, "v1.1-holdout", "v11h")):
        with (HERE / name).open("w", encoding="utf-8", newline="\n") as fh:
            for i, r in enumerate(part, 1):
                fh.write(json.dumps({"id": f"{prefix}-{i:03d}", "dataset_version": VERSION, "split": split, **r},
                                    ensure_ascii=False) + "\n")
        print(f"wrote {len(part)} cases -> {name}")


if __name__ == "__main__":
    main()
