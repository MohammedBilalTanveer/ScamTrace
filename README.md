# SCAMTRACE

**Don't just detect scams. Outsmart them.**

SCAMTRACE is a scam-investigation and digital-safety tool for everyday users in India. Paste a suspicious
message, link, email or screenshot. It highlights the exact evidence, rebuilds the scammer's playbook,
tells you what to do next, and lets you practise on fictional cases. It works in English, Hindi and
Kannada. Built for PromptWars × Sphoorthy.

- Repository: https://github.com/MohammedBilalTanveer/ScamTrace
- Live frontend: https://scam-trace-pi.vercel.app/ (deployed from an earlier commit; redeploy to get this
  version, see [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md))

![SCAMTRACE home: hero with an interactive fictional investigation preview](docs/screenshots/home-desktop.png)

| Report (rules-only demo mode) | Mobile | ScamScene in Kannada |
|---|---|---|
| ![Report](docs/screenshots/report-desktop.png) | ![Mobile home](docs/screenshots/home-mobile.png) | ![Kannada ScamScene](docs/screenshots/scamscene-kannada.png) |

## Why it's different
- **Evidence first.** Every finding points to the exact words in the original message. The backend checks
  that each quote matches the text at its Unicode code-point offsets. Quotes made up by the AI are dropped.
- **Honest scoring.** The 0–100 risk score is an indicator, not a probability. Confidence is a separate
  value computed on the server. "No strong indicators" is never shown as "safe".
- **Multilingual.** Interface language, input language and report language are separate settings.
  English, Hindi and Kannada cover the interface, reports, Safety Coach, Family Relay and learning content.
  The Hindi and Kannada text is AI-drafted and labelled **unreviewed** until a native speaker checks it.
- **Private by design.** Nothing you submit is stored by SCAMTRACE. Links are analysed as text and never
  opened by the server. The interface says before you submit that live AI analysis sends your content to
  the configured AI provider.
- **Teaches, not just flags.** Scam DNA timeline, Safety Coach recovery plans, ScamScene fictional cases,
  Awareness Lab and a curated scam-pattern library.

## Demo flow (2 minutes)
1. Home → **Try a sample case**: a fictional report opens instantly. No network or AI call is made.
2. **Investigate something suspicious** → paste a message → choose Input language (Auto) and Report
   language (e.g. ಕನ್ನಡ) → Analyse.
3. Report: verdict and "What to do now", Decoder Lens evidence highlights, Scam DNA, language and
   translation notices, engine mode (live AI or rules-only).
4. Safety Coach ("I shared an OTP") → prioritised plan; region is chosen separately from language.
5. Family Relay → masked, editable warning to share with family.
6. Switch the header language to हिन्दी or ಕನ್ನಡ and open ScamScene or Awareness Lab.

If the AI provider quota is unavailable, the backend runs in clearly labelled **rules-only demo mode**.
All flows above still work.

## Features
| Area | What it does |
|---|---|
| Investigate | Text, link, email (.eml/.txt) and screenshot input; client and server validation; cancel/retry; input and report language selectors |
| Report | Verdict, indicator score and separate confidence; live/rules-only/AI-used state; priority action; section navigator |
| Scam Decoder Lens | Highlights verified evidence in the original text; previous/next keyboard controls; lists findings that can't be highlighted |
| Scam DNA | Lure → trust building → pressure → requested action → impact, each linked to findings and marked supported or inferred |
| Safety Coach | 9 situations, "Do this first", steps, don'ts, what evidence to keep; verified India resources only (by region) |
| Family Safety Relay | Masks personal data before writing the warning (phones, emails, OTP-like codes incl. Indian-script digits, UPI/account/ID patterns, links); editable preview, copy/share/download |
| ScamScene / Awareness Lab / Scam Radar | Fictional cases with clues, choices and debrief; low-pressure quiz; curated scam-pattern library (not live threat data) |

Full behaviour and limits: [`docs/FEATURES.md`](docs/FEATURES.md).

## Architecture
```mermaid
flowchart LR
  U[Browser<br/>React + Vite + i18next] -->|HTTPS JSON / multipart| A[FastAPI on Render]
  A --> N[Validate + normalise<br/>email/image extraction]
  N --> L[Language detection<br/>script + lexicon]
  L --> R[Deterministic rules<br/>en/hi/kn + negation guards]
  R --> P{AI provider<br/>Gemini or OpenAI<br/>optional, circuit breaker}
  R --> T[URL reputation<br/>optional hash prefixes]
  P --> V[Quote + offset verification]
  T --> V
  V --> S[Risk score + confidence<br/>server-side]
  S --> D[Scam DNA + actions<br/>localised catalogs]
  D --> U
```
Submitted URLs are never fetched. The AI call is made from the server only; provider keys live only in
Render environment variables.

## Tech stack
React 18, TypeScript (strict), Vite, Zod, i18next · Python 3.12, FastAPI, Pydantic v2, Pillow,
google-genai / openai SDKs · Vitest, Testing Library, pytest, Ruff, Playwright + axe-core · Vercel + Render.

## Language support
| Code | Interface | Report / Coach / Relay | Learning content | Rule-based detection |
|---|---|---|---|---|
| en | ✓ reviewed | ✓ reviewed | ✓ | strong |
| hi | ✓ unreviewed | ✓ unreviewed | ✓ unreviewed | basic |
| kn | ✓ unreviewed | ✓ unreviewed | ✓ unreviewed | basic |
| ta, te, hi-Latn | – | English fallback (labelled) | – | basic |
| bn, mr | – | English fallback (labelled) | – | none |

