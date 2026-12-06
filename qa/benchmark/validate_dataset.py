"""Validate dataset_v1.jsonl: schema, offsets==quotes, safety of synthetic data.

Exit code 0 = valid. Usage: python validate_dataset.py [path]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

LABELS = {"suspicious", "legitimate", "ambiguous"}
SCAM_TYPES = {
    "phishing_credentials", "banking_kyc", "upi_payment", "fake_job_offer", "investment_scam",
    "authority_impersonation", "fake_delivery", "tech_support_remote_access", "romance_social",
    "lottery_reward", "other", "none_detected",
}
REQUIRED = {"id", "dataset_version", "split", "language", "label", "category", "text",
            "evidence", "expected_action", "confidence_limited"}
URL_RE = re.compile(r"(?:https?|hxxp)://([^\s/:?#]+)", re.I)
RESERVED_TLDS = (".example", ".invalid", ".test", ".localhost")


def validate(path: Path) -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()
    rows = []
    for ln, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {ln}: invalid JSON ({exc})")
            continue
        rows.append(row)
        rid = row.get("id", f"line{ln}")
        missing = REQUIRED - row.keys()
        if missing:
            errors.append(f"{rid}: missing fields {sorted(missing)}")
            continue
        if rid in seen_ids:
            errors.append(f"{rid}: duplicate id")
        seen_ids.add(rid)
        if row["text"] in seen_texts:
            errors.append(f"{rid}: duplicate text")
        seen_texts.add(row["text"])
        if row["label"] not in LABELS:
            errors.append(f"{rid}: bad label {row['label']!r}")
        if row["category"] not in SCAM_TYPES:
            errors.append(f"{rid}: bad category {row['category']!r}")
        if row["split"] not in {"dev", "test", "v1.1-dev", "v1.1-holdout", "v1.2-holdout", "v2.0-dev", "v2.0-holdout"}:
            errors.append(f"{rid}: bad split")
        if not isinstance(row["confidence_limited"], bool):
            errors.append(f"{rid}: confidence_limited must be bool")
        if row["language"] not in {"en", "hi", "hi-Latn", "te", "ta", "bn", "mr", "kn", "kn+en", "hi+en"}:
            errors.append(f"{rid}: bad language {row['language']!r}")
        text = row["text"]
        if not text.strip() or len(text) > 20000:
            errors.append(f"{rid}: text empty or too long")
        if row["label"] == "suspicious" and not row["evidence"]:
            errors.append(f"{rid}: suspicious case needs evidence spans")
        if row["label"] != "suspicious" and row["evidence"]:
            errors.append(f"{rid}: non-suspicious case must not carry evidence")
        for ev in row["evidence"]:
            s, e, q = ev.get("start"), ev.get("end"), ev.get("quote")
            if not (isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(text)):
                errors.append(f"{rid}: bad offsets {s},{e}")
            elif text[s:e] != q:
                errors.append(f"{rid}: offset mismatch text[{s}:{e}]={text[s:e]!r} != {q!r}")
        # Safety of synthetic data: every URL host must use a reserved TLD.
        for host in URL_RE.findall(text):
            if not host.lower().endswith(RESERVED_TLDS):
                errors.append(f"{rid}: non-reserved domain {host!r}")
    return errors, rows  # type: ignore[return-value]


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "dataset_v1.jsonl"
    errors, rows = validate(path)  # type: ignore[misc]
    by_label = Counter(r["label"] for r in rows)
    by_cat = Counter(r["category"] for r in rows)
    by_split = Counter(r["split"] for r in rows)
    print(f"cases: {len(rows)}  labels: {dict(by_label)}  splits: {dict(by_split)}")
    print(f"categories: {dict(by_cat)}")
    if errors:
        print(f"INVALID: {len(errors)} problem(s)")
        for err in errors:
            print("  -", err)
        return 1
    print("OK: all offsets match quotes; all URLs use reserved TLDs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
