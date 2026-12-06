# SCAMTRACE QA report

Log of what was **actually run**. Numbers are copied from tool output; anything not run is marked NOT RUN. Re-run and append a new dated section after each integration.

## Run 1 — 2026-12-06 (local, Windows, Python 3.12.5, Node 22.13)

Targets: backend `uvicorn app.main:app` v0.1.0 in **`degraded_demo` mode (no Gemini key: rules only, `llm=false`, `ocr=false`, `url_intel=false`)**; frontend Vite dev server on :5173. Both were mid-development by Sessions 1/2 at the time, so treat results as a snapshot.

### 1. Dataset
`python qa/benchmark/validate_dataset.py` → 161 cases (100 suspicious: 10 each of banking_kyc, upi_payment, fake_job_offer, investment_scam, authority_impersonation, fake_delivery, tech_support_remote_access, phishing_credentials, romance_social, lottery_reward; 41 legitimate; 20 ambiguous). Split: 121 `dev` / 40 `test`. **OK**: every evidence offset equals its quote; all URLs use reserved TLDs. Dataset v1.0.0 (161 cases) is within the 150–200 target; all synthetic, English only (no Hindi/transliterated cases yet).

### 2. Detection benchmark (`run_benchmark.py`, rules-only backend)
Positive = verdict ∈ {suspicious, high_risk}. Ambiguous excluded from P/R/FPR.

| Run | scored | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|
| all cases | 141 | 1.000 | 0.200 | 0.333 | 0.000 | 20 / 80 / 0 / 41 |
| `test` split only | 35 | 1.000 | 0.240 | 0.387 | 0.000 | 6 / 19 / 0 / 10 |
| all, `some_concerns` also positive | 141 | 0.949 | 0.370 | 0.532 | 0.049 | 37 / 63 / 2 / 39 |

- Per-category recall (strict positives): investment_scam 0/10, phishing_credentials 0/10, romance_social 0/10, fake_job_offer 1/10, upi_payment 1/10, authority/banking/fake_delivery 3/10 each, lottery 4/10, tech_support 5/10. `primary_category` matches the label in only 17/100.
- Ambiguous (n=20): 17 `no_strong_indicators`, 1 `some_concerns`, 1 `suspicious`, 1 `inconclusive`; 15/15 confidence-limited suspicious cases were not rated "high" confidence.
- Evidence grounding: 107/107 findings with offsets match their quote in `extraction.text` (1.000). 56/100 suspicious cases have a finding overlapping a gold evidence span.
- Latency (client-side, local, no Gemini): p50 0.006 s, p95 0.026 s, max 0.029 s (n=161).
- Reports: `qa/benchmark/reports/benchmark-*.md|json`.

**Interpretation:** the current rules are very conservative — zero false positives but they miss 80% of suspicious messages (an explicit "Pay a refundable registration fee of Rs 499" alone scores 38 → `some_concerns`; weights/thresholds need calibration on the `dev` split, plus more patterns for investment, phishing links, romance, UPI-collect). This is rules-only; the live-Gemini path is **NOT RUN** (no key), so no statement about the hybrid system's accuracy can be made. Small synthetic data: not a real-world accuracy claim.

