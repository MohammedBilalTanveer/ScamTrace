# SCAMTRACE API Contract v1.1 (FROZEN by Session 0)

v1.1 (2026-12-06) adds the multilingual fields in §8. Everything in §1–§7 still holds; v1 clients that omit the new fields get unchanged English behaviour.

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
- `Language`: `en | hi | kn | ta | te | bn | mr | hi-Latn` (v1.1 adds `kn`, `hi-Latn`; see §8)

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

## 8. v1.1 multilingual extension (additive, approved 2026-12-06)

### 8.1 Three separate language concepts
- **UI language** — frontend only (i18next). Stored in `localStorage["scamtrace.locale"]`; nothing else is stored. Never sent to the backend.
- **Input language** — language of the submitted content. `InputLanguage = "auto" | Language`. Default `auto`.
- **Response language** — language of summary, finding titles/explanations, recommended actions, Scam DNA titles/descriptions, limitations, Coach plan and Relay text. Default `en`.

Evidence `quote`, `start`/`end`, `extraction.text`, URLs, domains, email addresses and identifiers are **never translated**. Detection always runs on the original normalised text.

### 8.2 New enums
- `Language` (response/product languages): `en | hi | kn | ta | te | bn | mr | hi-Latn`
- `InputLanguage`: `auto | <Language>`
- `DetectedLanguage`: `<Language> | mixed | unknown`
- `TranslationStatus`:
  - `reviewed` — source-language text (English) or a catalog marked native-reviewed.
  - `unreviewed` — static catalog text in the requested language, drafted without native-speaker review. UI must show a visible notice.
  - `ai_assisted` — includes AI-generated explanation text written in the requested language (passed schema/quote validation). UI must disclose.
  - `partial` — some strings had no catalog entry and are shown in English. UI must show a visible notice.
  - `fallback` — requested language has no catalog; English used. UI must show a visible notice.
  Precedence when several apply: `fallback` > `partial` > `ai_assisted` > `unreviewed` > `reviewed`.
- `DetectionConfidence`: `low | medium | high`

### 8.3 Request fields
| Endpoint | New fields | Notes |
|---|---|---|
| `POST /analyze/text` | `input_language?: InputLanguage = "auto"`, `response_language?: Language` | Legacy `language` is a **deprecated alias of `response_language`**, used only when `response_language` is absent. If both are absent → `en`. |
| `POST /analyze/url` | `input_language?`, `response_language?` | `input_language` applies to `context_text`. |
| `POST /analyze/email` (JSON) | `input_language?`, `response_language?` | |
| `POST /analyze/email`, `/analyze/image` (multipart) | form fields `input_language`, `response_language` (optional strings) | Invalid values → 422 `INVALID_INPUT`. |
| `POST /coach/plan` | `response_language?: Language` | Legacy `language` is an alias. `region` stays independent (`IN` \| `generic`); resources chosen by region only. |
| `POST /family/summary` | `language` accepts all `Language` values | Mask first, then localise. |

Unsupported/unknown language codes are rejected with 422 `INVALID_INPUT` (never silently ignored).

### 8.4 Response fields
`AnalysisResponse` adds (all with defaults so v1 consumers are unaffected):
```
language: {
  detected: DetectedLanguage,            # from script + lexicon detection of extraction.text
  detection_confidence: DetectionConfidence,
  input_language: InputLanguage,         # what the client asked for ("auto" or override)
  effective_input_language: DetectedLanguage,  # override if given, else detected
  response_language: Language,           # what the client asked for
  rendered_language: Language,           # what the text is actually in (en on fallback)
  translation_status: TranslationStatus,
  notes: str[]                           # human-readable, in rendered_language
}
```
`SafetyPlan` adds `translation_status: TranslationStatus` (its `language` = rendered language).
`FamilySummaryResponse` adds `translation_status: TranslationStatus` (`translation_note` kept).

### 8.5 `/api/v1/meta` additions
- `languages` keeps its meaning for v1 clients: response languages with a catalog (now `en, hi, kn`).
- `language_details: LanguageDetail[]`:
  ```
  { code: Language, native_label: str, english_label: str, script: str,
    report: "reviewed"|"unreviewed"|"fallback",
    coach:  "reviewed"|"unreviewed"|"fallback",
    relay:  "reviewed"|"unreviewed"|"fallback",
    detection: "strong"|"basic"|"none",   # deterministic rule coverage, honest
    beta: bool }
  ```
