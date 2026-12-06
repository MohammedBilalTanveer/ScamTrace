"""Run the labelled benchmark against a RUNNING backend and write a dated report.

Only measured numbers are reported; nothing is estimated. Standard library only.

Positive prediction = verdict in --positive-verdicts (default: suspicious,high_risk).
Ambiguous cases are excluded from precision/recall/FPR and reported separately
(verdict distribution, how many were handled cautiously).

Usage:
  python run_benchmark.py --base-url http://localhost:8000 [--split test|dev|all]
                          [--limit N] [--delay 0.2] [--out reports/]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).parent
CAUTIOUS_VERDICTS = {"inconclusive", "no_strong_indicators", "some_concerns"}


def post_json(url: str, payload: dict, timeout: float) -> tuple[int, dict | None, float, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            status, headers = resp.status, dict(resp.headers)
    except urllib.error.HTTPError as exc:
        body, status, headers = exc.read(), exc.code, dict(exc.headers)
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, None, time.perf_counter() - t0, {}
    elapsed = time.perf_counter() - t0
    try:
        return status, json.loads(body), elapsed, headers
    except json.JSONDecodeError:
        return status, None, elapsed, headers


def analyze(base: str, text: str, timeout: float, max_retries: int = 5) -> tuple[int, dict | None, float]:
    """POST /analyze/text, honouring 429 Retry-After (rate limit is a backend control, not a failure)."""
    total = 0.0
    for _ in range(max_retries):
        status, body, elapsed, headers = post_json(f"{base}/api/v1/analyze/text", {"text": text}, timeout)
        if status == 429:
            wait = float(headers.get("Retry-After", headers.get("retry-after", "2")) or 2)
            time.sleep(min(wait, 30))
            continue
        total += elapsed
        return status, body, total
    return 429, None, total


def grounding(body: dict) -> tuple[int, int, int]:
    """Return (findings_with_offsets, grounded, total_findings) checked against extraction.text."""
    text = (body.get("extraction") or {}).get("text") or ""
    with_offsets = grounded = 0
    findings = body.get("findings") or []
    for f in findings:
        ev = f.get("evidence")
        if not ev or ev.get("start") is None or ev.get("end") is None:
            continue
        with_offsets += 1
        if text[ev["start"]:ev["end"]] == ev.get("quote"):
            grounded += 1
    return with_offsets, grounded, len(findings)


def overlaps(ev: dict, gold: list[dict]) -> bool:
    if ev.get("start") is None:
        return False
    return any(ev["start"] < g["end"] and g["start"] < ev["end"] for g in gold)


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    k = max(0, min(len(s) - 1, round(pct / 100 * (len(s) - 1))))
    return s[k]


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else float("nan")
    r = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * p * r / (p + r) if p == p and r == r and (p + r) else float("nan")
    return p, r, f1


def fmt(x: float) -> str:
    return "n/a" if x != x else f"{x:.3f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--dataset", default=str(HERE / "dataset_v1.jsonl"))
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--delay", type=float, default=0.1, help="seconds between requests (rate limiting)")
    ap.add_argument("--timeout", type=float, default=60.0)
    ap.add_argument("--positive-verdicts", default="suspicious,high_risk")
    ap.add_argument("--out", default=str(HERE / "reports"))
    ap.add_argument("--workers", type=int, default=1, help="parallel requests (use with live Gemini)")
    ap.add_argument("--no-ids", action="store_true", help="omit per-case ID lists from the report (use for held-out sets)")
    args = ap.parse_args()

    base = args.base_url.rstrip("/")
    positives = set(args.positive_verdicts.split(","))
    rows = [json.loads(l) for l in Path(args.dataset).read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.split != "all":
        rows = [r for r in rows if r["split"] == args.split]
    if args.limit:
        rows = rows[: args.limit]

    try:
        with urllib.request.urlopen(base + "/api/v1/meta", timeout=10) as resp:
            meta = json.loads(resp.read())
    except Exception as exc:  # noqa: BLE001 - report and abort: backend must be running
        print(f"ERROR: backend not reachable at {base}: {exc.__class__.__name__}", file=sys.stderr)
        return 2

    results, latencies = [], []
    failures = Counter()
    ground_with = ground_ok = 0
    gold_hit = gold_total = 0
    # Optional parallelism (live-Gemini runs take ~30-40 s per call). Results keep dataset order.
    from concurrent.futures import ThreadPoolExecutor
    def _one(row):
        out = analyze(base, row["text"], args.timeout)
        if args.delay and args.workers == 1:
            time.sleep(args.delay)
        return out
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        fetched = list(pool.map(_one, rows))
    live_n = degraded_n = 0
    notes_counter: Counter = Counter()
    for i, (row, (status, body, elapsed)) in enumerate(zip(rows, fetched), 1):
        latencies.append(elapsed)
        if status != 200 or not body:
            failures[f"http_{status}"] += 1
            results.append({"id": row["id"], "label": row["label"], "category": row["category"], "language": row.get("language", "en"), "error": status})
            continue
        eng = body.get("engine") or {}
        if eng.get("llm_used"):
            live_n += 1
        else:
            degraded_n += 1
            for n_ in eng.get("notes") or []:
                notes_counter[n_[:80]] += 1
        w, g, _ = grounding(body)
        ground_with += w
        ground_ok += g
        if row["label"] == "suspicious":
            gold_total += 1
            evs = [f.get("evidence") for f in body.get("findings", []) if f.get("evidence")]
            if any(overlaps(e, row["evidence"]) for e in evs):
                gold_hit += 1
        results.append({
            "id": row["id"], "label": row["label"], "category": row["category"], "language": row.get("language", "en"),
            "verdict": body.get("verdict"), "risk_score": body.get("risk_score"),
            "confidence": body.get("confidence"), "primary_category": body.get("primary_category"),
            "predicted_positive": body.get("verdict") in positives,
            "confidence_limited": row["confidence_limited"], "latency_s": round(elapsed, 4),
            "llm_used": bool(eng.get("llm_used")),
        })

    scored = [r for r in results if "error" not in r and r["label"] in {"suspicious", "legitimate"}]
    tp = sum(r["label"] == "suspicious" and r["predicted_positive"] for r in scored)
    fn = sum(r["label"] == "suspicious" and not r["predicted_positive"] for r in scored)
    fp = sum(r["label"] == "legitimate" and r["predicted_positive"] for r in scored)
    tn = sum(r["label"] == "legitimate" and not r["predicted_positive"] for r in scored)
    precision, recall, f1 = prf(tp, fp, fn)
    fpr = fp / (fp + tn) if fp + tn else float("nan")

    per_cat = defaultdict(lambda: Counter())
    for r in scored:
        if r["label"] == "suspicious":
            per_cat[r["category"]]["n"] += 1
            per_cat[r["category"]]["detected"] += r["predicted_positive"]
            per_cat[r["category"]]["category_match"] += r.get("primary_category") == r["category"]
    per_lang = defaultdict(lambda: Counter())
    for r in scored:
        c = per_lang[r["language"]]
        key = ("tp" if r["predicted_positive"] else "fn") if r["label"] == "suspicious" else ("fp" if r["predicted_positive"] else "tn")
        c[key] += 1
    amb = [r for r in results if "error" not in r and r["label"] == "ambiguous"]
    amb_verdicts = Counter(r["verdict"] for r in amb)
    amb_cautious = sum(r["verdict"] in CAUTIOUS_VERDICTS for r in amb)
    lim = [r for r in scored if r["label"] == "suspicious" and r["confidence_limited"]]
    lim_not_high = sum(r["confidence"] != "high" for r in lim)
    fp_ids = [r["id"] for r in scored if r["label"] == "legitimate" and r["predicted_positive"]]
    fn_ids = [r["id"] for r in scored if r["label"] == "suspicious" and not r["predicted_positive"]]

    now = datetime.now(timezone.utc)
    lat = [r["latency_s"] for r in results if "latency_s" in r]
    L = [
        f"# SCAMTRACE benchmark report — {now.strftime('%Y-%m-%d %H:%M UTC')}", "",
        f"- Dataset: `{Path(args.dataset).name}` version {rows[0]['dataset_version'] if rows else '?'}, "
        f"split=`{args.split}`, cases run: {len(rows)}",
        f"- Backend: `{base}` version `{meta.get('version')}` mode `{meta.get('mode')}` "
        f"features `{json.dumps(meta.get('features'))}` rules `{meta.get('rules_version')}`",
        f"- Positive prediction = verdict in `{sorted(positives)}`",
        f"- Request failures: {dict(failures) or 'none'}",
        f"- Engine path per case: llm_used=true {live_n}, degraded (rules only) {degraded_n}"
        + (f"; degradation notes: {dict(notes_counter)}" if notes_counter else ""), "",
        "> Synthetic dataset; results do not generalise to real-world traffic. Dev split may have been used for tuning; "
        "quote `test` split numbers for honest claims.", "",
        "## Overall (suspicious vs legitimate; ambiguous excluded)", "",
        f"| precision | recall | F1 | false-positive rate | scored |", "|---|---|---|---|---|",
        f"| {fmt(precision)} | {fmt(recall)} | {fmt(f1)} | {fmt(fpr)} | {len(scored)} |", "",
        "Confusion matrix (rows = truth):", "",
        "| | predicted positive | predicted not positive |", "|---|---|---|",
        f"| suspicious | {tp} | {fn} |", f"| legitimate | {fp} | {tn} |", "",
        *([] if args.no_ids else [f"Missed suspicious IDs: {fn_ids or 'none'}  ", f"False-positive legitimate IDs: {fp_ids or 'none'}", ""]),
        "## Per category (suspicious only)", "", "| category | n | detected | recall | primary_category match |", "|---|---|---|---|---|",
    ]
    for cat, c in sorted(per_cat.items()):
        L.append(f"| {cat} | {c['n']} | {c['detected']} | {fmt(c['detected'] / c['n'])} | {c['category_match']}/{c['n']} |")
    L += ["", "## Per language (suspicious recall / legitimate FPR)", "",
          "| language | suspicious n | recall | legitimate n | FPR | precision |", "|---|---|---|---|---|---|"]
    for lang, c in sorted(per_lang.items()):
        sn, ln = c["tp"] + c["fn"], c["fp"] + c["tn"]
        lp, lr, _ = prf(c["tp"], c["fp"], c["fn"])
        L.append(f"| {lang} | {sn} | {fmt(lr)} | {ln} | {fmt(c['fp'] / ln) if ln else 'n/a'} | {fmt(lp)} |")
    L += ["", "## Ambiguous cases", "",
          f"- n={len(amb)}; verdict distribution: {dict(amb_verdicts)}",
          f"- handled cautiously (inconclusive / no strong indicators / some concerns): {amb_cautious}/{len(amb)}",
          f"- confidence-limited suspicious cases NOT rated high confidence: {lim_not_high}/{len(lim)}", "",
          "## Evidence grounding", "",
          f"- findings with offsets: {ground_with}; offsets matching quote in `extraction.text`: {ground_ok} "
          f"(rate {fmt(ground_ok / ground_with) if ground_with else 'n/a'})",
          f"- suspicious cases with a finding overlapping a gold evidence span: {gold_hit}/{gold_total}", "",
          "## Latency (client-side, includes network, excludes 429 backoff waits)", "",
          f"- p50 {fmt(percentile(lat, 50))}s, p95 {fmt(percentile(lat, 95))}s, "
          f"max {fmt(max(lat) if lat else float('nan'))}s, mean {fmt(statistics.mean(lat) if lat else float('nan'))}s (n={len(lat)})", ""]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    (out_dir / f"benchmark-{stamp}.md").write_text("\n".join(L), encoding="utf-8")
    (out_dir / f"benchmark-{stamp}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print("\n".join(L))
    print(f"\nreport: {out_dir / f'benchmark-{stamp}.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