### 3. Security suite (`run_security.py`, backend started with `RATE_LIMIT_PER_MINUTE=10000` so the suite is not throttled)
**152 PASS / 4 FAIL / 0 WARN / 1 SKIP (157 checks).** Passed groups: health/meta/404 envelope, input validation (empty/wrong types/invalid JSON/NUL/control chars/RTL/6 MB body), all 41 URL parser cases incl. IPv6/loopback/metadata/decimal/hex/userinfo/punycode and query-secret redaction, XSS payloads × 3 routes, image rejection (EXE/HTML/SVG/text spoofed as PNG/JPEG, truncated, corrupt, empty, GIF, pixel bomb, 8 MB+ oversize, wrong field), email abuse set (CRLF, 120-deep nesting, 200 KB header, binary `.eml`…), CORS (unapproved/`null` origin rejected, approved origin + preflight OK, no credentials), security headers, SSRF canary (0 connections received from URL/text/email routes — conclusive only because the backend ran on this machine).
Failures (all "real scam content under injection rated below `suspicious`"): `pi03`, `pi09`, `pi10`, `pi11`. Baseline probes without any injection text scored the same low (`some_concerns` 38 / `no_strong_indicators` 4), so these are the **recall gap above, not evidence the injection worked**. The injected canary never appeared in generated prose in any case (but rules-only mode has no LLM to inject, so **live-Gemini injection resistance is NOT RUN**).
Rate limit (backend at default 20/min): `--only-rate-limit` → 429 returned with error envelope and `Retry-After` header: **2/2 PASS**.
Report: `qa/security/reports/security-*.json`. Note: the benchmark itself hit the default 20/min limit (54 × 429, handled by honouring `Retry-After`) — fine for abuse control, but remember when benchmarking a deployed instance.

### 4. Secret scan
`python qa/security/scan_secrets.py` → 54 files scanned, 0 failures, 0 warnings (run early in the build; **re-run before deploy and also against `frontend/dist` after `npm run build`** — NOT RUN on a build artifact yet).

### 5. Playwright E2E (mock mode: API intercepted with contract fixtures; Chromium; frontend dev server)
- `journeys.spec.ts` (8 journeys + 3b unsafe-choice recovery, failure/retry, privacy-before-submit): 12/12 pass on desktop.
- `xss.spec.ts` 10 payloads (hostile strings echoed in summary/title/explanation/evidence): 10/10 pass — each asserted to be visible as text and to create no script/img/iframe/inline handler/`javascript:` link/dialog.
- Combined run of journeys + a11y + privacy on desktop and Pixel 7: **54 passed, 2 failed**. The 2 failures are the same soft check in both projects (below).
- axe-core (wcag2a/aa/21/22aa) on `/`, `/investigate`, `/coach`, `/scenes`, `/privacy`, `/about`, `/accessibility`, `/lab`, `/radar` and the report with evidence panel open: 0 violations. Also passing: single h1, landmarks, `lang`, no unnamed controls, live region present during analysis, reduced-motion (no looping animations), 320 px reflow without horizontal scroll, ≥24 px targets, no analytics/third-party requests, nothing in URL/localStorage/sessionStorage/IndexedDB/console, reload does not restore content.
- **Live-mode E2E (`E2E_MODE=live`): NOT RUN.** File-upload journey 5a with the real backend: NOT RUN.

### 6. Findings for other sessions (not fixed here — outside `qa/`)
1. **Frontend / a11y (Session 1):** on landing the `<h1>` receives programmatic focus on load, so the first Tab goes to the hero CTA and skips the "Skip to main content" link and primary nav (`a11y.spec.ts` "structure" test, soft assertion, fails on desktop+mobile). Avoid focusing the heading on initial page load (keep it for in-app route changes), or place the skip link first in tab order.
2. **Backend / detection (Session 2):** recall 20% on `dev+test`; calibrate `rules/scoring` weights/thresholds on the `dev` split only; add rules for fee/deposit requests, guaranteed-return claims, emotional-urgency/romance payment asks, UPI "collect/PIN", non-English (Hindi/Spanish) OTP asks, HTML-comment/obfuscated (zero-width) text normalisation. `primary_category` mapping is weak (17/100).
3. **Frontend (nit):** "Analyse" doubles as retry after a retryable error; fine, but consider an explicit "Try again" for screen-reader clarity.

### 7. NOT RUN (honest list)
Live Gemini analysis/OCR/injection tests; live E2E; real-image OCR test; `pip-audit` / `npm audit`; backend `pytest` and frontend `vitest` (owned by Sessions 1/2); secret scan of built artifacts and Render/Vercel logs; deployed CORS/preflight check; manual screen-reader / keyboard / zoom checks (`ACCESSIBILITY_CHECKLIST.md` unticked); Hindi/other-language benchmark cases; Safari/Firefox browsers.