Details, review process and how to add a language: [`docs/I18N.md`](docs/I18N.md).

## Privacy and security
- Not stored by SCAMTRACE: no database, no accounts, no analytics. Browser storage holds only the
  interface-language preference (`scamtrace.locale`).
- In live mode the submitted text, or text extracted from a screenshot or email, is sent to the configured
  AI provider (Gemini or OpenAI). The optional link-reputation check sends only hash prefixes.
- Do not submit passwords, OTPs or card details.
- Controls: strict schemas, size limits, upload magic-byte checks and re-encoding, URL parsing with no
  fetching, prompt-injection defences and quote verification, exact-origin CORS, rate limiting, security
  headers, content-free logs and errors.

Threat model and known gaps: [`docs/SECURITY.md`](docs/SECURITY.md).

## Run locally
Backend (Unix shell):
```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # optional: LLM_PROVIDER + GEMINI_* or OPENAI_*
uvicorn app.main:app --port 8000
```
Backend (Windows PowerShell):
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```
Frontend (both):
```bash
cd frontend
npm ci
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
npm run dev                   # http://localhost:5173
```

### Environment variables
| Variable | Where | Secret | Purpose |
|---|---|---|---|
| `LLM_PROVIDER` | backend | no | `gemini`, `openai` or `none` |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` | backend | **yes** | provider key (Render only) |
| `GEMINI_MODEL` / `OPENAI_MODEL` | backend | no | model id (no default in code) |
| `LLM_BREAKER_THRESHOLD`, `LLM_BREAKER_COOLDOWN_SECONDS` | backend | no | provider circuit breaker (3 failures, 60 s) |
| `FRONTEND_ORIGINS` | backend | no | exact CORS origins |
| `THREAT_INTEL_PROVIDER`, `GOOGLE_SAFE_BROWSING_API_KEY` | backend | key is secret | optional link reputation (off by default) |
| `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE`, `MAX_TEXT_CHARS`, `MAX_UPLOAD_BYTES` | backend | no | abuse limits |
| `VITE_API_BASE_URL` | frontend | no | backend URL |
| `VITE_USE_MOCKS` | frontend | no | dev-only mock API; never `true` in production |

Never put a secret in a `VITE_` variable: those are bundled into public JavaScript.

## API summary
`GET /health/live`, `GET /health/ready`, `GET /api/v1/meta`, `POST /api/v1/analyze/{text,url,email,image}`,
`POST /api/v1/coach/plan`, `POST /api/v1/family/summary`, plus `/scenarios*` and `/radar/patterns`.
Analysis requests accept `input_language` (`auto` or a code) and `response_language`. Contract:
[`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) (v1.1).

## Testing (measured 2026-12-06, see [`qa/REPORT.md`](qa/REPORT.md) Run 7)
| Suite | Command | Result |
|---|---|---|
| Backend lint + unit/integration | `cd backend && ruff check . && pytest -q` | clean · 528 passed |
| Frontend | `cd frontend && npm run lint && npm run typecheck && npm test && npm run build` | clean · 66 passed · build OK |
| E2E + axe (mock API) | `cd qa/e2e && E2E_MODE=mock npx playwright test` | 90 passed, 1 skipped (desktop + mobile) |
| E2E (real backend, rules-only) | `E2E_MODE=live npx playwright test` | 80 passed; screenshot OCR skipped (needs AI provider) |
| Security suite | `python qa/security/run_security.py --base-url http://localhost:8000 --assume-v11` | 347 pass, 1 fail (Spanish injection + OTP in rules-only mode: outside rule coverage), language checks all pass |
| Benchmark, rules only | `python qa/benchmark/run_benchmark.py …` | multilingual v2.0 holdout: precision 0.93, recall 0.52, false-positive rate 0.05 |

Caveats: the benchmarks are small, synthetic and AI-written, so they are not a real-world accuracy claim.
Per-language samples are too small to report. **Live AI on the v2.0 dataset, a live OpenAI smoke test,
Safe Browsing against the live service, a manual screen-reader pass and live Vercel/Render checks were
NOT RUN.** Earlier live-Gemini results (Runs 4–6, precision/recall about 0.945 on the v1.2 holdout) are
recorded in the QA report, dated. CI runs the unit suites, the build, the secret scan and an advisory
dependency audit: [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

## Known limitations
- Hindi and Kannada translations are AI-drafted and await native-speaker review. ta/te/bn/mr/hi-Latn
  reports fall back to English.
- Rule-based detection without AI misses about half of unseen scams. Live AI improves recall but depends
  on provider quota.
- In-memory rate limiting and circuit breaker are per process.
- PII masking is pattern-based. Always review the Relay preview before sharing.
- The initial JS bundle is about 113 kB gzip (it grew with i18n and the interactive home preview).

## Documentation
[`docs/FEATURES.md`](docs/FEATURES.md) · [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) ·
[`docs/I18N.md`](docs/I18N.md) · [`docs/SECURITY.md`](docs/SECURITY.md) ·
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/UPGRADE_AUDIT.md`](docs/UPGRADE_AUDIT.md) ·
[`qa/README.md`](qa/README.md)

Built for the PromptWars × Sphoorthy hackathon. No licence has been chosen yet.