- `input_language_detection: true`
- `report_language_mode: "catalog" | "catalog_plus_ai"` (`catalog_plus_ai` when a provider is configured)
- `provider_status: "unconfigured" | "ok" | "cooling_down"` (circuit breaker state; never calls the provider)
- `privacy.notice` and new `privacy.provider_disclosure: str|null` (non-null in live mode: submitted text / OCR input is sent to the configured AI provider).

### 8.6 AI provider rules for response language
- One call per analysis; the requested `response_language` goes into the system instruction. No second translation call.
- Model writes only `title`/`explanation` in the response language; `quote` must be verbatim from the source. Quotes are verified exactly as before; model never sets score or confidence.
- If the model ignores the language, the finding is kept (if valid) and the response is marked `ai_assisted` only when the text is in the requested language; otherwise `partial`.

### 8.7 Content endpoints
`/scenarios*` and `/radar/patterns` stay English-only in v1.1. The frontend bundles localised learning content (ScamScene, Lab, Radar, offline Coach) and is the source of truth for UI learning content; the backend copies remain for API compatibility.

### 8.8 Clarifications (approved during integration, 2026-12-06)
- Language codes are exact and case-sensitive: `EN`, `en-US`, `hi-latn` and `""` → 422 `INVALID_INPUT`. `auto` is valid only for `input_language`.
- `max_text_chars` counts Unicode code points (not grapheme clusters).
- `privacy.provider_disclosure` is non-null whenever `mode == "live"`.
- `url_assessment.host`, `display_url` and `normalized_url` have zero-width (U+200B–U+200D, U+2060, U+FEFF) and bidi-control (U+202A–U+202E, U+2066–U+2069) characters removed. Their presence adds the indicator `hidden_characters` and a `lookalike_domain` finding, with no weight change.
- Fallback response languages (`ta`, `te`, `bn`, `mr`, `hi-Latn`): the AI provider is instructed in the rendered language (English), so all report text stays in one language.
- Hindi/Kannada rule findings use per-category catalog wording; AI-written explanations are kept as validated.
- Code-switched content is reported as `mixed` or as the dominant language.
- `ai_assisted` applies to any response language, English included: it discloses that some explanation text was written by the AI provider (validated), not that it was translated.
- §5 rows for `/meta`, `/analyze/*` and `/coach/plan` show the v1 shape; the v1.1 additions in §8 apply on top of them.

## 9. v1.2 voice extension (additive, frozen by Session 0 on 2026-12-06)

Voice is **transcribe → user reviews/edits → existing `/analyze/text`**. Audio never goes through the
text analysis provider, and nothing is analysed until the user presses Analyse on the reviewed transcript.

### 9.1 `POST /api/v1/transcribe` (multipart/form-data)
| Field | Type | Notes |
|---|---|---|
| `file` | audio, required | Containers allowed by **magic bytes** (the declared MIME and file name are ignored): WebM/Matroska (`1A 45 DF A3`), Ogg (`OggS`), MP4/M4A (`ftyp` at offset 4), WAV (`RIFF….WAVE`), MP3 (`ID3` or frame sync `FF Ex/Fx`). |
| `input_language` | `auto` \| `Language`, optional (default `auto`) | Passed to the provider as an ISO-639-1 hint for `en hi kn ta te bn mr`; `hi-Latn` and `auto` send no hint. |

`200 TranscriptionResponse`:
```json
{
  "request_id": "req_…",
  "transcription_status": "completed",
  "transcript": "Your account will be blocked today, share the OTP",
  "transcript_truncated": false,
  "requested_language": "auto",
  "detected_language": "en",
  "language_source": "detected_from_transcript",
  "provider": "openai",
  "model": "gpt-transcribe",
  "audio_format": "webm",
  "duration_seconds": null,
  "limitations": ["Names, numbers and amounts can be misheard. Check the transcript before analysing."]
}
```
- `transcription_status`: `completed | empty` (`empty` = no speech recognised; `transcript` is `""`).
- `transcript`: NFC-normalised, control/zero-width/bidi characters removed, at most `limits.max_text_chars`
  code points (`transcript_truncated: true` when cut). Never translated or "corrected".