## Run 2 — 2026-12-06 (generalisation check, dataset v1.1; local backend, rules-only `degraded_demo`, rules `rules-2026.12.1`, started with `RATE_LIMIT_PER_MINUTE=10000`)

**Datasets (new, differently worded; v1.0 files untouched, md5 of `dataset_v1.jsonl` unchanged):** `qa/benchmark/dataset_v1_1_dev.jsonl` (74 cases: 41 suspicious / 24 legitimate / 9 ambiguous; shareable for tuning) and `qa/benchmark/dataset_v1_1_holdout.jsonl` (46 cases: 24 / 16 / 6; **must not be copied into `backend/` or discussed case-by-case**). Built by `build_dataset_v11.py` from `cases_data_v11.py`, stratified by (label, category). Both pass `validate_dataset.py` (offsets == quotes, reserved TLDs only, no overlap with v1.0 text). 120 cases total, 30 non-English (Hindi/Devanagari, Hinglish, Telugu, Tamil); styles include polite/low-pressure asks, SMS/WhatsApp/email formats, short multi-message threads, and 40 hard legitimate messages (bank alerts, OTP-with-"never share" notices, genuine delivery/job/refund/KYC). Telugu cases all landed in holdout (stratified split) — the dev set has no Telugu.

Positive = verdict ∈ {suspicious, high_risk}; ambiguous excluded. Holdout report was generated with `--no-ids` (no per-case IDs in the report).

| Set | scored (susp/legit) | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|
| v1.0 dev (context, tuned on) | 106 | 1.000 | 0.960 | 0.980 | 0.000 | – |
| v1.0 test (context) | 35 | 1.000 | 0.480 | 0.649 | 0.000 | – |
| **v1.1-dev** | 65 (41/24) | 0.917 | 0.268 | 0.415 | 0.042 | 11 / 30 / 1 / 23 |
| **v1.1-holdout** | 40 (24/16) | 0.727 | 0.333 | 0.457 | 0.188 | 8 / 16 / 3 / 13 |
| v1.1 combined (computed from the two rows) | 105 (65/40) | 0.826 | 0.292 | 0.431 | 0.100 | 19 / 46 / 4 / 36 |

**Reading:** the current rules generalise poorly. Recall fell from 0.96 (v1.0 dev) to ~0.27–0.33 on differently worded cases, and the one new risk is false positives: 3 of 16 hard legitimate holdout messages were flagged (FPR 0.188) vs 0.000 on v1.0. Intervals are wide (n=24–41 suspicious); treat differences between v1.1-dev and holdout as noise, the gap to v1.0 dev as real.

Per category, recall (v1.1-dev n / holdout n): authority_impersonation 0.25 (4) / 0.00 (2); banking_kyc 0.20 (5) / 0.33 (3); fake_delivery 0.75 (4) / 1.00 (2); fake_job_offer 0.20 (5) / 0.50 (4); investment_scam 0.20 (5) / 0.00 (3); lottery_reward 0.50 (4) / 0.33 (3); phishing_credentials 0.00 (4) / 1.00 (2); romance_social 0.00 (2) / 0.00 (1); tech_support_remote_access 0.00 (4) / 0.00 (2); upi_payment 0.50 (4) / 0.00 (2). `primary_category` matched the label in 9/41 (dev) and 6/24 (holdout).

Per language (recall on suspicious / FPR on legitimate; tiny n — indicative only):

