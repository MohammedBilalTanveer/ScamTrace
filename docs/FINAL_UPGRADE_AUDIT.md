# SCAMTRACE Final Upgrade Audit (Wave 0)

Scope document: `SCAMTRACE_FINAL_UPGRADE_ROADMAP.md` (repo root). Audit date: 2026-12-06.
Auditor: Session 0 (lead/integrator). The earlier upgrade's audit (`docs/UPGRADE_AUDIT.md`) is a historical
baseline and is not edited except to point here.

## 1. Repository and environment

| Item | Value |
|---|---|
| Location | Cloud container checkout `/home/user/ScamTrace` (the user's Desktop folder "promptwars x sphoorthy" is a separate local copy of the same GitHub repository; it receives this work through git) |
| Remote | `github.com/MohammedBilalTanveer/ScamTrace` |
| Branch | `main-7bxem8` |
| Baseline commit | `c4f582c` ("Add backend wake-up card and fix /meta parsing of features.llm_provider") |
| Worktree | clean apart from the roadmap file copied to the root |
| Toolchain | Python 3.13.18 locally (Render and CI pin 3.12), Node 22.23.5, Chromium 1243 via `PW_CHROMIUM_PATH` |
| Provider keys | **none** in this environment (no Gemini/OpenAI/Safe Browsing key) |
| Network | Vercel, Render, platform.openai.com, ai.google.dev and openai.com are **blocked** from this container (proxy 403 / DNS failure) |

## 2. Deployed vs repository

The live site (`scam-trace-pi.vercel.app`) could not be fetched from here. The user's screenshot of
`/investigate` (2026-12-06) shows the old email tip "For emails, headers help us see who really sent it",
which was replaced before `c4f582c`, so **production is behind the repository**. It also showed "We could not
reach the analysis service yet". Root cause found and fixed in `c4f582c`: the frontend rejected every real
`/meta` response (`features.llm_provider` is a string, the schema expected booleans). Production needs a
redeploy of both services (Wave 5, user action).

## 3. Baseline checks (run on `c4f582c`, before any Wave 1 change)

| Check | Command | Result |
|---|---|---|
| Backend lint | `cd backend && ruff check .` | All checks passed |
| Backend tests | `pytest -q` | **528 passed** |
| Frontend lint / typecheck | `npm run lint && npm run typecheck` | clean |
| Frontend unit | `npx vitest run` | **82 passed** (10 files) |
| Frontend build | `npm run build` | OK, initial JS 364.7 kB (114.4 kB gzip) |
| E2E + axe, mock | `E2E_MODE=mock npx playwright test` (backend stopped, to catch leaks) | **94 passed, 2 skipped** (both live-only) |
| E2E, real backend rules-only | `E2E_MODE=live npx playwright test` | **81 passed, 15 skipped** (mock-only interception tests; OCR needs a provider) |
| Security suite | `python qa/security/run_security.py --base-url http://localhost:8000 --assume-v11` | **347 PASS, 1 FAIL, 0 WARN, 1 SKIP** — FAIL `injection/pi09` (Spanish injection + OTP request, rules-only: Spanish is outside rule coverage); SKIP rate-limit burst (opt-in) |
| Secret scan | `python qa/security/scan_secrets.py` (after build, includes `dist`) | 0 failures, 0 warnings (1074 files) |
| pip-audit | `pip-audit -r backend/requirements.txt` | No known vulnerabilities |
| npm audit (production deps) | `npm audit --omit=dev` | 3 advisories: `react-router` <7.18.3 (high: ReDoS in `matchPath`; moderate: open redirect via backslash/tab in `<Link>`/`redirect()`, SSR hydration constructor injection), `zod` <4.6.6 (high: memory exhaustion on oversized constrained collections) |
| npm audit (all) | `npm audit` | adds dev-only `tinypool` (critical), `esbuild`/`vite` dev server (moderate), `@vitest/mocker` (moderate) |
| Live AI, OpenAI live, Safe Browsing live, transcription live | – | **NOT RUN**: no keys |
| Vercel/Render live checks | – | **NOT RUN**: hosts blocked from this container |
| CI on GitHub | – | **NOT RUN / unverified**: the workflow exists; no run was observed from here |
| Manual a11y (NVDA, VoiceOver, TalkBack, 400 % zoom, forced colours) | – | **NOT RUN**: needs a person and devices |

npm advisory reachability (reviewed, not dismissed): routes are static and no user input reaches `<Link>`,
`navigate()` or `matchPath`; no SSR. Zod parses backend responses only (bounded by our own API). Severity is
low in context, but `react-router` 6 → 7 and dev-tool upgrades are scheduled in Wave 4; `zod` 3 → 4 is a
breaking migration of every schema and is assessed there, not done blindly.

## 4. Roadmap §1.2 gaps re-checked against the code

| Gap | Verified state at baseline |
|---|---|
| Voice (P0) | Absent: no recording, `/transcribe`, or read-aloud anywhere in `frontend/src` or `backend/app` |
| Rules-only recall 0.520 (P0) | Confirmed in `qa/REPORT.md` Run 7; dev set `qa/benchmark/dataset_v2_0_dev.jsonl` exists for tuning |
| Live AI on v2.0, OpenAI live (P0) | Not run (no key); OpenAI adapter mock-tested only |
| hi/kn unreviewed (P0) | Confirmed `unreviewed` in registry and UI banner; no reviewer available here |
| ta/te/bn/mr/hi-Latn catalogs (P1) | Accepted codes; English fallback (`translation_status: fallback`), no interface/learning catalogs |
| Manual a11y checklist (P1) | `qa/ACCESSIBILITY_CHECKLIST.md` manual sections incomplete |
| Deployed E2E (P1) | Not done; production is behind (§2) |
| Safe Browsing live (P1) | Not verified |
| Per-process limiter/breaker (P1) | Confirmed; documented |
| Doc drift (P1) | README/FEATURES/I18N consistent with code as of Run 7; this upgrade must keep them in step |
| Scenario/Radar duplication (P2) | Decided in the previous upgrade (contract §8.7): frontend bundles are authoritative for the UI; backend endpoints stay English for API compatibility. Kept; to be restated in docs |
| p95 19.3 s live (P2) | Historical Run 6; cannot re-measure live without a key; rules-only latency is measurable |
| Browser coverage (P2) | Chromium only in E2E |

Additional finding: `/meta` schema mismatch (fixed in `c4f582c`, regression-tested).

## 5. Provider facts for voice (evidence and gaps)

Verified from the installed official `openai` Python SDK 3.65.0 (generated from OpenAI's OpenAPI spec):
`client.audio.transcriptions.create`; file formats flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm; optional
ISO-639-1 `language`; models `gpt-transcribe`, `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`,
`gpt-4o-mini-transcribe-2025-12-15`, `whisper-1`, `gpt-4o-transcribe-diarize` (all but `gpt-transcribe`
carry an announced shutdown date of 2027-02-26); `gpt-4o-*` support only `response_format: json`;
`verbose_json` (with `language`, `duration`) is documented for other models.

Gemini: the installed `google-genai` SDK supports inline audio parts in `generate_content`; supported MIME
types, length limits and transcription quality could not be read from the official docs here.

**UNVERIFIED** (docs blocked): prices per minute, maximum file size, per-language quality for
hi/kn/ta/te/bn/mr, Gemini audio limits, and whether the user's keys have access to any of these models.
Consequence: model ids stay configuration-only (no default in code), voice is **off unless
`TRANSCRIBE_PROVIDER` is set**, and voice is not marked "ready" for any language until a real smoke test runs.

## 6. Frozen contracts

`docs/API_CONTRACT.md` §9 (v1.2 voice): `POST /api/v1/transcribe`, `input_source: voice_transcript`
provenance on `/analyze/text`, `/meta` voice fields and backend settings. Frontend Zod types and
`api.transcribe` already implement it (`frontend/src/types/api.ts`, `frontend/src/lib/api-client.ts`).
Only Session 0 changes shared contracts.

## 7. Workstreams and exact file ownership

Each agent works in its own git worktree. Anything not listed is read-only for that agent.

| Session | Owns (may edit) | Must not touch |
|---|---|---|
| 1 Frontend Product UI | `frontend/src/styles/**`, `frontend/src/pages/**`, `frontend/src/components/**`, `frontend/src/features/{analysis,scam-decoder,scam-dna,safety-coach,family-relay,scam-scene}/**` (incl. `InvestigationForm.tsx` in Wave 1 only), `frontend/src/data/{lab,patterns}.ts` + their `locales/{hi,kn}` copies, `frontend/src/i18n/resources/{en,hi,kn}/{common,home,investigate,report,coach,practice,legal}.json`, related `*.test.tsx`, `qa/e2e/tests/{journeys,a11y,i18n}.spec.ts` selector fixes | `types/api.ts`, `lib/api-client.ts`, `features/voice/**`, backend, docs |
| 2 Backend Detection | `backend/app/rules/**`, `backend/app/services/rule_engine.py`, `backend/tests/test_rules*.py`, new dev cases under `qa/benchmark/dev/` | scoring weights/caps without a written proposal; any `*holdout*` file or `cases_data_v30.py`; schemas; frontend |
| 3 Voice Backend | new `backend/app/services/transcription/**`, `backend/app/api/v1/transcribe.py`, `backend/app/schemas/transcription.py`; additive edits to `core/config.py`, `core/container.py`, `api/v1/router.py`, `api/v1/content.py` + `schemas/analysis.py` (meta fields and `input_source` only, per §9), `services/analysis_orchestrator.py` (provenance only), `core/rate_limit.py` (separate bucket), `backend/.env.example`, `backend/render.yaml`, new `backend/tests/test_transcri*.py` | rules, localisation, frontend |
| 4 Voice Frontend | new `frontend/src/features/voice/**`, new `frontend/src/i18n/resources/{en,hi,kn}/voice.json`, namespace registration in `frontend/src/i18n/{index,config}.ts`/`i18next.d.ts` | `InvestigationForm.tsx`, report pages, shared CSS (use a module-local `voice.css` imported by the feature), `types/api.ts`, `lib/api-client.ts` |
| 5 QA & Security | new `qa/benchmark/cases_data_v30.py`, `dataset_v3_0_holdout.jsonl`, `build_dataset_v30.py`; `qa/security/**` (audio + transcribe cases against §9); `qa/ACCESSIBILITY_CHECKLIST.md`; new `qa/VOICE_TEST_PLAN.md` | application source, existing datasets/reports, README/docs |
| 0 Lead | contracts, integration of voice into Investigate/Report, `/meta` disclosures in UI, new-locale catalogs (after UI keys settle), README and `docs/**`, `qa/REPORT.md`, dependency upgrades, release decision | – |

Holdout isolation: Session 5 writes the fresh v3.0 holdout in its own worktree; Session 2 never sees it
(separate worktree, merged only after Session 2 finishes) and tunes on `dataset_v2_0_dev.jsonl` plus new dev
cases only. The v2.0 holdout stays frozen and is reported as historical.

## 8. Integration risks

1. `InvestigationForm.tsx` and i18n JSON files: Session 1 edits them in Wave 1; voice integration happens
   after Session 1 merges (lead).
2. `schemas/analysis.py` / `content.py`: Session 3 adds fields; Session 2 does not touch schemas.
3. New-locale catalogs must be generated after Session 1's key changes merge, or they go stale.
4. Bundle growth (voice + more locales): voice must be lazy-loaded with the Voice tab; new locales are lazy chunks.
5. Rate-limit middleware shared by text and audio: the transcription bucket must not change text limits.
6. E2E fixtures: `mockApi` must serve `/transcribe` for voice tests in mock mode.
