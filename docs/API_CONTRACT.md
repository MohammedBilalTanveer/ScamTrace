# SCAMTRACE API Contract v1 (FROZEN by Session 0)

Source of truth for Pydantic schemas (backend) and TypeScript types (frontend).
Changes require coordinator approval; report gaps instead of editing silently.
Product/engineering blueprint: `SCAMTRACE_IMPLEMENTATION_PLAN.md` (user's Downloads folder; §8–§11 govern behaviour).

## 1. Conventions
- Base path `/api/v1`. JSON UTF-8, `snake_case` keys, enums are lowercase `snake_case` strings.
- Timestamps: ISO-8601 with timezone (UTC `Z`).
- Every response carries header `X-Request-ID`. Errors use the envelope below.
- Offsets (`start`,`end`) are **Unicode code point** indices into `extraction.text` (the exact text analysed), half-open `[start,end)`. Frontend must index by code points (`Array.from(text)`), not UTF-16 units.
- No raw submitted content is persisted or logged.

## 2. Error envelope (all non-2xx)
```json
{ "error": { "code": "INVALID_INPUT", "message": "safe text", "request_id": "req_…", "retryable": false } }
```
Codes: `INVALID_INPUT`, `INPUT_TOO_LARGE`, `UNSUPPORTED_MEDIA_TYPE`, `INVALID_URL`, `RATE_LIMITED` (429, `Retry-After`), `PROVIDER_UNAVAILABLE`, `TIMEOUT`, `NOT_FOUND`, `INTERNAL_ERROR`. 422 validation errors are mapped to `INVALID_INPUT`.

## 3. Enums
- `AnalysisStatus`: `completed | partial | inconclusive`
- `Verdict`: `high_risk | suspicious | some_concerns | no_strong_indicators | inconclusive`
- `RiskLabel` (display): "High risk" | "Suspicious" | "Some concerns" | "No strong indicators detected" | "Inconclusive". Bands (configurable): 0–19, 20–39, 40–69, 70–100.
- `Confidence`: `low | medium | high`; `Severity`: `low | medium | high | critical`
- `Category` (taxonomy): `urgency_pressure, fear_or_threat, authority_impersonation, brand_impersonation, scarcity_pressure, unrealistic_reward, upfront_payment, credential_harvesting, otp_harvesting, suspicious_payment_method, remote_access_request, secrecy_or_isolation, unverified_identity, lookalike_domain, suspicious_redirect_or_shortener, malicious_reputation_match, unexpected_attachment_or_download, social_engineering`
- `ScamType` (primary_category): `phishing_credentials, banking_kyc, upi_payment, fake_job_offer, investment_scam, authority_impersonation, fake_delivery, tech_support_remote_access, romance_social, lottery_reward, other, none_detected`
- `EvidenceSource`: `user_text | ocr | email_header | email_body | url_parser | rule_engine | llm_contextual | threat_intelligence`
- `StageName`: `lure | trust_building | pressure | requested_action | potential_impact`; `Certainty`: `supported | inferred`
- `IntelStatus`: `not_requested | checked_no_match | match | unavailable | timeout | error`
- `ExtractionMethod`: `direct_text | ocr_gemini_vision | email_parse | url_only`
- `InputMode`: `text | url | image | email`
- `ActionPriority`: `now | next | later`
- `Language`: `en | hi | te | ta | bn | mr` (fallback to `en` with `translation_note` when unverified)

## 4. AnalysisResponse (returned by all `/analyze/*`)
```
analysis_id: str (opaque)           status: AnalysisStatus
verdict: Verdict                    risk_score: int|null (0–100, indicator score, null if inconclusive)
risk_label: str                     confidence: Confidence
primary_category: ScamType          secondary_categories: Category[]
summary: str                        findings: Finding[]
scam_dna: ScamStage[]               url_assessment: UrlAssessment|null
extraction: Extraction              intelligence: Intelligence
recommended_actions: RecommendedAction[]   limitations: str[]
engine: { mode: "live"|"degraded_demo", llm_used: bool, rules_version: str, notes: str[] }
score_disclaimer: str ("indicator score, not a probability")   created_at: str
```
- `Finding { id, category: Category, severity, confidence, title, explanation, evidence: Evidence|null, recommended_action, source: EvidenceSource }`
- `Evidence { quote, start: int|null, end: int|null, source: EvidenceSource, component?: str }` — `start/end` null when offsets are not verified (url_parser/threat_intelligence cite `component`, e.g. `host`). Backend guarantees `text[start:end] == quote` whenever offsets are non-null.
- `ScamStage { stage: StageName, title, description, finding_ids: str[], certainty }` — only evidence-supported stages emitted.
- `Extraction { method, complete: bool, text: str, truncated: bool, notes: str[] }` — `text` is returned so Decoder Lens can render offsets; client keeps it in memory only.
- `Intelligence { provider: "none"|"google_safe_browsing"|…, status: IntelStatus, checked_at: str|null, disclosure: str|null }`
- `UrlAssessment { normalized_url, display_url (query redacted), scheme, host, host_ascii, registered_domain, is_ip_literal, is_punycode, is_shortener, port: int|null, indicators: str[] }`
- `RecommendedAction { priority: ActionPriority, title, description }`

## 5. Endpoints
| Method | Path | Request | Response |
|---|---|---|---|
| GET | `/health/live` | – | `{status:"ok"}` |
| GET | `/health/ready` | – | `{status:"ready", version, checks:{config:bool}}` (never calls Gemini) |
| GET | `/api/v1/meta` | – | `{version, mode:"live"|"degraded_demo", input_modes, limits:{max_text_chars, max_upload_bytes, max_url_chars, image_types[]}, features:{llm,url_intel,ocr,email_file}, languages[], rules_version, privacy:{stores_content:false, notice}}` |
| POST | `/analyze/text` | `{text: str(1..MAX_TEXT_CHARS), language?: Language}` | AnalysisResponse |
| POST | `/analyze/url` | `{url: str, context_text?: str}` | AnalysisResponse (never fetches the URL) |
| POST | `/analyze/image` | multipart `file` (PNG/JPEG/WebP ≤8 MB) | AnalysisResponse |
| POST | `/analyze/email` | `{raw: str}` or multipart `.eml`/`.txt` | AnalysisResponse |
| GET | `/scenarios` | – | `{scenarios: ScenarioSummary[]}` |
| GET | `/scenarios/{id}` | – | ScenarioDefinition |
| POST | `/scenarios/{id}/evaluate` | `{found_clue_ids: str[], choice_id: str}` | ScenarioEvaluation |
| POST | `/coach/plan` | `{situation: Situation, region?: "IN"|"generic", language?: Language, scam_type?: ScamType}` | SafetyPlan |
| POST | `/family/summary` | `{analysis_id?, summary, findings_categories: Category[], language: Language}` | `{text, masked: true, language, translation_note?}` (masks phones/emails/OTP/accounts/URLs) |
| GET | `/radar/patterns` | – | `{label:"Curated training examples", patterns: PatternSummary[]}` |

`Situation`: `received_only | clicked_nothing_entered | entered_password | shared_otp | shared_bank_card_upi | paid_money | installed_app_remote_access | shared_identity_info | unsure`.
`SafetyPlan { situation, urgent_first: str, steps: RecommendedAction[3..6], do_not: str[], preserve_evidence: str[], resources: Resource[], disclaimer, language }`, `Resource { name, description, url|null, contact|null, region, source_url, last_verified_at }` (from verified registry only; empty list if unverified).
`ScenarioDefinition`: per plan §10.1 — `id,title,category,difficulty,estimated_minutes,briefing,learning_objectives,fictional_disclaimer,evidence_items[{id,type,title,content,clue_ids[]}],clues[{id,evidence_id,excerpt,start,end,category,explanation}],choices[{id,label,classification:"safe"|"unsafe"|"partial",feedback,next}],stages[],final_debrief{explanation,safest_actions[],takeaway},tags,language,version`.
`ScenarioEvaluation { choice_id, classification, feedback, clues_found, clues_total, missed_clue_ids[], debrief, can_continue: true }`.
Scenario/Radar/Coach data also ships as static JSON in the frontend (`frontend/src/data/…`, mirrored from `backend/app/data/…`) so the Lab works offline/backend-down.

## 6. Scoring rules (backend)
Deterministic rules → optional Gemini (contextual, schema-constrained, no tools) → optional reputation lookup → evidence verification (drop unverifiable quotes) → risk engine (configurable weights, one weight per category, cap 100, no negative contributions) → confidence (input completeness, evidence quality, corroboration, provider status) → Scam DNA → actions. No-match intel and HTTPS never reduce risk. Missing Gemini key ⇒ `engine.mode="degraded_demo"`, `llm_used=false`; never fabricate a live AI result.

## 7. File ownership
- Session 0 (coordinator): `docs/`, root files, `render.yaml`, `vercel.json`, contract.
- Session 1 (frontend): `frontend/**` only.
- Session 2 (backend): `backend/**` only.
- Session 3 (QA): `qa/**` (benchmark data, Playwright specs under `qa/e2e`, security notes); edits to frontend/backend only when assigned.
