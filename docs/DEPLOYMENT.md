# SCAMTRACE deployment guide

Topology: browser → **Vercel** (static Vite build from `frontend/`) → **Render** (FastAPI from `backend/`) → Gemini or OpenAI (server-side key, chosen by `LLM_PROVIDER`). No database; nothing submitted is stored by SCAMTRACE. In live mode the submitted text (or text extracted from a screenshot/email) is sent to the configured AI provider; the UI and `/api/v1/meta.privacy.provider_disclosure` say so before submission.

## 0. Prerequisites (manual, one time)
1. Create a GitHub repository and push this folder (see README "Git setup").
2. Choose the AI provider with `LLM_PROVIDER`: `gemini`, `openai` or `none`. Left empty, it uses Gemini if a Gemini key and model are set.
   - Gemini: create a key in Google AI Studio; set `GEMINI_API_KEY` and `GEMINI_MODEL` (measured with `gemini-3.1-flash-lite`). The free tier's quota is small and was exhausted during benchmarking; enable billing or use a fresh key before a demo.
   - OpenAI: create a key in the OpenAI platform; set `OPENAI_API_KEY` and `OPENAI_MODEL`. Pick a current low-cost model that supports structured outputs and image input from the OpenAI models page. Only mocked tests cover this path so far; run a smoke analysis and the benchmark before relying on it.
   - Keys go **only** into Render (or `backend/.env` locally). Never into Vercel, never a `VITE_` variable.
3. Neither model has a default in code. With no usable key and model the backend runs in labelled `degraded_demo` mode (rules only, no AI).

## 1. Render (backend) — deploy first
`backend/render.yaml` is a blueprint; or create a Web Service by hand:

| Setting | Value |
|---|---|
| Root directory | `backend` |
| Runtime | Python (`PYTHON_VERSION=3.12.5`) |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/health/ready` |

Environment variables (set in the Render dashboard; secrets are `sync: false` in the blueprint):

| Variable | Secret | Notes |
|---|---|---|
| `LLM_PROVIDER` | no | `gemini`, `openai` or `none`; empty infers Gemini when its key and model are set |
| `GEMINI_API_KEY` | yes | Gemini provider |
| `GEMINI_MODEL` | no | Gemini model id, e.g. `gemini-3.1-flash-lite` |
| `OPENAI_API_KEY` | yes | OpenAI provider |
| `OPENAI_MODEL` | no | OpenAI model id, your choice |
| `FRONTEND_ORIGINS` | no | exact comma-separated origins, e.g. `https://your-app.vercel.app`. No wildcards (the app refuses to start with one) |
| `APP_ENV` | no | `production` |
| `THREAT_INTEL_PROVIDER` | no | `none` until a reputation provider is configured and its terms checked |
| `GOOGLE_SAFE_BROWSING_API_KEY` | yes | only if the provider is enabled; Safe Browsing is documented for non-commercial use |
| `LLM_BREAKER_THRESHOLD` | no | consecutive provider failures before AI calls pause (default `3`) |
| `LLM_BREAKER_COOLDOWN_SECONDS` | no | pause length before one trial call (default `60`); state shown as `/api/v1/meta.provider_status` |
| `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE`, `LOG_LEVEL` | no | defaults in blueprint |

Notes: the free plan sleeps after inactivity, so the first request can take around a minute (mention it in the demo). The rate limiter is in-process memory, so limits are per instance and reset on restart. Render's filesystem is not durable; the app writes nothing.

Verify: `https://<service>.onrender.com/health/ready` returns ready, and `/api/v1/meta` shows `mode: "live"` and `features.llm_provider` naming the provider once its key and model are set (otherwise `degraded_demo`). Then run one analysis and check the report says the AI check ran.

## 2. Vercel (frontend)
| Setting | Value |
|---|---|
| Root directory | `frontend` |
| Framework preset | Vite |
| Build command | `npm run build` |
| Output directory | `dist` |
| Env `VITE_API_BASE_URL` | `https://<service>.onrender.com` (Production and Preview) |
| Env `VITE_USE_MOCKS` | leave unset or `false` — never `true` in production |

