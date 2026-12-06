# SCAMTRACE QA

Owner: Session 3. Everything here is runnable independently of the other sessions' code.

| Path | Purpose | Run |
|---|---|---|
| `benchmark/dataset_v1.jsonl` | 161 synthetic labelled cases (100 suspicious across 10 scam types, 41 legitimate, 20 ambiguous) with exact evidence offsets; `dev`/`test` split (every 4th case is `test`: do not tune on it) | `python benchmark/build_dataset.py` regenerates from `cases_data.py` |
| `benchmark/dataset_v1_1_dev.jsonl`, `dataset_v1_1_holdout.jsonl` | v1.1 generalisation set: 120 differently-worded cases (30 non-English: hi, hi-Latn, te, ta). **dev** is shareable for tuning; **holdout** must never be copied into `backend/` or described case-by-case. Built by `build_dataset_v11.py` | `python benchmark/build_dataset_v11.py` |
| `benchmark/dataset_v1_2_holdout.jsonl` | v1.2 **fresh holdout**: 100 cases (55 suspicious / 35 legitimate / 10 ambiguous; 20 non-English incl. bn, mr). Never measured; never copy into `backend/` or describe case-by-case. Built by `build_dataset_v12.py` | `python benchmark/build_dataset_v12.py` |
| `benchmark/dataset_v2_0_dev.jsonl`, `dataset_v2_0_holdout.jsonl` | **v2.0 multilingual set** (176 synthetic cases: en, hi Devanagari, kn Kannada script, hi-Latn Hinglish, kn+en and hi+en code-switched, plus a few ta/te/bn/mr; suspicious/legitimate/ambiguous per main language; gold evidence spans in code points). 70 dev (shareable for tuning) / 106 **holdout** (never copy into `backend/`, never describe case-by-case). Same schema as v1.2 plus language tags `kn`, `kn+en`, `hi+en`. Source: `cases_data_v20.py`; deterministic build | `python benchmark/build_dataset_v20.py` |
| `benchmark/validate_dataset_v20.py` | v2.0 validator: shared checks + script-vs-language-tag, NFC, no long digit runs, split ratio, per-language counts | `python benchmark/validate_dataset_v20.py` |
| `benchmark/validate_dataset.py` | schema, offsets == quotes, reserved-TLD-only URLs, no duplicate text | `python benchmark/validate_dataset.py` |
| `benchmark/run_benchmark.py` | P/R/F1, FPR, confusion matrix, per-category, grounding rate, p50/p95 latency vs live backend. v2.0: `--response-language`, `--input-language`, `--commit`; per-language table with sample size (n<20 = "too small to report"); records rules_version/commit/mode/provider/model/dataset version (+ `.meta.json`); detected-vs-gold language accuracy when the response has the v1.1 `language` block | `python benchmark/run_benchmark.py --base-url http://localhost:8000 --split test` or `--dataset benchmark/dataset_v2_0_dev.jsonl --split v2.0-dev --response-language hi` |
| `security/run_security.py` | ~155 adversarial/contract checks vs live backend (injection, URL/SSRF canary, uploads, email, XSS, CORS, limits) plus the v1.1 `i18n` group (invalid language codes, Unicode abuse, homographs, Indic-numeral masking, localised inert text, `/meta` keys; SKIP until backend advertises v1.1, `--assume-v11` forces) | `python security/run_security.py --base-url http://localhost:8000 [--include-rate-limit] [--only i18n] [--assume-v11]` |
| `security/scan_secrets.py` | static secret/`VITE_` hygiene scan (never prints values) | `python security/scan_secrets.py` |
| `security/TEST_MATRIX.md` | threat → check mapping, with honest gaps | – |
| `e2e/` | Playwright: 8 journeys, XSS, privacy, axe a11y; `tests/i18n.spec.ts` (locale, `lang`, storage, translation notice, mobile menu, 320px) is **pending integration** with the redesigned UI | `cd e2e && npm run install:browsers && npm run test:mock` (frontend on :5173) or `test:live` |
| `ci/ci.yml.draft` | draft GitHub Actions workflow (frontend, backend, secret scan + dist check, advisory dependency audit, manual mock Playwright); lead moves it to `.github/workflows/ci.yml`; no AI keys | - |
| `ACCESSIBILITY_CHECKLIST.md` | manual WCAG 2.2 AA checks (now incl. i18n section) | tick as performed |
| `REPORT.md` | log of what was **actually run** with real results | fill in per run |

Notes
- Dataset is synthetic and small: metrics are indicative, not a real-world accuracy claim.
- E2E selectors live in `e2e/fixtures/selectors.ts` (role/label based). Mock fixtures are in `e2e/fixtures/api.ts`.
- Benchmark/security scripts are stdlib-only (Python 3.12). E2E needs Node 22 + `npm install`.