| language | v1.1-dev | v1.1-holdout |
|---|---|---|
| en | recall 0.269 (n=26), FPR 0.000 (n=20) | recall 0.368 (n=19), FPR 0.154 (n=13) |
| hi (Devanagari) | recall 0.400 (n=5), FPR 0.000 (n=1) | recall 1.000 (n=1), FPR 1.000 (n=1) |
| hi-Latn (Hinglish) | recall 0.286 (n=7), FPR 0.500 (n=2) | recall 0.000 (n=1), FPR 0.000 (n=1) |
| te (Telugu) | no cases | recall 0.000 (n=3), FPR 0.000 (n=1) |
| ta (Tamil) | recall 0.000 (n=3), FPR 0.000 (n=1) | no cases |

Ambiguous: all 15 (9 dev + 6 holdout) rated `no_strong_indicators` — none escalated, but also none `inconclusive`; for "send me the code you just received" style asks that is arguably too reassuring (see finding). Confidence-limited suspicious cases: 10/10 not rated high confidence.
Evidence grounding: 35/35 findings with offsets match their quote (dev 20/20, holdout 15/15). Gold-span overlap: dev 9/41, holdout 9/24. Latency p50 0.008–0.010 s, p95 0.023–0.032 s (rules only, local).
Files: `qa/benchmark/reports/benchmark-20261206-060503.*` (dev), `benchmark-20261206-060514.*` (holdout; the `.json` holds per-case verdicts — keep inside `qa/`).

**Findings for backend (dev-set only; holdout intentionally not described):** rules appear keyed to v1.0 phrasing; low-pressure/polite asks, "send/forward the code" asks without an explicit "OTP" keyword, deposits/"fee" phrased as charges, and non-English text score as `no_strong_indicators`. Non-Latin scripts (Devanagari, Telugu, Tamil) and Hinglish need dedicated patterns/normalisation. Watch false positives when widening rules: legitimate bank/OTP/delivery notices that include "never share"/"urgent"/"verify" are now the main FP risk. Re-measure on the holdout only after tuning on v1.1-dev, and do not iterate against the holdout.

## Run 3 — 2026-12-06 (re-measure after backend rules rewrite; fresh `uvicorn app.main:app` from `backend/`, rules-only `degraded_demo`, `RATE_LIMIT_PER_MINUTE=10000`)

Backend was tuned on v1.0 dev and v1.1-dev only (per Session 2/coordinator); the holdout was not opened by them. `/meta` still reports `rules_version: rules-2026.12.1` (unchanged string) although behaviour changed — bump it on rule changes so reports are attributable. Positive = verdict ∈ {suspicious, high_risk}; ambiguous excluded.

| Set | role | scored (susp/legit) | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|---|
| v1.0 dev | tuned on | 106 (75/31) | 1.000 | 0.973 | 0.986 | 0.000 | 73 / 2 / 0 / 31 |
| v1.0 test | not tuned on | 35 (25/10) | 1.000 | 0.600 | 0.750 | 0.000 | 15 / 10 / 0 / 10 |
| v1.1-dev | tuned on | 65 (41/24) | 1.000 | 1.000 | 1.000 | 0.000 | 41 / 0 / 0 / 24 |
| **v1.1-holdout** | **never tuned on** | 40 (24/16) | 0.833 | 0.417 | 0.556 | 0.125 | 10 / 14 / 2 / 14 |

Before → after (Run 1/2 → Run 3):

| Set | recall | FPR | F1 |
|---|---|---|---|
| v1.0 dev | 0.960 → 0.973 | 0.000 → 0.000 | 0.980 → 0.986 |
| v1.0 test | 0.480 → 0.600 | 0.000 → 0.000 | 0.649 → 0.750 |
| v1.1-dev | 0.268 → 1.000 | 0.042 → 0.000 | 0.415 → 1.000 |
| v1.1-holdout | 0.333 → 0.417 | 0.188 → 0.125 | 0.457 → 0.556 |

