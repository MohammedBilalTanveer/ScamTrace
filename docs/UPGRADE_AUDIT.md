# SCAMTRACE Upgrade Audit (Wave 0)

Source of truth for the upgrade: `SCAMTRACE_REPO_UPGRADE_PLAN.md` (repo root).

> Historical baseline of the first (multilingual) upgrade. The current audit is [`FINAL_UPGRADE_AUDIT.md`](FINAL_UPGRADE_AUDIT.md).
Audit date: 2026-12-06. Auditor: Session 0 (lead/integrator).

## 1. Repository state at audit

| Item | Value |
|---|---|
| Branch | `main-7bxem8` (tracks `origin/main-7bxem8`; `origin/main` also exists) |
| Commit | `a94b2f154384db340f2c6838042aa9fb4a4fe47b` ("Rework layout, add OpenAI provider and calibrate detection") |
| Uncommitted changes | none (clean tree), apart from the plan file copied to the root for this upgrade |
| Ignored | `.env*` (except `.env.example`), `node_modules/`, `.venv/`, `dist/`, caches, Playwright output |
| CI | **none** (`.github/` does not exist) |
| Environment | Linux cloud container, Python 3.13 (Render pins 3.12), Node with npm; no AI provider key available |

## 2. Baseline checks (run in this container, before any change)

| Check | Command | Result |
|---|---|---|
| Backend lint | `ruff check .` | All checks passed |
| Backend tests | `pytest -q` | **303 passed** (3.9 s) |
| Frontend lint | `npm run lint` | clean |
| Frontend typecheck | `npm run typecheck` | clean |
| Frontend unit | `npm test` | **29 passed** (5 files) |
| Frontend build | `npm run build` | success; main chunk `index` 249 kB (77 kB gzip) |
| Playwright E2E / axe | `qa/e2e` | NOT RUN at baseline (run post-integration) |
| Security suite | `qa/security/run_security.py` | NOT RUN at baseline (run post-integration) |
| Live provider | – | NOT RUN: no Gemini/OpenAI key in this environment |

## 3. What exists (feature → owning files)

*Snapshot at audit time (pre-upgrade baseline); see §9 for the outcome.*

| Feature | Backend | Frontend |
|---|---|---|
| Text/URL/email/image analysis | `api/v1/analyze.py`, `services/analysis_orchestrator.py`, `analysis_inputs.py`, `email_parser.py`, `image_extractor.py`, `url_parser.py` | `pages/InvestigatePage.tsx`, `features/analysis/InvestigationForm.tsx`, `InvestigationContext.tsx` (in-memory only) |
| Deterministic rules | `rules/signals.py`, `signals_intent.py`, `topics.py`, `brands.py`, `taxonomy.py` (`RULES_VERSION = rules-2026.12.1`) | – |
| Risk score / confidence | `services/risk_engine.py`, `rules/scoring.py` (server-side, confidence capped) | `components/ui/RiskGauge.tsx` |
| AI provider abstraction | `services/llm_provider.py`, `gemini_analyzer.py`, `openai_analyzer.py`, `core/container.py` | – |
| Evidence validation (code-point offsets) | `services/evidence_validator.py` | `features/scam-decoder/DecoderLens.tsx` (`Array.from`) |
| Scam DNA | `services/scam_dna_builder.py` | `features/scam-dna/ScamTimeline.tsx` |
| Report wording | `services/report_text.py` (English only) | `pages/ReportPage.tsx`, `lib/labels.ts` (English only) |
| Safety Coach | `services/safety_advisor.py`, `data/coach/situations.json`, `data/regional_resources/resources.json` | `features/safety-coach/SafetyCoach.tsx`, `data/coach.ts` (offline copy) |
| Family Relay | `services/share_summary.py` (en + hi templates, masking) | `features/family-relay/FamilyRelay.tsx`, `lib/privacy.ts` |
| ScamScene | `data/scenarios/*.json`, `api/v1/content.py` (unused by UI) | `pages/ScenePages.tsx`, `features/scam-scene/*`, `data/scenarios/*.json` |
| Awareness Lab | – | `pages/LearnPages.tsx`, `data/lab.ts` |
| Scam Radar | `data/scam_patterns/patterns.json` (8 patterns, unused by UI) | `data/patterns.ts` (bundled patterns) |
| Security controls | `core/middleware.py` (headers, request IDs), `core/rate_limit.py`, `core/errors.py`, CORS in `main.py` | `lib/validators.ts`, Zod in `types/api.ts` |
| Deploy | `backend/render.yaml` | `frontend/vercel.json` (SPA rewrite + headers) |

Frontend state: React context (`InvestigationProvider`) + local component state; no global store. CSS: plain token system, `styles/tokens.css` imported by a single 2,346-line `styles/global.css`. Routes: `/`, `/investigate`, `/report`, `/scenes`, `/scenes/:id`, `/coach`, `/lab`, `/radar`, `/about`, `/privacy`, `/accessibility`, `*` (all non-home routes lazy-loaded).

## 4. What is incomplete / inconsistent (verified)

