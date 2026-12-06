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
| 16 | Language parameter abuse (plan 6.2) | Unknown/invalid codes rejected, never silently ignored | `input_language`/`response_language` (13 hostile values incl. `xx`, path traversal, HTML, 2000-char, number, list, NUL, `auto` as response) on text/url/email/coach; legacy `language` on text/coach/family; multipart `input_language`/`response_language` on image and email; expect 422 `INVALID_INPUT` + envelope. `EN`, `en-US`, `""` are WARN-class (contract silent) | `run_security.py --only i18n` | Auto (SKIP until backend advertises v1.1) |
| 16b | Accept-Language header abuse | Header never selects the response language | garbage + 800-entry header: no 5xx, `language.response_language` stays `en` | `run_security.py` i18n | Auto |
| 17 | Long Unicode / combining marks | Bounded work, limit counts code points | ~20k combining marks, zalgo stack, Devanagari/Kannada near limit, over-limit combining text, 10k astral emoji, virama flood: 200 with valid offsets or clean 4xx, under 30 s | `run_security.py` i18n | Auto |
| 17b | Code-point offsets with astral/ZWJ prefix | `text[start:end] == quote` | emoji/ZWJ prefix before Kannada and Hindi scam text | `run_security.py` i18n | Auto |
| 18 | Zero-width and bidi | Cannot hide or reorder content | ZWSP/ZWNJ/ZWJ/BOM inside OTP, Devanagari, Kannada; U+202E and isolates in text; invisible/bidi chars in URL host/path must not survive into `url_assessment` display fields | `run_security.py` i18n | Auto |
| 19 | Mixed-script homograph hosts | Flagged, ASCII host exposed | Cyrillic a, Greek omicron, Cyrillic o, Devanagari/Latin mix, Kannada IDN, fullwidth Latin on reserved TLDs; `host_ascii` ASCII, punycode/lookalike indicator (WARN if not flagged) | `run_security.py` i18n | Auto |
| 20 | Indic-numeral PII masking | Mask first, then localise | `/family/summary` en/hi/kn with Devanagari and Kannada digit phone/OTP/account, spaced phone, e-mail, URL token; no 5+ digit run in any numeral script survives | `run_security.py` i18n | Auto |
| 21 | Localisation injection | Translations render as inert text | xss corpus x `response_language=hi` and `kn`: JSON content-type; generated prose (excluding quotes) contains no HTML tag or payload text; family output likewise. Browser side: `e2e/tests/xss.spec.ts` (re-run once per locale after integration) | `run_security.py` i18n + e2e | Auto |
| 22 | Legacy client compatibility | `language` alias still accepted, loses to `response_language` | `/analyze/text` with `language=hi` -> 200; with both fields -> `response_language` wins | `run_security.py` i18n | Auto |
| 23 | `/meta` advertisement | Language and provider disclosure keys exist | `language_details` shape/enums, legacy `languages` kept, `provider_status` enum, `privacy.provider_disclosure` key present and non-empty when `mode=live`, `report_language_mode` enum | `run_security.py` i18n | Auto |
| 24 | AI-translated fabricated quote (plan 6.2) | Quotes verbatim from source | every `user_text` evidence quote under `response_language` hi/kn must be a substring of the submitted text; offsets verified. Real-provider behaviour needs a live-key run | `run_security.py` i18n; live = manual | Auto (mock) + Manual (live) |
| 25 | Locale JSON malformed / key missing | Build fails or falls back, never shows raw keys | frontend Vitest (Session 1) + `e2e/tests/i18n.spec.ts` raw-key regex on hi/kn pages | e2e (pending) | Auto (pending) |
| 26 | Locale storage / stale content | Only the locale preference stored; switching mid-request safe | `e2e/tests/i18n.spec.ts`: keys == [`scamtrace.locale`], no submitted text in storage/URL, locale switch while pending | e2e (pending) | Auto (pending) |

## Known gaps (stated, not hidden)
- Canary SSRF check proves "no outbound connection to localhost canaries" only when backend runs on the same machine; on Render it is SKIP/inconclusive — use code review (row 4b).
- Real Gemini prompt-injection resistance cannot be proven by mocks; needs a live-key spot check and is probabilistic.
- OCR-embedded injection requires an image containing text; scripted images here contain none.
- No fuzzing of `google-genai`/Pillow internals; relies on size/pixel caps and library updates.
- Accessibility cannot be fully automated; see `qa/ACCESSIBILITY_CHECKLIST.md`.
- v1.1 checks SKIP (not PASS) while `/meta` lacks `language_details`; run with `--assume-v11` to force them once the backend is merged. The first full v1.1 run is NOT RUN yet.
- Real-provider behaviour for response language (model ignores language, writes a non-verbatim quote, ai_assisted vs partial classification) cannot be proven with mock/degraded mode; needs a live-key spot check.
- Hindi/Kannada/other-script rule coverage is only as good as the deterministic lexicon: a WARN on missing offsets for Indic scam text is a detection-quality signal, not a security failure.
- Indic masking test covers Devanagari and Kannada digits; Bengali, Tamil, Telugu digit sets are not exercised yet.
- Contract ambiguity: invalid-code strictness for upper-case (`EN`), region subtags (`en-US`) and empty string is unspecified; treated as WARN if accepted.