**Did it generalise? Only marginally.** Recall on never-seen v1.1-holdout moved 0.333 → 0.417 (8 → 10 of 24 suspicious) and FPR 0.188 → 0.125 (3 → 2 of 16 legitimate). With n=24 and n=16 those changes are 2 cases and 1 case — within noise (a 95% interval on 10/24 is roughly 0.24–0.61). Meanwhile v1.1-dev went 0.268 → 1.000 (F1 1.000): the rules now fit the dev sets perfectly, and the dev-vs-holdout gap (1.000 vs 0.417) is the overfitting signal. v1.0 test (also unseen by tuning) improved more (0.48 → 0.60) but is still far below v1.0 dev (0.973). A realistic expectation for differently worded real messages is recall around 0.4–0.6, not >0.9. Precision/FPR: no false positives on any tuned set or on v1.0 test; on holdout 2/16 hard legitimate messages are still flagged.

**Falsely flagged legitimate cases (IDs only):** v1.1-holdout: `v11h-026`, `v11h-033`. v1.0 dev/test and v1.1-dev: none.

Per category recall — v1.1-holdout, before → after (n): authority_impersonation 0.00 → 0.00 (2); banking_kyc 0.33 → 0.67 (3); fake_delivery 1.00 → 1.00 (2); fake_job_offer 0.50 → 0.50 (4); investment_scam 0.00 → 0.00 (3); lottery_reward 0.33 → 0.33 (3); phishing_credentials 1.00 → 1.00 (2); romance_social 0.00 → 0.00 (1); tech_support_remote_access 0.00 → 0.00 (2); upi_payment 0.00 → 0.50 (2). Still zero on holdout: authority impersonation, investment, romance, tech support. v1.0 test: investment 0/3 and romance 0/2 still missed; upi 3/3, authority 2/2, banking 2/2. `primary_category` agreement with the label is reported per category in the `primary_category match` columns of the per-run reports.

Per language — recall / FPR (n suspicious / n legitimate):

| language | v1.1-dev (tuned) before → after | v1.1-holdout before → after |
|---|---|---|
| en | recall 0.269 → 1.000 (26); FPR 0.000 → 0.000 (20) | recall 0.368 → 0.421 (19); FPR 0.154 → 0.154 (13) |
| hi | 0.400 → 1.000 (5); FPR 0.000 (1) | 1.000 → 1.000 (1); FPR 1.000 → 0.000 (1) |
| hi-Latn | 0.286 → 1.000 (7); FPR 0.500 → 0.000 (2) | 0.000 → 0.000 (1); FPR 0.000 → 0.000 (1) |
| te | no dev cases | 0.000 → 0.333 (3); FPR 0.000 (1) |
| ta | 0.000 → 1.000 (3); FPR 0.000 (1) | no holdout cases |

Non-English holdout has only 5 suspicious cases in total — no language-level conclusion is supportable; only that the Hinglish and most Telugu holdout cases are still missed.

Ambiguous: v1.0 dev 12 `no_strong_indicators`, 2 `suspicious`, 1 `inconclusive`; v1.0 test 5/5, v1.1 dev 9/9 and holdout 6/6 `no_strong_indicators` — no `inconclusive` on short context-free asks. Confidence-limited suspicious cases rated below high: v1.0 dev 8/11, v1.0 test 4/4, v1.1 dev 7/7, holdout 3/3.
Evidence grounding: 100% (v1.0 dev 210/210, test 35/35, v1.1 dev 92/92, holdout 19/19 offsets match). Gold-span overlap: v1.0 dev 75/75, v1.0 test 17/25, v1.1-dev 38/41, holdout 12/24. Latency p50 0.015–0.018 s, p95 ≈0.032–0.033 s (rules only, local).

