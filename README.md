# SCAMTRACE

*Don't just detect scams. Outsmart them.* An investigation-style scam analysis and training tool (PromptWars x Sphoorthy).

| Part | Path | Stack |
|---|---|---|
| Frontend | `frontend/` | React, Vite, TypeScript |
| Backend | `backend/` | Python 3.12, FastAPI |
| QA, benchmark, security checks | `qa/` | pytest/Playwright/Python scripts |
| Contract and plans | `docs/` | `API_CONTRACT.md`, implementation plan, `DEPLOYMENT.md` |

## Run locally
Backend (PowerShell):
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # optional: add GEMINI_API_KEY and GEMINI_MODEL
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```
Frontend:
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev   # http://localhost:5173
```
Without a Gemini key the backend runs in a clearly labelled `degraded_demo` mode (rules only).

## Checks
```powershell
cd backend; .\.venv\Scripts\python.exe -m ruff check .; .\.venv\Scripts\python.exe -m pytest
cd frontend; npm run lint; npm run typecheck; npm test; npm run build
```
Benchmark, security suite and E2E: see `qa/README.md`; results log in `qa/REPORT.md`.

## Git setup
```powershell
git init -b main
git add .
git status   # confirm no .env files are staged
git commit -m "Initial SCAMTRACE implementation"
```

## Status and honesty notes
- Detection is hybrid: deterministic rules, an optional AI check, optional URL reputation. The AI check goes through a provider-neutral interface with two adapters, Gemini and OpenAI, chosen by `LLM_PROVIDER` (`gemini`, `openai` or `none`; empty infers Gemini when its key and model are set). **All measured results used Gemini. The OpenAI adapter has only been tested with mocks: no live OpenAI call or benchmark has been made.** The risk score is an indicator score, not a probability.
- Rules-only recall on never-tuned synthetic held-out cases was about 0.42. Live Gemini (`gemini-3.1-flash-lite`) first reached recall 1.00 but flagged 5 of 81 legitimate messages (Run 4). After the confidence cap and dampening of LLM-only findings, recall on the two unseen sets fell to 0.88 with 3 of 81 legitimate flagged (Run 5). On a fresh 100-case holdout (v1.2) the rebalanced engine scored precision 0.945, recall 0.945 (52/55) and false-positive rate 0.086 (3/35), with 9 of 100 cases answered without AI. Run 6 is partial: Gemini's free-tier quota ran out partway, so the two dev sets and the live prompt-injection group were not measured live (v1.0 test recall 0.920 and v1.1 holdout recall 0.875 were re-measured). See `qa/REPORT.md`. Benchmarks are small and synthetic; they are not a real-world accuracy claim.
- Full feature guide: `docs/FEATURES.md`.
- Deployment steps: `docs/DEPLOYMENT.md`.