1. **Multilingual is shallow.** `Language` enum = `en, hi, te, ta, bn, mr` (no `kn`, no `hi-Latn`). `TextRequest.language` is accepted and **ignored**. Report text, labels, Coach plans, ScamScene, Lab and Radar are English only. Coach request is hard-coded `language: 'en', region: 'IN'`. Family Relay has en + hi templates; other languages silently fall back to English with a note. `/meta.languages` lists only Relay languages. `<html lang>` fixed to `en`. No i18n library.
2. **Rule coverage:** English strongest; Hinglish and Devanagari Hindi present; limited Tamil/Telugu; **zero Kannada patterns**.
3. **Privacy copy is misleading in live mode.** Home: "What you submit is not stored"; meta notice: "analysed in memory and is not stored. Nothing is saved". Neither discloses that live mode sends text/OCR input to the configured AI provider.
4. **Two content sources.** Frontend bundles its own scenarios/patterns (Radar: 7 entries in `data/patterns.ts` vs 8 in backend JSON); backend content endpoints are not called by the UI.
5. **No provider circuit breaker.** Run 6 hit quota; repeated failures keep calling the provider until the per-call timeout.
6. **UI:** long marketing home with full-width gradient bands; static phone mockup and report preview; no interactive sample path; language selector absent from navigation.
7. **No CI workflow.** E2E/axe results predate the latest redesign. Manual a11y checklist incomplete.
8. README is a setup guide, not a project showcase; no `docs/I18N.md`, no `docs/SECURITY.md`.

## 5. Broken
No failing checks at baseline. No broken routes found during source review.

## 6. Implementation sequence (adopted)

| Wave | Work | Owner |
|---|---|---|
| 0 | This audit; additive language contract v1.1 (`docs/API_CONTRACT.md` §8) | Session 0 |
| 1–2 (parallel, isolated worktrees) | Backend: language registry/detection, v1.1 schemas, en/hi/kn report catalogs, Kannada rules + negation, AI response language, Coach/Relay localisation, circuit breaker, meta | Session 2 (`backend/**`) |
| | Frontend: i18n foundation (i18next), language selector, `<html lang>`, design refresh (home/investigate/report/learning pages), privacy disclosure, Zod v1.1 | Session 1 (`frontend/**` except `src/data/locales/**`) |
| | Learning-content translation: hi/kn ScamScene, Lab, Radar, Coach offline data | Session 1b (`frontend/src/data/locales/**` only) |
| | QA: multilingual dataset v2.0, language/Unicode security cases, E2E spec updates | Session 3 (`qa/**`) |
| 3 | Merge, contract drift check, full unit suites, mock E2E, axe | Session 0 |
| 4 | Fix findings; CI workflow; README + docs (`I18N.md`, `SECURITY.md`, FEATURES, DEPLOYMENT); QA report | Session 0 |

## 7. Contract changes requiring approval
All additive; listed in `docs/API_CONTRACT.md` §8 (v1.1) and **approved by Session 0** on 2026-12-06 before parallel work began. No existing field, enum value or default behaviour is removed.

## 8. Honesty constraints carried into the upgrade
- Hindi and Kannada catalogs in this upgrade are drafted by AI agents. They are **not native-speaker reviewed**, so they ship with `translation_status: "unreviewed"` and a visible notice. Only English (source) is `reviewed`.
- Tamil, Telugu, Bengali, Marathi and Hinglish are accepted as codes but report/coach text falls back to English with `translation_status: "fallback"` unless a catalog is added.
- Deployment to Vercel/Render cannot be performed from this container; configs are verified, live checks are listed as NOT RUN.

## 9. Outcome (end of upgrade, 2026-12-06)

| Gap (§4) | Status |
|---|---|
| 1. Shallow multilingual | **Done for en/hi/kn**: i18next UI, v1.1 API (input/report language, `language` block, `translation_status`), localized report/Coach/Relay/learning content. hi/kn are AI-drafted and labelled `unreviewed`; ta/te/bn/mr/hi-Latn use the labelled English fallback |
| 2. Rule coverage | Kannada signals and per-language negation guards added; Hindi/Hinglish guards strengthened (`rules-2026.12.3`). Rules-only recall on the multilingual holdout is 0.52 (Run 7) |
| 3. Privacy copy | Fixed everywhere ("Not stored by SCAMTRACE" plus a provider disclosure shown before submit and in `/meta`) |
| 4. Two content sources | Decided: the frontend bundles localized learning content and is the source of truth for the UI; backend content endpoints stay English for API compatibility (contract §8.7) |
| 5. No circuit breaker | Added (`LLM_BREAKER_*`, `/meta.provider_status`) |
| 6. UI | Redesigned (sticky header, interactive fictional hero preview, workspace, report navigator, mobile drawer) |
| 7. CI / stale E2E | `.github/workflows/ci.yml` added (not yet executed on GitHub); E2E and axe re-run on the redesign (Run 7) |
| 8. Docs | README rewritten; `I18N.md`, `SECURITY.md` added; FEATURES and DEPLOYMENT updated |

Still open: native-speaker review of hi/kn; live AI benchmark of v2.0; OpenAI live smoke test; manual screen-reader/forced-colors/400 % zoom checks; Vercel/Render redeploy and live checks; a bundle-size reduction (initial JS went from 77 kB to 113 kB gzip).
