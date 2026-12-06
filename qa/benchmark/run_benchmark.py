"""Run the labelled benchmark against a RUNNING backend and write a dated report.

Only measured numbers are reported; nothing is estimated. Standard library only.

Positive prediction = verdict in --positive-verdicts (default: suspicious,high_risk).
Ambiguous cases are excluded from precision/recall/FPR and reported separately
(verdict distribution, how many were handled cautiously).

Usage:
  python run_benchmark.py --base-url http://localhost:8000 [--split test|dev|all]
                          [--limit N] [--delay 0.2] [--out reports/]

v2.0 multilingual additions (all optional; old invocations behave as before):
  --dataset dataset_v2_0_dev.jsonl        v2.0 datasets (split names v2.0-dev / v2.0-holdout; --split accepts any value)
  --response-language en|hi|kn|...        sent as `response_language` on every request (omitted by default)
  --input-language auto|en|hi|...         sent as `input_language` (omitted by default)
  --commit <sha>                          backend build id to record (else /meta `commit`/`build`, else "unknown")
Per-language metrics carry a sample-size column; groups with n < 20 scored cases print
"too small to report" instead of rates. If responses contain the v1.1 `language` block, detected vs
gold language accuracy is reported (code-switched gold tags accept `mixed` or the base language).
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
import subprocess

HERE = Path(__file__).parent
CAUTIOUS_VERDICTS = {"inconclusive", "no_strong_indicators", "some_concerns"}
MIN_LANG_N = 20  # per-language groups below this many scored cases are not reported as rates
# Gold language tag -> acceptable `language.detected` values (contract section 8.2).
GOLD_DETECTED = {
    "en": {"en"}, "hi": {"hi"}, "kn": {"kn"}, "hi-Latn": {"hi-Latn"}, "ta": {"ta"}, "te": {"te"},
    "bn": {"bn"}, "mr": {"mr"}, "kn+en": {"mixed", "kn"}, "hi+en": {"mixed", "hi"},
}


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


def analyze(base: str, text: str, timeout: float, max_retries: int = 5,
            extra: dict | None = None) -> tuple[int, dict | None, float]:
    """POST /analyze/text, honouring 429 Retry-After (rate limit is a backend control, not a failure)."""
    total = 0.0
    for _ in range(max_retries):
        status, body, elapsed, headers = post_json(f"{base}/api/v1/analyze/text", {"text": text, **(extra or {})}, timeout)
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


def git_head() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True, timeout=10)
        return out.stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def fmt(x: float) -> str:
    return "n/a" if x != x else f"{x:.3f}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--dataset", default=str(HERE / "dataset_v1.jsonl"))
    ap.add_argument("--split", default="all", help="dev | test | all (v1 datasets) or any split value in the dataset, e.g. v2.0-dev")
    ap.add_argument("--response-language", default="", help="send response_language=<code> with every request (default: omit)")
    ap.add_argument("--input-language", default="", help="send input_language=<code> with every request (default: omit)")
    ap.add_argument("--commit", default="", help="backend commit/build id to record (default: /meta commit|build, else unknown)")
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

    extra: dict = {}
    if args.response_language:
        extra["response_language"] = args.response_language
    if args.input_language:
        extra["input_language"] = args.input_language
    dataset_versions = sorted({r.get("dataset_version", "?") for r in rows})
    results, latencies = [], []
    failures = Counter()
    ground_with = ground_ok = 0
    gold_hit = gold_total = 0
    # Optional parallelism (live-Gemini runs take ~30-40 s per call). Results keep dataset order.
    from concurrent.futures import ThreadPoolExecutor
    def _one(row):
        out = analyze(base, row["text"], args.timeout, extra=extra)
        if args.delay and args.workers == 1:
            time.sleep(args.delay)
        return out
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        fetched = list(pool.map(_one, rows))
    live_n = degraded_n = 0
    notes_counter: Counter = Counter()
    lang_block_n = lang_ok = 0
    lang_conf: dict = defaultdict(Counter)  # gold tag -> Counter(detected)
    lang_ok_by: dict = defaultdict(Counter)  # gold tag -> {"n","ok"}
    translation_status: Counter = Counter()
    rendered_vs_requested: Counter = Counter()
    providers: Counter = Counter()
    models: Counter = Counter()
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
        for key, bag in (("provider", providers), ("model", models)):
            val = eng.get(key)
            if not val and key == "provider":
                val = (body.get("intelligence") or {}).get("provider")
            if val:
                bag[str(val)] += 1
        lb = body.get("language")
        if isinstance(lb, dict):
            lang_block_n += 1
            det = lb.get("detected")
            gold = row.get("language", "en")
            lang_conf[gold][str(det)] += 1
            lang_ok_by[gold]["n"] += 1
            if det in GOLD_DETECTED.get(gold, set()):
                lang_ok += 1
                lang_ok_by[gold]["ok"] += 1
            translation_status[str(lb.get("translation_status"))] += 1
            if args.response_language:
                rendered_vs_requested[f"requested={lb.get('response_language')} rendered={lb.get('rendered_language')}"] += 1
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
            **({"detected_language": lb.get("detected"), "translation_status": lb.get("translation_status"),
                "rendered_language": lb.get("rendered_language")} if isinstance(lb, dict) else {}),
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
        f"- Dataset versions in run: {dataset_versions}; response_language sent: `{args.response_language or '(none)'}`; "
        f"input_language sent: `{args.input_language or '(none)'}`",
        f"- Run metadata: rules_version `{meta.get('rules_version')}`, backend commit/build `{args.commit or meta.get('commit') or meta.get('build') or 'unknown'}` "
        f"(QA repo HEAD `{git_head()}`), mode `{meta.get('mode')}`, provider `{meta.get('provider') or dict(providers) or 'unknown'}`, "
        f"model `{meta.get('model') or dict(models) or 'unknown'}`, provider_status `{meta.get('provider_status', 'n/a')}`",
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
    L += ["", f"## Per language (suspicious recall / legitimate FPR; n < {MIN_LANG_N} scored cases is too small to report)", "",
          "| language | n scored | suspicious n | recall | legitimate n | FPR | precision |", "|---|---|---|---|---|---|---|"]
    small = "too small to report"
    for lang, c in sorted(per_lang.items()):
        sn, ln = c["tp"] + c["fn"], c["fp"] + c["tn"]
        if sn + ln < MIN_LANG_N:
            L.append(f"| {lang} | {sn + ln} | {sn} | {small} | {ln} | {small} | {small} |")
            continue
        lp, lr, _ = prf(c["tp"], c["fp"], c["fn"])
        L.append(f"| {lang} | {sn + ln} | {sn} | {fmt(lr)} | {ln} | {fmt(c['fp'] / ln) if ln else 'n/a'} | {fmt(lp)} |")
    if lang_block_n:
        L += ["", f"## Language detection (response `language` block present on {lang_block_n}/{len(rows)} cases)", "",
              f"- overall detected-vs-gold accuracy: {lang_ok}/{lang_block_n} ({fmt(lang_ok / lang_block_n)}); "
              "code-switched gold tags accept `mixed` or the base language", "",
              "| gold language | n | accuracy | detected distribution |", "|---|---|---|---|"]
        for lang in sorted(lang_ok_by):
            n_, ok_ = lang_ok_by[lang]["n"], lang_ok_by[lang]["ok"]
            acc = small if n_ < MIN_LANG_N else fmt(ok_ / n_)
            L.append(f"| {lang} | {n_} | {acc} | {dict(lang_conf[lang])} |")
        L += ["", f"- translation_status distribution: {dict(translation_status)}"]
        if rendered_vs_requested:
            L.append(f"- requested vs rendered response language: {dict(rendered_vs_requested)}")
    else:
        L += ["", "## Language detection", "", "- not reported: responses carried no `language` block (backend pre-v1.1 or field absent)."]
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
    (out_dir / f"benchmark-{stamp}.meta.json").write_text(json.dumps({
        "run_at": now.isoformat(), "dataset": Path(args.dataset).name, "dataset_versions": dataset_versions,
        "split": args.split, "cases": len(rows), "response_language": args.response_language or None,
        "input_language": args.input_language or None, "rules_version": meta.get("rules_version"),
        "backend_commit": args.commit or meta.get("commit") or meta.get("build") or "unknown",
        "qa_repo_head": git_head(), "mode": meta.get("mode"), "provider": meta.get("provider") or dict(providers) or None,
        "model": meta.get("model") or dict(models) or None, "provider_status": meta.get("provider_status"),
        "backend_version": meta.get("version"), "language_block_cases": lang_block_n,
    }, indent=1), encoding="utf-8")
    print("\n".join(L))
    print(f"\nreport: {out_dir / f'benchmark-{stamp}.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