`frontend/vercel.json` already contains the SPA rewrite (needed for deep links such as `/report`) and basic security headers.

## 3. Wire CORS
After Vercel gives you the production URL, set `FRONTEND_ORIGINS` on Render to that exact origin (plus any preview origin you want to allow, listed explicitly) and redeploy the backend. A Vercel preview URL that is not listed will be rejected by design.

## 4. Post-deploy checks (plan §9.3 acceptance)
- [ ] `GET /health/ready` → `{"status":"ready",…}`.
- [ ] `GET /api/v1/meta`: `mode` is `live` (or `degraded_demo` if intended), `provider_status` is `ok`, `languages` = `["en","hi","kn"]`, `language_details` lists all 8 codes, `privacy.provider_disclosure` names the provider.
- [ ] Smoke analyses with `response_language` `en`, `hi` and `kn`: the `language` block shows the expected `rendered_language` and `translation_status` (`reviewed` / `unreviewed`).
- [ ] URL analysis of a `.example` link: the report appears, and Render logs show no outbound request to that host (the server never fetches submitted URLs).
- [ ] One screenshot analysis if provider quota permits (OCR needs the provider).
- [ ] Deep link refresh works (`/investigate`, `/report`, `/scenes/upfront-job-fee`, `/coach`, `/lab`, `/radar`, `/privacy`, `/about`, `/accessibility`).
- [ ] Language selector: switching to हिन्दी / ಕನ್ನಡ changes `<html lang>` and the interface; only `scamtrace.locale` appears in localStorage.
- [ ] Analyze a sample message end-to-end from the Vercel site; the report's engine mode matches `/api/v1/meta`.
- [ ] Browser devtools: no request goes anywhere except the Render API; no secret in the JS bundle (`python qa/security/scan_secrets.py` also against `frontend/dist`).
- [ ] CORS: an unlisted origin is rejected; preflight works for the listed one.
- [ ] Render logs contain request ids and routes only, no message text or URLs.
- [ ] Run `qa/benchmark/run_benchmark.py <render-url>` (the rate limit will throttle it; it honours `Retry-After`) and `qa/security/run_security.py`.
- [ ] Rotate the Gemini key if it was ever pasted into chat, a commit or a screenshot.

- [ ] Record the deployed commit SHA and the results above in `qa/REPORT.md`.

Preview deployments: Vercel preview origins are rejected by CORS unless listed explicitly in `FRONTEND_ORIGINS` (no wildcards by design). Cold start: on Render's free plan the first request after idling can take about a minute.

Status (2026-12-06): configuration verified in the repository; **live Vercel/Render checks above were NOT RUN from the development container** (no dashboard access). Run them after each deploy.

## 5. Rollback
Vercel and Render both keep previous deployments; promote or redeploy the last good one from each dashboard.

## Troubleshooting: "We could not reach the analysis service yet"
The Investigate page shows this when `GET /health/live` or `GET /api/v1/meta` fails. While the backend is
slow to answer (a sleeping free Render service), every page shows a wake-up card with the real progress
(server up → settings loaded → ready); users can collapse it and keep browsing, and it closes itself
once the server answers. Retries continue for about 4 minutes, then the card offers "Try again".

Fixed on 2026-12-06: before then the frontend rejected every real `/meta` response (it expected only
booleans in `features`, but `features.llm_provider` is a string), so this notice appeared even with a
healthy backend. Redeploy the frontend to get the fix. If the notice still stays:
1. Open `https://<service>.onrender.com/health/live` directly. A free Render service sleeps after
   15 minutes idle and needs about a minute to wake; if it never answers, check the Render logs. An
   invalid setting (for example `LLM_PROVIDER` not `gemini`, `openai` or empty) stops the app starting.
2. In the browser DevTools Network tab, check the `meta` request URL. If it is `http://localhost:8000`,
   `VITE_API_BASE_URL` is missing in Vercel. Set it and **redeploy** (Vite bakes it in at build time).
3. If the console shows a CORS error, `FRONTEND_ORIGINS` on Render must include
   `https://scam-trace-pi.vercel.app` exactly (scheme included). Preview URLs need to be listed too.
