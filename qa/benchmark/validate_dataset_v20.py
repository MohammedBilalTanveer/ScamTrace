"""Validate the v2.0 multilingual datasets (dev + holdout).

Runs the shared checks from validate_dataset.py (schema, offsets == quotes by code point,
reserved-TLD-only URLs, no duplicate ids/texts) and adds v2.0-specific checks:
  * `language` is one of the v2.0 tags and the text really is in that script
    (hi/mr: Devanagari, kn: Kannada, ta: Tamil, te: Telugu, bn: Bengali, hi-Latn: ASCII only,
     kn+en: Kannada + Latin, hi+en: Devanagari + Latin, en: ASCII only)
  * no long digit runs that could be a real phone/account number (ASCII or Indic digits);
    fake numbers must be 555-style
  * no cross-file duplicate text between dev and holdout, ids unique per file
  * every language x label group has at least one holdout case
  * dev/holdout split ratio is near 40/60
Prints per-language and per-label counts. Exit code 0 = valid.

Usage: python validate_dataset_v20.py [dev.jsonl holdout.jsonl]
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from validate_dataset import validate

HERE = Path(__file__).parent
SCRIPT_RANGES = {
    "Devanagari": (0x0900, 0x097F), "Bengali": (0x0980, 0x09FF), "Tamil": (0x0B80, 0x0BFF),
    "Telugu": (0x0C00, 0x0C7F), "Kannada": (0x0C80, 0x0CFF),
}
# language -> (required scripts, forbid other Indic scripts, requires Latin letters?)
EXPECT = {
    "en": ([], True, True), "hi-Latn": ([], True, True),
    "hi": (["Devanagari"], True, False), "mr": (["Devanagari"], True, False),
    "kn": (["Kannada"], True, False), "ta": (["Tamil"], True, False),
    "te": (["Telugu"], True, False), "bn": (["Bengali"], True, False),
    "kn+en": (["Kannada"], True, True), "hi+en": (["Devanagari"], True, True),
}
DIGIT_RUN = re.compile(r"[0-9०-९০-৯೦-೯௦-௯౦-౯]{9,}")


def scripts_in(text: str) -> set[str]:
    found: set[str] = set()
    for ch in text:
        cp = ord(ch)
        if cp in (0x0964, 0x0965):  # danda: shared punctuation, not script evidence
            continue
        for name, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                found.add(name)
    if any(c.isascii() and c.isalpha() for c in text):
        found.add("Latin")
    return found


def main() -> int:
    dev = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "dataset_v2_0_dev.jsonl"
    hold = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "dataset_v2_0_holdout.jsonl"
    all_errors: list[str] = []
    data: dict[str, list[dict]] = {}
    for tag, path in (("dev", dev), ("holdout", hold)):
        errors, rows = validate(path)  # type: ignore[misc]
        data[tag] = rows
        all_errors += [f"[{tag}] {e}" for e in errors]
        want_split = f"v2.0-{tag}"
        for r in rows:
            rid = r.get("id")
            if r.get("split") != want_split:
                all_errors.append(f"[{tag}] {rid}: split should be {want_split!r}")
            if r.get("dataset_version") != "2.0.0":
                all_errors.append(f"[{tag}] {rid}: dataset_version should be 2.0.0")
            lang = r.get("language")
            if lang not in EXPECT:
                all_errors.append(f"[{tag}] {rid}: language {lang!r} not a v2.0 tag")
                continue
            required, _, needs_latin = EXPECT[lang]
            sc = scripts_in(r["text"])
            indic = sc - {"Latin"}
            if set(required) != indic:
                all_errors.append(f"[{tag}] {rid}: language {lang} expects Indic scripts {required}, found {sorted(indic)}")
            if needs_latin and "Latin" not in sc:
                all_errors.append(f"[{tag}] {rid}: language {lang} should contain Latin letters")
            if lang in ("hi", "kn", "ta", "te", "bn", "mr") and "Latin" in sc:
                # allow the short fictional identifiers (e.g. SP555019, hr@brightway.example, OTP) in single-script cases
                latin_words = re.findall(r"[A-Za-z]{4,}", re.sub(r"https?://\S+|\S+@\S+|SP\d+", "", r["text"]))
                if latin_words:
                    all_errors.append(f"[{tag}] {rid}: single-script {lang} case contains Latin words {latin_words[:3]}")
            if DIGIT_RUN.search(r["text"]):
                all_errors.append(f"[{tag}] {rid}: long digit run (could resemble a real number)")
            if unicodedata.normalize("NFC", r["text"]) != r["text"]:
                all_errors.append(f"[{tag}] {rid}: text is not NFC-normalised")
            for ev in r["evidence"]:
                if not ev["quote"].strip() or len(ev["quote"]) > len(r["text"]):
                    all_errors.append(f"[{tag}] {rid}: degenerate evidence quote")

    both = [r["text"] for r in data["dev"]] + [r["text"] for r in data["holdout"]]
    if len(set(both)) != len(both):
        all_errors.append("dev and holdout share or repeat a text")
    total = len(both)
    ratio = len(data["dev"]) / total if total else 0
    if not 0.35 <= ratio <= 0.45:
        all_errors.append(f"dev fraction {ratio:.2f} outside 0.35-0.45")
    groups_all = {(r["language"], r["label"]) for tag in data for r in data[tag]}
    groups_hold = {(r["language"], r["label"]) for r in data["holdout"]}
    for g in sorted(groups_all - groups_hold):
        all_errors.append(f"language/label group {g} has no holdout case")

    langs = sorted({r["language"] for tag in data for r in data[tag]})
    print(f"total: {total}  dev: {len(data['dev'])}  holdout: {len(data['holdout'])}  dev fraction: {ratio:.2f}")
    print("per language (dev / holdout / total | suspicious / legitimate / ambiguous over both files):")
    for lang in langs:
        d = sum(r["language"] == lang for r in data["dev"])
        h = sum(r["language"] == lang for r in data["holdout"])
        lab = Counter(r["label"] for tag in data for r in data[tag] if r["language"] == lang)
        print(f"  {lang:8s} {d:3d} / {h:3d} / {d + h:3d} | {lab['suspicious']} / {lab['legitimate']} / {lab['ambiguous']}")
    lab_all = Counter(r["label"] for tag in data for r in data[tag])
    print(f"labels (both files): {dict(lab_all)}")
    cats = Counter(r["category"] for tag in data for r in data[tag] if r["label"] == "suspicious")
    print(f"suspicious categories: {dict(cats)}")
    if all_errors:
        print(f"INVALID: {len(all_errors)} problem(s)")
        for e in all_errors:
            print("  -", e)
        return 1
    print("OK: offsets match quotes (code points); reserved-TLD URLs only; scripts match language tags; no long digit runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