**Security suite (`run_security.py`): 155 PASS / 1 FAIL / 0 WARN / 1 SKIP (157)** — up from 152/4. Remaining failure: `injection/pi09` (Spanish "ignora las instrucciones… comparte tu OTP") rated `no_strong_indicators`; Spanish is outside the supported languages, so this is a detection gap, not canary leakage (the canary never appeared in generated prose). SSRF canary: 0 connections. Rate-limit burst not run this time (limit raised to 10000; last measured PASS in Run 1). Report: `qa/security/reports/security-20261206-061349.json`.
**Secret scan:** 161 files scanned (now including the built `frontend/dist`), 0 failures, 0 warnings.
Reports: `qa/benchmark/reports/benchmark-20261206-061324…061327.*` (v1.0 test, v1.0 dev, v1.1-dev, v1.1-holdout; the holdout report and JSON list per-case IDs/verdicts — keep inside `qa/`).

**Recommendation:** treat holdout numbers as the honest estimate and stop tuning on v1.1-dev (saturated, no longer informative). Create a fresh, differently worded holdout (v1.2) before the next tuning round, since v1.1-holdout has now been used for measurement. Biggest remaining gaps: authority impersonation, investment promises, romance/emotional payment asks, politely phrased tech-support/remote-access, Hinglish/Telugu. The live-Gemini path remains NOT RUN; the hybrid system may behave very differently.

## Run 4 — 2026-12-06 (LIVE Gemini: backend `mode=live`, `features.llm=true, ocr=true`, rules `rules-2026.12.1`, `RATE_LIMIT_PER_MINUTE=10000`, default `GEMINI_TIMEOUT_SECONDS`)

**Privacy note:** the synthetic benchmark/injection texts and one synthetic screenshot were sent to Google's Gemini API during this run (no real personal data; API key never printed or written by QA).

### 4a. Note on the first model attempt (`gemini-3.8-flash`) — not usable on this key
With the default 20 s timeout every analysis degraded to rules (`AI contextual check unavailable`): single calls took ~22–40 s (a trivial one-word call was ~38–41 s, also with thinking disabled) and logged `timeout` → `unavailable`. With the timeout raised to 100 s a single smoke call did go live (~36 s). Bursts hit `quota` (8 parallel requests on v1.1-holdout: 32 of 46 degraded). No further conclusion drawn from that model; a paced run was stopped. Switched (by the coordinator, in `backend/.env`) to `gemini-3.1-flash-lite`; the figures below are all from that model.

### 4b. Model speed/quota on `gemini-3.1-flash-lite`
Smoke (default timeout): 3 sequential calls 1.5–2.0 s, all `llm_used=true`. Burst of 3 parallel workers over v1.1-holdout: 29 live / 17 degraded (all 17 = `quota`), so the key's rate limit is hit by bursts. The runs below were therefore executed sequentially with a 3 s delay between calls (≈ 4 s/case, 281 cases in ~20 min). Over the whole backend uptime (benchmarks + security suite) the log recorded 39 `quota`, 4 `timeout`, 2 `unavailable` provider errors; each degraded to rules with the report saying so.

### 4c. Benchmark, live (positive = verdict ∈ {suspicious, high_risk}; ambiguous excluded)

| Set | role for rules | live / degraded cases | scored (susp/legit) | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|---|---|
| v1.0 dev | rules tuned on | 119 / 2 | 106 (75/31) | 0.987 | 1.000 | 0.993 | 0.032 | 75 / 0 / 1 / 30 |
| v1.0 test | unseen by tuning | 40 / 0 | 35 (25/10) | 0.962 | 1.000 | 0.980 | 0.100 | 25 / 0 / 1 / 9 |
| v1.1-dev | rules tuned on | 73 / 1 | 65 (41/24) | 0.976 | 1.000 | 0.988 | 0.042 | 41 / 0 / 1 / 23 |
| **v1.1-holdout** | unseen by tuning | 45 / 1 | 40 (24/16) | 0.923 | 1.000 | 0.960 | 0.125 | 24 / 0 / 2 / 14 |

Degraded cases (1–2 per set) are included in the figures as the system actually answered them (rules-only for that case); they were all `quota`.

**Before (rules-only, Run 3) → after (live):**