- `detected_language`: `DetectedLanguage` (§8.2) from SCAMTRACE's own detector run on the transcript text;
  `language_source`: `detected_from_transcript | requested | provider` (`provider` only when the provider
  returns a documented language field).
- `provider`: `openai | gemini`; `model`: the configured model id (no secrets).
- `audio_format`: `webm | ogg | mp4 | wav | mp3` (from magic bytes).
- `duration_seconds`: number only when **measured** (WAV header, or a duration the provider documents and
  returns); otherwise `null`. Never estimated.
- No confidence field: none of the supported provider responses documents a meaningful confidence.

Errors (§2 envelope): `413 INPUT_TOO_LARGE` (bytes > `max_audio_bytes`, or measured duration >
`max_audio_seconds`) · `415 UNSUPPORTED_MEDIA_TYPE` (bytes not an allowed container) · `422 INVALID_INPUT`
(empty, < 1 KiB, truncated/corrupt header, bad `input_language`) · `429 RATE_LIMITED` (separate
transcription bucket) · `503 PROVIDER_UNAVAILABLE` (`retryable: false` when voice is not configured;
`retryable: true` for quota, outage or open circuit breaker) · `504 TIMEOUT`. Messages are static; provider
payloads and exception text are never returned or logged.

Server rules: no audio URLs are accepted or fetched; audio is held in memory only for the request (no temp
files); audio, transcript, file name and provider payloads are never logged; bounded concurrency, timeout,
bounded retries for retryable provider errors only, and a circuit breaker separate from the analysis provider's.

### 9.2 Analysis provenance
`POST /api/v1/analyze/text` accepts optional `input_source: "text" | "voice_transcript"` (default `"text"`).
With `voice_transcript`, the response has `extraction.method: "voice_transcript"` (new `ExtractionMethod`
value) and a limitation: "Analysed from a voice recording transcript you reviewed. Misheard words can change
the result." Evidence offsets refer to the submitted (reviewed) transcript text, `source: "user_text"`.

### 9.3 `/api/v1/meta` additions
- `features.voice_transcription: bool`, `features.transcription_provider: "openai" | "gemini" | "none"`.
- `limits.max_audio_bytes: int`, `limits.max_audio_seconds: int`,
  `limits.audio_types: ["audio/webm","audio/ogg","audio/mp4","audio/wav","audio/mpeg"]`.
- `privacy.transcription_disclosure: string | null` (non-null whenever voice is enabled; names the provider).
- `transcription_status: "unconfigured" | "ok" | "cooling_down"`.

### 9.4 Configuration (backend only)
`TRANSCRIBE_PROVIDER` = `openai | gemini | none`; **empty means `none`** (audio is never sent anywhere unless
explicitly enabled). `OPENAI_TRANSCRIBE_MODEL` / `GEMINI_TRANSCRIBE_MODEL` (no default in code; required when
that provider is selected, reusing `OPENAI_API_KEY` / `GEMINI_API_KEY`). `MAX_AUDIO_BYTES` (default 5 MiB),
`MAX_AUDIO_SECONDS` (default 120), `TRANSCRIBE_TIMEOUT_SECONDS` (30), `TRANSCRIBE_MAX_CONCURRENCY` (2),
`TRANSCRIBE_RATE_LIMIT_PER_MINUTE` (6).

Provider facts used (from the installed official `openai` SDK 3.65.0, generated from OpenAI's API spec):
`audio.transcriptions.create`; formats flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm; optional ISO-639-1
`language`; model ids `gpt-transcribe`, `gpt-4o-transcribe`, `gpt-4o-mini-transcribe`, `whisper-1` (all but
`gpt-transcribe` marked with an announced shutdown date of 2027-02-26); `gpt-4o-*` models support only
`response_format: json` (no language/duration). Pricing, size limit and per-language quality could not be
verified from this environment (provider docs blocked) and are listed as UNVERIFIED in `docs/FINAL_UPGRADE_AUDIT.md`.

### 9.5 Read aloud
Frontend only, browser `speechSynthesis`; no API and no report content leaves the browser for speech.
