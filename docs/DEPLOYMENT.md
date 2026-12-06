# SCAMTRACE deployment guide

Topology: browser → **Vercel** (static Vite build from `frontend/`) → **Render** (FastAPI from `backend/`) → Gemini (server-side key). No database; the MVP is stateless and stores no submitted content.

## 0. Prerequisites (manual, one time)
1. Create a GitHub repository and push this folder (see README "Git setup").
2. Create a Gemini API key in Google AI Studio. It goes **only** into Render (or `backend/.env` locally). Never into Vercel, never a `VITE_` variable.
3. Decide the Gemini model id (`GEMINI_MODEL`). The code has no default; with no key or model the backend runs in labelled `degraded_demo` mode (rules only, no AI).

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
| `GEMINI_API_KEY` | yes | enables live analysis |
| `GEMINI_MODEL` | no | model id, your choice |
| `FRONTEND_ORIGINS` | no | exact comma-separated origins, e.g. `https://your-app.vercel.app`. No wildcards (the app refuses to start with one) |
| `APP_ENV` | no | `production` |
| `THREAT_INTEL_PROVIDER` | no | `none` until a reputation provider is configured and its terms checked |
| `GOOGLE_SAFE_BROWSING_API_KEY` | yes | only if the provider is enabled; Safe Browsing is documented for non-commercial use |
| `RATE_LIMIT_ENABLED`, `LOG_LEVEL` | no | defaults in blueprint |

Notes: the free plan sleeps after inactivity, so the first request can take around a minute (mention it in the demo). The rate limiter is in-process memory, so limits are per instance and reset on restart. Render's filesystem is not durable; the app writes nothing.

Verify: `https://<service>.onrender.com/health/ready` returns ready, and `/api/v1/meta` shows `mode: "live"` once the key and model are set (otherwise `degraded_demo`).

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

## 4. Post-deploy checks
- [ ] Deep link refresh works (`/investigate`, `/lab`).
- [ ] Analyze a sample message end-to-end from the Vercel site; the report's engine mode matches `/api/v1/meta`.
- [ ] Browser devtools: no request goes anywhere except the Render API; no secret in the JS bundle (`python qa/security/scan_secrets.py` also against `frontend/dist`).
- [ ] CORS: an unlisted origin is rejected; preflight works for the listed one.
- [ ] Render logs contain request ids and routes only, no message text or URLs.
- [ ] Run `qa/benchmark/run_benchmark.py <render-url>` (the rate limit will throttle it; it honours `Retry-After`) and `qa/security/run_security.py`.
- [ ] Rotate the Gemini key if it was ever pasted into chat, a commit or a screenshot.

## 5. Rollback
Vercel and Render both keep previous deployments; promote or redeploy the last good one from each dashboard.