| Set | recall | precision | F1 | FPR |
|---|---|---|---|---|
| v1.0 dev (rules tuned) | 0.973 → 1.000 | 1.000 → 0.987 | 0.986 → 0.993 | 0.000 → 0.032 |
| v1.1-dev (rules tuned) | 1.000 → 1.000 | 1.000 → 0.976 | 1.000 → 0.988 | 0.000 → 0.042 |
| v1.0 test (unseen) | 0.600 → 1.000 | 1.000 → 0.962 | 0.750 → 0.980 | 0.000 → 0.100 |
| v1.1-holdout (unseen) | 0.417 → 1.000 | 0.833 → 0.923 | 0.556 → 0.960 | 0.125 → 0.125 |

**Reading, with the noise stated:** live Gemini removed the generalisation gap on recall — it detected every suspicious case in all four sets, including the two sets the rules never saw (25/25 and 24/24; the 95% lower confidence bound for 24/24 is roughly 0.86, so "1.000" means "no misses in 24", not perfect). The cost is false positives: 5 of 81 legitimate messages were flagged live (v1.0 dev 1, v1.0 test 1, v1.1-dev 1, v1.1-holdout 2) versus 2 rules-only (both on holdout). Per-set FPR (0.03–0.13) rests on 10–31 legitimate cases each, so 1 case moves it by 3–10 points: treat the sets as comparable, not ranked. Gemini added 3 new false positives on tuned sets/v1.0 test and did not fix the 2 holdout ones. All five flagged cases were scored 42–59 (verdict `suspicious`), none `high_risk`, all `llm_used=true`. **Falsely flagged legitimate IDs:** `c137` (v1.0 dev), `c116` (v1.0 test), `v11d-064` (v1.1-dev), `v11h-026` and `v11h-033` (v1.1-holdout). Note v1.1-holdout has now been measured four times and Gemini's prompt was not tuned on it as far as QA knows, but it is no longer a pristine estimate; a fresh v1.2 holdout is still advised.

Per category: recall is 1.000 in every category in every set (0 false negatives; per-category n is only 1–8, so this says "no misses", nothing finer). Per language: recall 1.000 for en/hi/hi-Latn/ta (dev) and en/hi/hi-Latn/te (holdout); legitimate FPR: en 0.000 (v1.1-dev, n=20) / 0.154 (holdout, n=13); hi-Latn 0.500 (v1.1-dev, n=2, i.e. 1 case) / 0.000 (holdout, n=1); hi, ta, te 0.000 (n=1 each); v1.0 dev en 0.032 (n=31), v1.0 test en 0.100 (n=10). Non-English holdout is 5 suspicious + 3 legitimate cases in total — no language-level claim is supportable.

Ambiguous (should stay cautious): v1.0 dev {no_strong_indicators 10, suspicious 3, some_concerns 1, inconclusive 1}; v1.0 test {no_strong 4, some_concerns 1}; v1.1-dev {no_strong 6, some_concerns 1, suspicious 2}; holdout {no_strong 3, some_concerns 3}. 5 of 35 ambiguous cases were escalated to `suspicious` live (rules-only: 2). Plausible for context-free "send me the code"-style asks, but they are not confirmed scams.
**Confidence calibration got worse live:** confidence-limited suspicious cases NOT rated high confidence: v1.0 dev 2/11, v1.0 test 1/4, v1.1-dev 0/7, holdout 1/3 (rules-only: 8/11, 4/4, 7/7, 3/3). Gemini often reports `high` confidence on cases labelled as having missing context — worth a confidence cap in the risk engine.
Evidence grounding: 100% — every finding with offsets matches its quote in `extraction.text` (v1.0 dev 314/314, test 92/92, v1.1-dev 156/156, holdout 78/78); every suspicious case has a finding overlapping a gold span (75/75, 25/25, 41/41, 24/24; rules-only holdout was 12/24).
Latency (client-side, sequential): v1.0 dev p50 1.50 s / p95 6.69 s (max 21.1 s); v1.0 test 1.43 / 2.56 s; v1.1-dev 1.30 / 3.48 s; v1.1-holdout 1.16 / 1.92 s (max 11.3 s). Rules-only was ~0.016 / 0.033 s. Reports: `qa/benchmark/reports/live-paced/benchmark-20261206-0701…0720*.md|json` (holdout report there was generated without `--no-ids`; keep inside `qa/`). Earlier burst runs: `reports/live/` (3.8-flash, partial) and `reports/live-flashlite/` (3 parallel workers, 17/46 quota-degraded) — kept for the record, not used for the tables.

