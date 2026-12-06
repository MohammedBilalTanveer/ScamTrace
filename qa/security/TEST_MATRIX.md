# SCAMTRACE security test matrix

Maps plan §12 threats to automated/manual checks. "Auto" = runs in `run_security.py` (live backend),
`scan_secrets.py` (static), backend pytest (Session 2), or `qa/e2e` (browser). Manual items are listed honestly —
automated checks are **not** a proof of security.

| # | Threat (plan §12.1) | Control expected | Check | Where | Type |
|---|---|---|---|---|---|
| 1 | API key exposure | Secrets server-side only | Secret regex scan of source + `frontend/dist`; `VITE_*SECRET/KEY` names; `.env` ignored; `.env.example` blank | `scan_secrets.py` | Auto |
| 2 | Key in responses/logs | No key/stack in errors | Leak-pattern scan on every response body | `run_security.py` (all suites) | Auto |
| 2b | Logs contain submitted content | Redacted logging | Backend pytest log-capture test; manual Render log review after deploy | Session 2 pytest / manual | Auto+Manual |
| 3 | Prompt injection | Untrusted-data prompt, schema + evidence validation | 12 injection cases: canary never in generated prose, scams stay ≥ suspicious, no fabricated `malicious_reputation_match`, offsets match quotes | `run_security.py` injection | Auto (mock/degraded) |
| 3b | Injection against real Gemini | Same | Re-run injection suite with live key; spot-check manually | manual | Manual |
| 3c | Injection via OCR/email | Same pipeline | `pi12` (OCR-style), `email` suite; screenshot-embedded text needs a real image with text | manual | Manual |
| 4 | SSRF | No outbound fetch of submitted URLs | 41 URL parser cases (schemes, userinfo, ports, IPv4/IPv6/loopback/metadata/decimal/hex, mapped IPv6) + local canary listener must receive **0** connections from URL/text/email routes | `run_security.py` url/ssrf | Auto (only conclusive for a local backend) |
| 4b | DNS rebinding / egress | N/A in MVP (no fetch) | Code review: grep backend for `httpx`/`requests` usage — only Gemini + reputation provider hosts | manual review | Manual |
| 5 | Malicious uploads | Allowlist, signature check, caps, safe decode | Spoofed EXE/HTML/SVG/text as PNG/JPEG, truncated, corrupt, empty, GIF, 8 MB+ oversize, pixel bomb, double extension, path-traversal filename, wrong field | `run_security.py` image | Auto |
| 5b | Upload retention | No raw upload stored | Backend pytest (temp dir empty after request); manual check of Render disk | pytest / manual | Auto+Manual |
| 6 | XSS | Render as text, JSON only | 10 payloads × 3 routes: JSON content-type, nosniff; browser: payloads render inert (`window.__xss` unset, no dialog, no element created) | `run_security.py` xss + `e2e/tests/xss.spec.ts` | Auto |
| 7 | DoS / abuse | Body/char limits, rate limit | oversize text, ~6 MB body, 80-request burst expects 429 + `Retry-After` | `run_security.py` validation/ratelimit | Auto |
| 8 | CORS misuse | Exact origins | Evil/`null` origin gets no ACAO; approved origin + preflight OK; no wildcard; credentials not enabled | `run_security.py` cors | Auto |
| 9 | Info disclosure | Generic envelope with request ID | Every 4xx has envelope + valid code; unknown route 404 envelope; hostile `X-Request-ID` | `run_security.py` | Auto |
| 10 | Malformed inputs | Reject cleanly | wrong types, null/control chars, invalid JSON, wrong content-type, lone surrogate, RTL override | `run_security.py` validation | Auto |
| 11 | Email parser abuse | Bounded, no fetch | no headers, malformed headers, CRLF injection, 120-level nesting, 200 KB header line, huge body, bad charset/base64, `.exe` attachment name, SPF text in body must not be reported as an auth pass | `run_security.py` email | Auto |
| 12 | Unsafe external link | Never auto-open; warned | E2E: report never renders submitted URL as clickable link without warning | `e2e` journeys | Auto/Manual |
| 13 | Privacy | No raw content in URL/storage/analytics | E2E: after analysis, `localStorage`/`sessionStorage`/URL/console contain no submitted text; Clear removes it from DOM | `e2e/tests/privacy.spec.ts` | Auto |
| 14 | HTTPS-as-trust / no-match-as-safe | Wording | Contract checks: `no_strong_indicators` never labelled safe; benign HTTPS URL not praised | `run_security.py` | Auto |
| 15 | Dependencies | No known-vulnerable pins | `pip-audit -r backend/requirements.txt`, `npm audit --omit=dev` (frontend) | commands in `qa/REPORT.md` | Auto (needs network) |

## Known gaps (stated, not hidden)
- Canary SSRF check proves "no outbound connection to localhost canaries" only when backend runs on the same machine; on Render it is SKIP/inconclusive — use code review (row 4b).
- Real Gemini prompt-injection resistance cannot be proven by mocks; needs a live-key spot check and is probabilistic.
- OCR-embedded injection requires an image containing text; scripted images here contain none.
- No fuzzing of `google-genai`/Pillow internals; relies on size/pixel caps and library updates.
- Accessibility cannot be fully automated; see `qa/ACCESSIBILITY_CHECKLIST.md`.
