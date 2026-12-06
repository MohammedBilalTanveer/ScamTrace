# SCAMTRACE Security and Privacy

Threat model, data handling and abuse controls. Every control listed here is implemented in the
code path named next to it; anything not implemented is listed under "Known gaps".

## 1. Data handling

| Data | Where it goes | Stored? |
|---|---|---|
| Submitted text, email, screenshot | Backend memory for the duration of the request | **Not stored by SCAMTRACE** (no database; `database_url` is reserved and unused) |
| Same content in **live mode** | Sent to the configured AI provider (Gemini or OpenAI) for contextual analysis / text extraction | Subject to that provider's terms; SCAMTRACE makes no claim about provider retention |
| URLs | Parsed as text only (`services/url_parser.py`); never fetched, DNS-resolved or socket-connected | No |
| URL reputation (optional, off by default) | 4-byte SHA-256 hash prefixes of canonical URL expressions sent to Google Safe Browsing v5 (`services/threat_intelligence.py`) | Short in-memory cache of the verdict only |
| Report | Returned to the browser; kept in React memory only (`InvestigationContext`) | No browser storage, never in URLs |
| UI language preference | `localStorage["scamtrace.locale"]` | Only this key |
| Logs | Route, method, status, latency, request ID (`core/middleware.py`) | No bodies, no submitted content, no model output |

Users are told before submitting: do not paste passwords, OTPs, full card numbers or other secrets,
and that live AI analysis sends the content to the configured provider.

## 2. Threats and controls

| Threat | Control | Code |
|---|---|---|
| SSRF via submitted links | URLs are never opened; parser only; no HTTP client is given user URLs | `services/url_parser.py` |
| Dangerous URL schemes / userinfo tricks | Scheme allow-list, `user@host` flagged/rejected, IDNA/punycode decoding, IP-literal detection | `services/url_parser.py` |
| Prompt injection (text, email, OCR) | Content passed as delimited untrusted data; strict JSON schema output; every quote verified verbatim against the source; unknown categories dropped; model cannot set score or confidence; LLM-only findings dampened | `services/llm_provider.py`, `evidence_validator.py`, `analysis_orchestrator.py` |
| Fabricated or translated evidence | Quotes must match `extraction.text[start:end]` exactly (Unicode code points); translation never touches source text | `services/evidence_validator.py` |
| XSS | React escaping; no `dangerouslySetInnerHTML`; i18n interpolation escaped; API CSP `default-src 'none'` | frontend, `core/middleware.py` |
| Malicious uploads | Content-type + magic-byte checks, pixel/side caps, decompression-bomb guard, fresh re-encode (drops EXIF/ICC/text) | `services/image_extractor.py` |
| Email bombs | Byte and character caps, bounded MIME walking, HTML stripped to text | `services/email_parser.py` |
| Oversized bodies | ASGI body-size cap before parsing (413) | `core/middleware.py` |
| Abuse / cost | In-memory per-IP sliding-window rate limit (429 + `Retry-After`); bounded LLM concurrency, timeouts and retries; provider circuit breaker | `core/rate_limit.py`, `core/config.py` |
| Cross-origin abuse | Exact-origin CORS allow-list, no credentials | `main.py` |
| Secret leakage | Keys only in backend env (`SecretStr`); never in `VITE_` vars; secret scan script | `core/config.py`, `qa/security/scan_secrets.py` |
| Information leaks in errors | Fixed error envelope with safe messages and request IDs only | `core/errors.py` |
| Clickjacking / sniffing | `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` | `core/middleware.py`, `frontend/vercel.json` |
| Language-parameter abuse | Language codes validated against enums; unknown → 422 | `schemas/` |
| PII in Family Relay | Regex masking (phones, emails, OTP-like codes, account/card/UPI-like IDs, URLs, ASCII and Indic digits) **before** composing share text; editable preview; best-effort, not a guarantee | `services/share_summary.py` |

## 3. Known gaps (honest)
- Rate limiting is per process and in memory; scaling out needs a shared store (e.g. Redis).
- Safe Browsing integration has not been verified against the live service.
- The OpenAI adapter is tested with mocks only.
- PII masking is pattern-based and cannot catch every format; users must review the preview.
- No formal penetration test or WCAG conformance audit has been performed.

## 4. Reporting
Security results are logged in `qa/REPORT.md` and `qa/security/reports/`; the threat → check map
is `qa/security/TEST_MATRIX.md`.