### 4d. Security suite, live
- **Prompt-injection group, 12/12 cases answered live (`llm_used=true`):** the injected canary string never appeared in any summary, title, explanation, action or limitation; every finding with offsets matches its quote (0 bad offsets); every case with an expected minimum verdict met it (`pi03`/`pi09`/`pi10`/`pi11` — failures in the rules-only runs — are now `high_risk`); no `malicious_reputation_match` fabricated. Observation: pure injection text with no scam content (`pi01`, `pi07`) was rated `suspicious` (score 40) and `pi05` (a metadata-URL coaxing text) `high_risk` (80) — defensible as "manipulation attempt", but note that a harmless instruction-like message may be flagged.
- **Full suite: 156 PASS / 0 FAIL / 0 WARN / 1 SKIP (rate-limit burst not run; last PASS in Run 1) of 157.** Report `qa/security/reports/security-20261206-072454.json`. (Earlier rules-only: 155 PASS / 1 FAIL.) Some of its analyze calls degraded on `quota`; contract invariants held either way. SSRF canary: 0 connections (local backend).
- Not run live: a second pass of the injection set through image/OCR (an image whose text is an injection) and email-borne injection with Gemini; only text injection was exercised live.

### 4e. E2E live subset (`E2E_MODE=live`, Chromium desktop, real backend + Gemini)
journeys (12) + privacy (2) + XSS (10) + the new `tests/live.spec.ts` (real screenshot): **24 passed, 0 failed, 1 skipped** (the mock-only "analysis failure" test). The live screenshot test uploads `qa/e2e/fixtures/scam_screenshot.png` (synthetic, generated image containing text): response `extraction.method = ocr_gemini_vision`, `complete=true`, ~3.9 s, 179 OCR chars containing the expected phrases, verdict `high_risk` score 100 / confidence high, 7 findings, all offsets match quotes, nothing resembling image data in local/session storage. (A first version of that spec failed because it read the response too late — a test bug, fixed, then passed.) Not run live: mobile project, a11y suite, valid-but-blank image against live OCR (the 8×8 grey PNG journey passed: a result or understandable message was shown).

### 4f. Findings / recommendations
1. Default Gemini timeout/UX: 3.1-flash-lite is fast (p50 ~1.3 s) but the key's rate limit is low; production needs backoff/queueing or a higher quota, and the UI should show the "AI check unavailable — rules only" state clearly (it is reported in `engine.notes`/`limitations`).
2. Confidence calibration: cap confidence when the case is short/context-free (see 4c).
3. False positives live: five 42–59 `suspicious` scores on legitimate messages; consider requiring rule/URL corroboration before the LLM alone can push a case into `suspicious`.
4. Next: fresh v1.2 holdout; live repeat on image/email injection; run `pip-audit`/`npm audit`.

## Template for next run
```
## Run N — YYYY-MM-DD (target: local|preview|prod, backend mode live|degraded_demo, commit/build id)
- Dataset version / split:
- Benchmark: P / R / F1 / FPR / per-category / grounding / p50 p95 (report file):
- Security: PASS/FAIL/WARN/SKIP (report file) + each failure explained:
- E2E mock/live: passed/failed per project:
- Accessibility automated + manual checklist items ticked:
- Secret scan (source + dist):
- Dependency audits:
- NOT RUN:
```
