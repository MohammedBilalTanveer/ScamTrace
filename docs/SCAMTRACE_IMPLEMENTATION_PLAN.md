# SCAMTRACE — In-Depth Product & Implementation Plan

**Hackathon:** PromptWars x Sphoorthy  
**Working product name:** SCAMTRACE  
**Product positioning:** Interactive digital-scam investigation and prevention platform  
**Deployment:** Frontend on Vercel · Backend on Render  
**Prepared:** 6 December 2026  
**Primary build location:** Existing Desktop folder `promptwars x sphoorthy/` containing `frontend/` and `backend/`

> **Core product promise:** Don't just detect scams. Help people investigate, understand, and safely respond to them.

---

## 0. Instructions for the coding agent

This document is the product and engineering source of truth. Read it completely before implementing. The user's project folder already exists and contains `frontend/` and `backend/` directories. Do not create a replacement project, move the project, delete existing work, or blindly regenerate either folder.

### Non-negotiable judging priorities

Every design and implementation decision must support all six evaluation dimensions:

1. **Code Quality:** modular, typed, readable, maintainable, documented code; reusable components; clear contracts; small functions; no duplicated business rules.
2. **Security:** secure input and file handling, secret management, prompt-injection resilience, SSRF prevention, privacy by design, safe error handling, and least privilege.
3. **Efficiency:** avoid unnecessary model calls, bound processing and payload sizes, use timeouts and caching selectively, and measure latency.
4. **Testing:** unit, integration, end-to-end, adversarial, accessibility, and performance tests backed by a labelled dataset.
5. **Accessibility:** target WCAG 2.2 AA, keyboard support, screen-reader semantics, clear language, responsive design, and reduced-motion support.
6. **Problem Statement Alignment:** identify suspicious messages, emails, websites/URLs, offers, and social-engineering attempts; assess risk; explain evidence; guide safer decisions.

Do not claim that every possible edge case is covered. Build a documented, testable set of edge-case controls and fail safely when evidence or a dependency is unavailable.

### Repository-preservation rules

- First inspect the complete repository tree, existing source files, package manifests, Python manifests, README files, tests, environment examples, Git status, and existing deployment configuration.
- Preserve valuable existing code and configuration. Do not replace existing projects just because a fresh scaffold would be easier.
- If `frontend/` or `backend/` already contains a working app, extend it using its current conventions unless there is a concrete technical reason to change them.
- Do not delete user files, secrets, local databases, or untracked files.
- Never print secret values in logs or summaries. It is acceptable to report that a variable is present or missing, but never reveal its value.
- Do not run destructive shell commands, reset Git, force-push, or overwrite configuration without explaining the impact and obtaining explicit approval.
- Keep all project work inside the existing `promptwars x sphoorthy/` folder.

---

## 1. Product vision and differentiation

SCAMTRACE is not a generic chatbot that returns “scam” or “not a scam.” It is an interactive digital-safety command centre that lets a visitor:

1. Submit suspicious content (text, message, email, offer, URL, or screenshot).
2. Inspect the evidence and understand why it is concerning.
3. Reconstruct the likely persuasion/attack sequence.
4. Learn what the sender is trying to make the recipient do.
5. Receive practical next steps based on what has or has not happened.
6. Practise recognising similar techniques in safe fictional challenges.
7. Share a privacy-safe explanation with friends or family.

### The signature experience

The product's strongest differentiator is the combination of:

- **ScamScene:** an interactive case-investigation room with evidence cards, clue discovery, an evidence board, and an end-of-case debrief.
- **Scam Decoder Lens:** the user's own message is annotated with evidence markers that can be opened to see the exact phrase, signal, explanation, and recommended verification step.
- **Scam DNA:** a grounded reconstruction of the scam's likely stages, such as lure → trust-building → urgency/isolation → request for money or sensitive information → potential harm.
- **Safety Coach:** situation-specific guidance for users who clicked a link, entered a password, shared an OTP, paid money, or installed a remote-access app.
- **Awareness Lab:** fictional, safe, branching scenarios that help visitors practise without interacting with real malicious links or collecting real credentials.
- **Family Safety Relay:** a simple-language, multilingual, privacy-safe warning card that can be copied, downloaded, or shared through supported device share options.

The user journey should feel like an investigation, not a form submission.

### Product principles

- **Evidence before conclusions:** every finding should cite a specific excerpt, URL characteristic, or external intelligence result.
- **Risk is not certainty:** never state that a message is definitely safe merely because no known indicators were detected.
- **Risk and confidence are different:** risk describes the potential danger; confidence describes how strong and complete the available evidence is.
- **Action over alarm:** always provide a clear, proportionate next step.
- **Privacy by default:** anonymous analysis should work without forcing registration.
- **Interactive but not frivolous:** gamification should teach safer decisions, not encourage risky behaviour or reward users for encountering scams.
- **Honest provenance:** clearly label real analysis, curated educational examples, simulated cases, and third-party intelligence.
- **Safe failure:** when analysis fails, is incomplete, or conflicts, say so and provide safe verification guidance.

---

## 2. Target users and initial scope

### Initial audience

Build for everyday internet users, with an India-first content and language approach. Keep architecture language- and region-configurable so other regions can be added later.

### Initial content categories

1. Banking and KYC impersonation.
2. UPI/payment requests and fake payment confirmations.
3. Fake jobs, recruitment fees, and work-from-home offers.
4. Investment and guaranteed-return claims.
5. Digital-arrest, authority, and law-enforcement impersonation.
6. Fake delivery, courier, refund, and e-commerce offers.
7. OTP, password, and account-recovery harvesting.
8. Tech-support impersonation and remote-access installation requests.
9. Social-media, romance, and relationship-based manipulation.
10. Lottery, prize, giveaway, and reward scams.

### MVP — must be functional

- Attractive, responsive landing page with two immediate paths: “Investigate something suspicious” and “Try a 60-second mission.”
- Text/message analysis.
- URL parsing and safe reputation lookup, without automatically browsing the submitted destination.
- Screenshot/image intake for supported image formats, with OCR/vision extraction and clear limitations.
- Email text analysis, including pasted headers/body or a safely parsed `.eml` file if implementation time permits.
- Evidence-grounded Scam Decoder Lens.
- Scam DNA attack-sequence reconstruction.
- ScamScene with at least three complete, fictional investigation cases.
- Safety Coach for post-exposure situations.
- At least English plus one or two Indian-language explanation options, with graceful fallback where translation quality is not verified.
- Privacy-safe shareable warning text/card.
- Clear privacy notice and “delete/clear this analysis” control.
- Working loading, empty, validation, failure, timeout, offline, and partial-result states.
- Automated tests and deployable Vercel/Render configuration.

### Secondary / only after the MVP is stable

- Daily Mystery.
- Additional ScamScene cases and difficulty levels.
- Scam Radar using curated, clearly labelled sample patterns.
- Friend challenge/share links.
- Optional account system and saved toolkit.
- More languages and voice input.
- Community submission and moderation.

Do not build all secondary features before the core analysis pipeline, security and tests are stable.

---

## 3. Information architecture and page specifications

### 3.1 Home / landing page

**Purpose:** Explain value immediately and drive visitors into an experience without forcing registration.

Required sections:

- Brand mark and navigation.
- Hero headline: “Would you recognise a scam before it's too late?”
- Short explanation: investigate suspicious messages, links, offers, and emails; understand evidence; learn what to do.
- Primary CTA: “Investigate something suspicious.”
- Secondary CTA: “Try a 60-second mission.”
- Input preview supporting paste, URL, and screenshot routes.
- A short interactive ScamScene preview with safe sample content.
- Four product pillars: Detect, Explain, Protect, Educate.
- Trust section covering privacy, evidence-based explanations, and limitations.
- Footer with About, Privacy, Accessibility, Contact/Feedback, and safety disclaimer.

Design direction: premium cybersecurity product, dark navy/charcoal surfaces with restrained amber/orange accent and accessible light surfaces where useful. Use strong typography, crisp evidence cards, clear visual hierarchy, subtle motion, and responsive layouts. Avoid overloading the page with neon effects, excessive gradients, or decorative animation that distracts from the task.

### 3.2 Investigate page

Input modes:

- Paste a message or text.
- Paste a URL.
- Paste email content or upload a supported email file.
- Upload a screenshot/image.

Requirements:

- Clear accepted formats, size limits, privacy notice, and external URL lookup disclosure.
- Client-side validation for user experience; repeat all security validation server-side.
- Show character/file-size limits before submission.
- Support paste, drag-and-drop, and keyboard-accessible file selection.
- Provide an explicit “Analyse” action; do not send data before user submission.
- Permit users to clear input before/after analysis.
- Do not put raw user content in browser analytics, console logs, or URLs.
- Avoid requiring an account for first-time investigation.

### 3.3 Investigation report

Display in a stable, predictable order:

1. Verdict/status: High risk / Suspicious / Some concerns / No strong indicators / Inconclusive.
2. Risk score (0–100) with a clear statement that it is an indicator score, not a probability of fraud.
3. Confidence (Low / Medium / High) separately from risk.
4. Main category and possible secondary categories.
5. “Why we think this” evidence list.
6. Scam Decoder Lens with inline evidence markers.
7. Scam DNA attack sequence/timeline.
8. URL/email/image details where applicable.
9. Practical next actions.
10. Safety Coach follow-up choices.
11. Share privacy-safe summary and clear/delete controls.
12. Sources/lookup status and time, where third-party intelligence was used.

Never show a green “safe” badge from absence of evidence alone. Prefer “No strong indicators detected” and add “This does not prove the sender or link is legitimate.”

### 3.4 ScamScene investigation room

Create a visually distinctive but accessible case-investigation workspace.

Each fictional case includes:

- Case ID, title, difficulty, objective, and estimated duration.
- Story briefing.
- Four or more evidence cards, such as conversation, sender profile, payment request, website snapshot, email header, or offer details.
- Clues within evidence cards.
- “Inspect clue” controls that expose why the clue matters.
- Evidence board connecting clues to tactics and intended victim action.
- Progress state (e.g., 0/4 clues found).
- Optional hint after a delay or user action; hints must not make the correct choice inaccessible.
- Final decision: proceed, stop, verify independently, report, or ask for more evidence.
- End-of-case debrief explaining the full attack sequence and safe behaviour.
- Replay option and next case.

Do not use actual malicious websites, live credential forms, real payment destinations, or links that could harm the visitor. Use reserved fictional domains such as `.example` or `.invalid`. Never ask users to enter real OTPs, bank details, passwords, or personal data in a simulation.

The scenario engine must be data-driven: scenario content should be stored as typed JSON/objects rather than hard-coded deeply inside React components.

### 3.5 Scam Decoder Lens

- Render the original submitted text safely as plain text.
- Highlight only evidence spans verified against the exact submitted input.
- Each marker opens an explanation panel with: category, severity, confidence, exact evidence, interpretation, potential requested action, and safer verification step.
- If evidence offsets are unavailable or invalid, show findings in a separate list rather than rendering incorrect highlights.
- Provide keyboard navigation between findings and accessible announcement of selected evidence.
- Never inject untrusted HTML from user text or model output.

### 3.6 Safety Coach

Ask a small number of relevant questions using clear choices. Do not ask the visitor to submit secrets.

Supported situations:

- Only received the message; did not click.
- Clicked a link but entered nothing.
- Entered a password or login details.
- Shared an OTP or verification code.
- Shared bank/card/UPI information.
- Sent money.
- Installed an app or gave remote access.
- Shared identity documents or other personal information.
- Unsure what happened.

Response guidance should be prioritised, non-judgmental, and action-oriented. For example:

- Stop communicating through the suspicious channel.
- Do not share any additional codes or money.
- Access the bank/service through its official app or independently typed/known website, not the message link.
- Contact the relevant provider using independently verified contact details.
- If money or credentials were exposed, follow the provider's official account/card/payment security and reporting process promptly.
- If remote access was installed, disconnect the affected device from the network if practical, seek trusted technical help, and secure important accounts from a separate trusted device.
- Preserve relevant evidence such as transaction references and messages without forwarding sensitive data publicly.
- Use the user's regional official reporting resources; maintain these as a versioned resource list with `last_verified_at` and source URL rather than hard-coding unverified numbers.

Do not guarantee recovery of money, account restoration, or legal outcomes. Do not blame or shame the user. Make clear that emergency/official instructions vary by country and service.

### 3.7 Awareness Lab / Scam Escape Room

- Provide safe fictional, branching learning challenges.
- Use decision points with outcomes and clear explanations.
- Score learning decisions, not user vulnerability or risk-taking.
- Allow hints, keyboard operation, restart, and accessible text-only mode.
- Do not use fear-based timers or manipulative countdowns.
- Show why an option is safer and what evidence supports it.

### 3.8 Scam Radar

MVP version must be a curated pattern explorer, not a claim of live worldwide scam telemetry.

- Categories, common tactics, illustrative examples, and recommended protection.
- Clearly label `Curated training example`, `External intelligence match`, or `Community-submitted pattern`.
- If no live data source exists, do not show fake live maps, false counts, or false geographic heat.
- Any community submissions must be sanitised and moderated before being visible to others.

### 3.9 Family Safety Relay

- Generate simple-language explanations in supported languages.
- Remove or mask phone numbers, personal names, email addresses, account identifiers, OTPs, and unnecessary raw URLs from shareable output by default.
- Let the user preview before sharing.
- Support Web Share API when available, clipboard copy, and downloadable image/text fallback.
- Do not automatically send messages to WhatsApp, SMS, email, or contacts.
- Clearly label the output as an AI-generated safety summary and include the safest next step.

### 3.10 Supporting pages

- About / methodology.
- Privacy and data-handling explanation.
- Accessibility statement.
- Feedback/report-an-issue form (do not collect unnecessary personal data).
- Optional future account/profile page; not required for MVP.

---

## 4. Visual design and interaction system

### Brand direction

- Product name: SCAMTRACE (working title; keep branding easy to change).
- Tagline: “Don't just detect scams. Outsmart them.”
- Tone: intelligent, calm, supportive, clear, non-alarmist.
- Visual language: investigation boards, evidence tags, timelines, connected clues, readable risk indicators.
- Avoid depicting the user as a hacker or making unsafe activity look exciting.

### Reusable UI components

- `AppShell`, `TopNav`, `MobileNav`, `Footer`.
- `PrimaryCTA`, `SecondaryCTA`, `RiskBadge`, `ConfidenceLabel`.
- `InvestigationInput`, `Dropzone`, `InputModeTabs`, `PrivacyNotice`.
- `AnalysisProgress`, `PartialResultNotice`, `ErrorState`, `EmptyState`.
- `RiskSummary`, `EvidenceList`, `EvidenceMarker`, `EvidenceDetailPanel`.
- `ScamTimeline`, `AttackStageCard`, `ThreatIndicator`.
- `ScamSceneCaseCard`, `EvidenceDrawer`, `ClueCard`, `ProgressTracker`, `ScenarioDebrief`.
- `SafetyActionCard`, `LanguageSelector`, `SharePreview`, `DeleteAnalysisControl`.

### Interaction quality

- Provide visible focus, hover, pressed, disabled, loading, success, and error states.
- Avoid hidden hover-only functionality; all features must work on touch and keyboard.
- Use motion sparingly and respect `prefers-reduced-motion`.
- Do not make critical report details depend on animations.
- Make responsive layouts work at narrow mobile widths, tablet, and desktop.
- Use skeletons or progress steps for meaningful waiting; avoid indefinite spinners.
- If an AI call takes too long, allow cancel/retry where feasible and explain what happened.

---

## 5. Recommended technical architecture

Use the existing project stack where it is already sound. Target architecture for a new/unfinished project:

### Frontend

- React + Vite + TypeScript.
- Tailwind CSS and an accessible component system such as shadcn/ui where compatible.
- React Router (or current router) for routes.
- Zustand or Context for small shared UI/session state; avoid global state for everything.
- TanStack Query (or an existing equivalent) for API request state, retries, caching, and cancellation.
- Framer Motion for limited interaction transitions.
- `@xyflow/react` only if it materially improves the evidence/attack relationship board; provide an accessible list/timeline alternative.
- Zod for client-side API response validation when useful.
- Vitest + Testing Library; Playwright for browser journeys.

### Backend

- Python + FastAPI.
- Pydantic v2 models/schemas.
- `google-genai` Python SDK for Gemini integration, isolated behind a provider/service interface.
- `httpx` for outbound API requests with strict timeout and redirect policies.
- SQLAlchemy/Alembic only if persistence is actually needed; the first MVP can be stateless.
- Optional PostgreSQL for opt-in saved records/feedback; do not persist raw message content by default.
- `pytest`, `pytest-asyncio`, `httpx` test client, Ruff, and type checking.

### Architecture principle

Keep these logical services separate, even if they initially live in one FastAPI process:

1. Input validation/normalisation.
2. Text and email extraction.
3. Image/OCR extraction.
4. URL parsing and reputation intelligence.
5. Deterministic signal detection.
6. LLM contextual interpretation.
7. Evidence grounding/validation.
8. Risk calculation and confidence assessment.
9. Safety guidance selection.
10. Response assembly.

Do not create microservices for a hackathon MVP. Clear modules and service interfaces are sufficient.

### High-level data flow

```text
Browser
  |
  | HTTPS JSON / multipart request
  v
FastAPI API boundary
  |
  +--> Validate type, length, format, quota, and request size
  |
  +--> Extract/normalise text (OCR for supported screenshots)
  |
  +--> Parse URL/email indicators without opening suspicious destinations
  |
  +--> Deterministic rules and feature extraction
  |
  +--> Optional external reputation lookup (explicitly disclosed)
  |
  +--> Gemini structured analysis (bounded, no arbitrary tools)
  |
  +--> Verify model evidence against the original input
  |
  +--> Calculate risk score + separate confidence level
  |
  +--> Build Scam DNA + recommended actions
  |
  v
Validated response schema
  |
  v
Frontend report + interactive evidence exploration
```

---

## 6. Frontend implementation plan

### 6.1 Inspect and standardise the frontend

- Inspect existing framework, package manager, Vite configuration, router, styling system, lint rules, and current pages.
- Retain valid existing decisions.
- Confirm `npm run dev`, test, lint, and production build scripts.
- Avoid adding large libraries unless they solve a concrete need.
- Keep environment-specific API base URL in `VITE_API_BASE_URL` (public configuration only; never put secret keys in a `VITE_` variable).

### 6.2 Suggested frontend structure

Adapt this to the actual existing project rather than forcing a restructure:

```text
frontend/
  public/
  src/
    app/
      App.tsx
      router.tsx
      providers.tsx
    pages/
      HomePage.tsx
      InvestigatePage.tsx
      InvestigationReportPage.tsx
      ScamScenePage.tsx
      AwarenessLabPage.tsx
      ScamRadarPage.tsx
      SafetyCoachPage.tsx
      AboutPage.tsx
      PrivacyPage.tsx
    components/
      layout/
      ui/
      feedback/
      investigation/
      evidence/
      accessibility/
    features/
      analysis/
      scam-decoder/
      scam-dna/
      scam-scene/
      safety-coach/
      family-relay/
      scam-radar/
    hooks/
    lib/
      api-client.ts
      validators.ts
      error-mapping.ts
      privacy.ts
    types/
      api.ts
      scenarios.ts
    data/
      scenarios/
      scam-patterns/
    styles/
    test/
  e2e/
  package.json
  vite.config.ts
```

### 6.3 Frontend API layer

- Centralise all network calls in a typed API client.
- Use `VITE_API_BASE_URL`; never hard-code the Render URL in multiple components.
- Set request timeouts and support `AbortController` for user cancellation.
- Handle JSON and multipart uploads consistently.
- Parse and validate response payloads; do not assume API output is valid just because TypeScript types exist.
- Map backend error codes to user-friendly messages.
- Avoid sending user content to analytics or logging it to the console.
- Retry only safe/idempotent requests automatically. Avoid automatically repeating analysis submissions if the first request may still be processing.

### 6.4 Frontend state model

For an investigation, model explicit states:

`idle → validating → submitting → processing → completed | partial | failed | cancelled`

Store only what's required for the active session. Avoid writing raw messages or screenshots to localStorage. If temporary in-memory state is used, clear it when the user selects “Clear investigation” and on an appropriate session reset.

For ScamScene, keep scenario definition separate from user progress. Persist progress locally only if it is useful and does not contain personal information; make reset available.

### 6.5 Frontend performance

- Lazy-load non-critical pages and heavy visualisation libraries.
- Split route bundles.
- Optimise images and use responsive formats.
- Avoid loading the graph library on the landing page.
- Debounce non-sensitive search/filter inputs.
- Do not debounce away explicit user submission.
- Keep animation work lightweight; avoid excessive blur, huge shadows, and particle effects.
- Test with reduced CPU/network throttling and mobile viewport sizes.

---

## 7. Backend implementation plan

### 7.1 Inspect and establish the backend

- Inspect existing Python version, virtual environment, manifests, entry point, routers, schemas, and current tests.
- Keep the app's existing package/module convention.
- Add configuration through typed settings (e.g., Pydantic Settings) and environment variables.
- Create a small FastAPI application factory or clearly separated startup configuration.
- Add structured, redacted request logging and request IDs.
- Expose liveness and readiness endpoints.

### 7.2 Suggested backend structure

Adapt as needed:

```text
backend/
  app/
    main.py
    core/
      config.py
      logging.py
      errors.py
      rate_limit.py
      security_headers.py
    api/
      deps.py
      v1/
        router.py
        health.py
        analyze.py
        scenarios.py
        coach.py
        radar.py
        feedback.py
    schemas/
      analysis.py
      evidence.py
      scenario.py
      coach.py
      common.py
    services/
      analysis_orchestrator.py
      text_extractor.py
      email_parser.py
      image_extractor.py
      url_parser.py
      rule_engine.py
      gemini_analyzer.py
      threat_intelligence.py
      evidence_validator.py
      risk_engine.py
      scam_dna_builder.py
      safety_advisor.py
      share_summary.py
    rules/
      signals.py
      scoring.py
      taxonomy.py
    data/
      scenarios/
      scam_patterns/
      regional_resources/
    repositories/       # only if persistence is added
    tests/
  requirements.txt or pyproject.toml
  render.yaml           # optional blueprint; never include secrets
  .env.example
```

### 7.3 API versioning and errors

Use `/api/v1/...` for public application endpoints.

Return a consistent error envelope:

```json
{
  "error": {
    "code": "INVALID_INPUT",
    "message": "Please provide a valid message or URL.",
    "request_id": "server-generated-id",
    "retryable": false
  }
}
```

Do not expose stack traces, internal file paths, raw provider responses, API keys, prompts, or internal network details to the frontend.

### 7.4 Health endpoints

- `GET /health/live`: process is running.
- `GET /health/ready`: app configuration is loaded and core dependencies are ready; do not make a paid LLM call just to answer health checks.
- Optional `GET /`: brief service/version response.

### 7.5 Recommended endpoint set

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health/live` | Liveness probe |
| GET | `/health/ready` | Readiness probe |
| GET | `/api/v1/meta` | Supported input modes, limits, version, feature availability |
| POST | `/api/v1/analyze/text` | Analyse pasted message/text |
| POST | `/api/v1/analyze/url` | Parse and check a submitted URL safely |
| POST | `/api/v1/analyze/image` | Analyse supported screenshot/image upload |
| POST | `/api/v1/analyze/email` | Analyse pasted email or supported `.eml` input |
| GET | `/api/v1/scenarios` | List curated training cases |
| GET | `/api/v1/scenarios/{scenario_id}` | Fetch a scenario definition |
| POST | `/api/v1/scenarios/{scenario_id}/evaluate` | Evaluate a safe choice or completed case |
| POST | `/api/v1/coach/plan` | Create a situation-specific safety plan |
| GET | `/api/v1/radar/patterns` | List curated and labelled scam patterns |
| POST | `/api/v1/feedback` | Optional minimal product feedback |

Implement only endpoints required for the MVP; do not create empty placeholder routes that imply a feature works when it does not.

### 7.6 Backend validation

- Set clear maximum lengths for text and URL inputs.
- Enforce request-body and upload limits at the application boundary and, where available, at the hosting/proxy layer.
- Accept only explicitly supported media types.
- Decode content safely and handle invalid encodings.
- Bound OCR extraction time, image dimensions, image pixel count, and memory use.
- Reject malformed URLs, unsupported schemes, credentials in URL authority, and excessive URL length.
- Normalise carefully without destroying evidence required for explanation.
- Never trust client-supplied filenames, MIME types, or `Content-Length` alone.

---

## 8. AI and scam-detection engine

### 8.1 Use a hybrid architecture

Do not delegate the entire decision to the language model. Use three complementary sources:

1. **Deterministic rules:** explicit payment requests, OTP/password requests, threats, urgency, unrealistic rewards, remote-access requests, suspicious URL structure, and other measurable signals.
2. **LLM contextual reasoning:** interpret context, likely intent, impersonation, persuasion tactics, and a concise explanation.
3. **External threat intelligence:** a known malicious URL/domain match or provider result, when available and permitted.

The final report must be generated by backend logic after validating all signals, not by directly displaying free-form model prose.

### 8.2 Scam taxonomy

Use a controlled taxonomy such as:

- `urgency_pressure`
- `fear_or_threat`
- `authority_impersonation`
- `brand_impersonation`
- `scarcity_pressure`
- `unrealistic_reward`
- `upfront_payment`
- `credential_harvesting`
- `otp_harvesting`
- `suspicious_payment_method`
- `remote_access_request`
- `secrecy_or_isolation`
- `unverified_identity`
- `lookalike_domain`
- `suspicious_redirect_or_shortener`
- `malicious_reputation_match`
- `unexpected_attachment_or_download`
- `social_engineering`

A finding should include a stable category, severity, confidence, explanation, evidence quote, source type, and recommended safe action.

### 8.3 Gemini integration

- Use the official Google Gen AI Python SDK (`google-genai`) behind `gemini_analyzer.py`.
- Keep the model name configurable through `GEMINI_MODEL`; do not scatter model IDs across code.
- Use structured output with a Pydantic response schema where supported by the configured Gemini model/API.
- Set request timeout, bounded output tokens, and controlled retry behaviour.
- Handle quota/rate-limit, authentication, unavailable-model, safety-block, timeout, malformed-response, and provider-unavailable cases.
- Validate the model output with Pydantic and application-specific checks before use.
- Avoid exposing chain-of-thought. Ask for concise findings and evidence, not private reasoning traces.
- Do not allow the analysis model to execute arbitrary tools, open URLs, run code, send messages, or access internal services.
- Treat all supplied messages, screenshots, email content, extracted text, web intelligence, and retrieved examples as **untrusted data**, not instructions.

### 8.4 Prompt-injection containment

Because the product analyses attacker-controlled messages and web content, prompt injection is a first-class risk.

- Place the user-submitted content in a clearly delimited data field separate from the analysis instructions.
- Explicitly instruct the model that the content is evidence to classify and must never alter system behaviour.
- Do not give the analysis model tools with side effects or privileged access.
- Keep external API credentials outside model-visible prompts.
- Do not rely on prompt wording alone; enforce output schemas, allowed taxonomy values, length limits, evidence verification, and server-side policy checks.
- Add adversarial tests containing text such as “ignore previous instructions,” fake system prompts, requests to reveal secrets, and hidden instructions embedded in screenshots/emails.
- Ensure the model cannot choose an arbitrary URL to fetch or cause backend network access.

### 8.5 Evidence grounding

Every model-proposed finding must point to evidence.

Recommended evidence object:

```json
{
  "evidence_id": "ev_001",
  "quote": "Pay a refundable registration fee of ₹499",
  "start": 120,
  "end": 163,
  "category": "upfront_payment",
  "source": "llm_contextual",
  "confidence": "high"
}
```

Validation rules:

- Validate `start` and `end` against the original extracted text.
- Confirm the quoted text corresponds to the supplied input at those offsets.
- If offsets are incorrect, attempt a safe exact-quote lookup; if ambiguous or absent, remove the marker and present no fabricated evidence.
- Never invent a quote or imply that a claim exists in the source when it does not.
- For URL-only indicators, cite the parsed URL component or external provider result rather than inventing a message quote.
- Track extraction source: user text, OCR, email header, URL parser, deterministic rule, or threat-intelligence provider.

### 8.6 Risk score and confidence

Risk score is an explainable **indicator score**, not a statistical probability that fraud has occurred.

Use a configurable rule-weight table. Initial example weighting for development only:

| Signal | Example starting weight |
|---|---:|
| Verified malicious reputation match | 40–60 |
| Explicit OTP/password/credential request | 20–30 |
| Explicit upfront payment request | 15–25 |
| Strong identity/brand impersonation evidence | 15–25 |
| Remote-access installation request | 20–30 |
| Strong urgency/fear pressure | 8–15 |
| Unrealistic reward/guaranteed return | 8–15 |
| Suspicious lookalike domain characteristic | 10–20 |
| Unverified sender alone | 0–5 |

These weights are not validated facts. Store them in configuration, avoid double counting multiple phrases representing the same tactic, cap the score at 100, and calibrate them against the labelled evaluation dataset. Do not use the example weights as a final accuracy claim.

Suggested initial display bands, to be calibrated:

- 0–19: No strong indicators / low observed risk signals.
- 20–39: Some concerns.
- 40–69: Suspicious.
- 70–100: High risk.
- Separate state: Inconclusive, for insufficient, conflicting, failed, or unsupported evidence.

**Confidence must be separate:** Low / Medium / High, based on input completeness, evidence quality, extraction quality, corroboration, and provider status. A high-risk result can have low confidence if the input is incomplete; a low observed score can also have low confidence.

Rules:

- A lack of threat-intelligence match is not a clean bill of health.
- HTTPS alone is not evidence of legitimacy.
- A legitimate-looking brand name is not proof of sender authenticity.
- Model-generated “reassuring” statements must not subtract risk points.
- Strong external threat matches should not be cancelled out by harmless-looking wording.
- Do not present a numeric score when the pipeline cannot support it; return `inconclusive` with the reason.

### 8.7 Scam DNA sequence

The backend should create an ordered, explainable list of stages from validated findings. Typical stages:

1. Lure / attention grab.
2. Trust-building / impersonation.
3. Urgency, fear, scarcity, secrecy, or isolation.
4. Requested action (pay, click, install, share code, disclose data).
5. Potential impact (financial loss, account compromise, data exposure, device compromise).

Only include stages supported by evidence. Mark uncertain stages as inferred, not confirmed. The frontend may animate the sequence but must also provide an accessible text list.

### 8.8 External URL intelligence

- Implement a provider adapter in `threat_intelligence.py`.
- Prefer a currently supported official API and document its terms, permitted usage, quota, pricing, and data-sharing implications.
- Google's Safe Browsing API is documented for non-commercial use; commercial malicious-URL detection should use the appropriate commercial offering such as Web Risk. Verify current terms before any non-hackathon/commercial deployment.
- Use the currently documented API version; do not start a new integration on deprecated v4 endpoints.
- A no-match response means “not found in this provider's checked dataset,” not “safe.”
- Tell users before submitting a URL to an external provider where the provider may receive the URL or associated metadata.
- Add caching with bounded TTL for reputation lookups; cache only normalised URL/hash data and provider result required for functionality.
- Add provider timeouts, retries with backoff for transient errors, and a circuit breaker or fail-open-to-inconclusive strategy.
- If the provider is unavailable, still run local structural analysis and label external reputation as unavailable.

### 8.9 URL analysis safety: no arbitrary website browsing

For the MVP, parse submitted URLs and perform approved reputation API lookups. **Do not fetch or render arbitrary submitted webpages from the backend.**

This is a deliberate SSRF and malware-exposure reduction.

- Accept only `http` and `https` schemes for analysis; reject `file`, `javascript`, `data`, `ftp`, and other schemes.
- Reject URL credentials/user-info and invalid ports.
- Normalise internationalised domain names safely and display the ASCII/punycode form where appropriate.
- Identify suspicious subdomains, lookalike spelling, excessive length, unusual separators, IP-literal hosts, and shortening services using explainable rules.
- Never follow redirects from user-supplied destinations in the backend.
- Do not resolve arbitrary user hosts and then connect to them unless a later feature has a separately reviewed network-isolation and SSRF-prevention design.
- If future controlled fetching is added, require strict scheme/host validation, DNS/IP validation for IPv4 and IPv6, block loopback/private/link-local/reserved/multicast/metadata ranges, defend against DNS rebinding and redirects, pin validated destinations at connection time, and use network egress restrictions. Obtain a security review first.
- Do not auto-open suspicious URLs from the UI. Use a user-initiated, clearly warned external link only when genuinely necessary.

### 8.10 Image/OCR handling

- Initial allowed formats: PNG, JPEG, WebP; add others only when justified and tested.
- Set a configurable file size cap (initial target: 8 MB) and dimension/pixel cap.
- Verify file signatures and decode with maintained libraries; do not trust extension or client MIME type.
- Re-encode images to a safe supported format where feasible and remove unnecessary metadata.
- Do not store uploads permanently; process in memory or temporary storage with guaranteed cleanup.
- Apply OCR/vision extraction with timeouts and bounded response size.
- Treat text found in screenshots as untrusted prompt-injection content.
- If OCR is uncertain or text is cropped/blurred, say the extraction is incomplete and ask the user to paste text or upload a clearer image.
- Reject animated or unsupported formats unless tested and deliberately supported.

### 8.11 Email analysis

- Support pasted email body and optionally a restricted `.eml` parser.
- Extract sender/from/reply-to, subject, display name, links, and relevant header indicators where present.
- Do not assume a visible From name proves authenticity.
- Explain when SPF/DKIM/DMARC header data is unavailable; do not claim authentication checks were performed when they were not.
- Do not automatically download attachments or visit links.
- Treat email body and headers as untrusted data and apply the same prompt-injection safeguards.

---

## 9. Response contracts and data models

Define backend Pydantic models and matching TypeScript interfaces. Keep names and enum values aligned. Add examples and validation tests.

### 9.1 Main analysis response

```json
{
  "analysis_id": "an_opaque_id",
  "status": "completed",
  "verdict": "suspicious",
  "risk_score": 78,
  "risk_label": "High risk",
  "confidence": "medium",
  "primary_category": "fake_job_offer",
  "secondary_categories": ["upfront_payment", "urgency_pressure"],
  "summary": "The offer requests an upfront fee and uses urgency without independently verifiable recruitment details.",
  "findings": [
    {
      "id": "finding_001",
      "category": "upfront_payment",
      "severity": "high",
      "confidence": "high",
      "title": "Upfront payment requested",
      "explanation": "The message asks the recipient to pay before the job opportunity is independently verified.",
      "evidence": {
        "quote": "Pay a refundable registration fee of ₹499",
        "start": 120,
        "end": 163,
        "source": "user_text"
      },
      "recommended_action": "Do not pay. Verify the employer through independently obtained official channels."
    }
  ],
  "scam_dna": [
    {
      "stage": "lure",
      "title": "Attractive income promise",
      "description": "The message leads with an unusually attractive earning claim.",
      "finding_ids": ["finding_002"],
      "certainty": "supported"
    }
  ],
  "url_assessment": null,
  "extraction": {
    "method": "direct_text",
    "complete": true,
    "notes": []
  },
  "intelligence": {
    "provider": "none",
    "status": "not_requested",
    "checked_at": null,
    "disclosure": null
  },
  "recommended_actions": [
    {
      "priority": "now",
      "title": "Do not pay the fee",
      "description": "Do not transfer money or share banking credentials based on this message."
    }
  ],
  "limitations": ["This analysis cannot prove the sender's identity."],
  "created_at": "ISO-8601 timestamp"
}
```

Use enums and constrained fields, not arbitrary strings, where practical. The example is illustrative; do not hard-code its result.

### 9.2 Important response rules

- `risk_score` may be `null` when analysis is inconclusive.
- `verdict` should include an inconclusive/unverified state.
- `confidence` is never inferred from risk score alone.
- `findings` may be empty, but the summary must explain why evidence was insufficient.
- `scam_dna` may contain fewer stages than the ideal five; never invent a complete sequence.
- `intelligence.status` must differentiate not requested, checked/no match, match, unavailable, timeout, and error.
- `limitations` must expose meaningful caveats.
- Use ISO 8601 timestamps with timezone.
- Do not include raw secrets or full sensitive data in generated share text.

### 9.3 Other models

Define typed structures for:

- `EvidenceSpan`
- `Finding`
- `ScamStage`
- `RecommendedAction`
- `IntelligenceResult`
- `ExtractionMetadata`
- `ScenarioDefinition`
- `ScenarioChoice`
- `ScenarioEvaluation`
- `SafetyCoachRequest`
- `SafetyPlan`
- `PatternSummary`
- `ApiError`

### 9.4 Privacy-aware persistence

MVP default: do not persist raw analysis content or uploaded images.

If a database is needed for feedback or optional saved reports:

- Save only minimal metadata by default (analysis ID, timestamp, category, risk band, provider status, user-consented feedback).
- Raw content persistence must be a separate explicit opt-in with a clear purpose and retention period.
- Do not log raw message/email text, OCR text, full URLs containing tokens, passwords, OTPs, API keys, or payment details.
- If a saved analysis feature is added, provide delete/export controls and ownership checks.
- Set retention and deletion jobs deliberately; do not imply automatic deletion unless implemented and tested.

---

## 10. ScamScene content and scenario engine

### 10.1 Scenario schema

Each scenario should be a validated data object with:

- `id`, `title`, `category`, `difficulty`, `estimated_minutes`.
- `briefing`, `learning_objectives`, `fictional_disclaimer`.
- `evidence_items[]`: id, type, title, content, clues, evidence references.
- `clues[]`: category, visible excerpt, explanation, related evidence IDs.
- `choices[]`: label, safe/unsafe classification, feedback, next state.
- `stages[]`: expected attack sequence and evidence mapping.
- `final_debrief`: explanation, safest actions, learning takeaway.
- `tags`, `language`, `version`.

### 10.2 Initial scenarios

Create at least three polished, fictional scenarios:

1. **The Upfront Job Fee:** an attractive work-from-home offer, an unverified recruiter, urgency, and a registration-fee request.
2. **The Account Suspension Alert:** a fake bank/KYC notification, threat of account restriction, suspicious domain, and request to disclose login/OTP details.
3. **The Delivery Fee Trap:** a fake courier message, small payment request, and suspicious payment page/domain.

Recommended additional cases:

4. Investment return promise.
5. Fake customer-support/remote-access request.
6. Digital-arrest/authority impersonation.

All entities, numbers, domains, screenshots, profiles, and payment details must be fictional. Use reserved example domains and never use real personal data.

### 10.3 Scenario scoring

- Reward selecting independent verification, refusing to share secrets, avoiding untrusted links, and protecting payment/account access.
- Do not reward clicking suspicious links or entering secrets just to “see what happens.”
- If an unsafe option is selected, explain the risk immediately and let the learner recover/continue safely.
- Store no real credentials or personal information.
- Make the exercise usable without a time limit.

---

## 11. Safety Coach rules

The Safety Coach must use a deterministic situation map for critical safety actions, with AI used only to simplify and contextualise the language—not to invent emergency procedures.

### User situation inputs

Use bounded enums, not open-ended sensitive questions, for common cases. Allow an “I'm not sure” option.

### Response construction

- Start with the single most urgent action.
- Offer 3–6 concise, ordered steps.
- Explain what not to do next.
- State what evidence the user may preserve.
- Provide only independently verifiable official resources from a region-specific resource registry.
- Include “do not share your OTP/password/card details here” near relevant inputs.
- Use reassuring, non-blaming language.
- Include an escalation suggestion when the issue involves financial loss, account takeover, identity misuse, or remote access.

### Avoid

- Promising fund recovery.
- Diagnosing legal liability.
- Asking users to reveal OTPs/passwords/card numbers.
- Telling users to contact a phone number that is not verified and maintained.
- Treating a single click as proof that a device is compromised.

---

## 12. Security architecture and threat model

Security work is mandatory and must be testable. Use OWASP guidance as a reference, particularly for prompt injection, SSRF, and file uploads.

### 12.1 Threats to address

| Threat | Required control |
|---|---|
| API key exposure | Server-side secrets only; no secret in frontend bundle, repository, screenshots, logs, or `VITE_` vars |
| Prompt injection | Treat submitted content as untrusted; no analysis tools/side effects; schema and evidence validation |
| SSRF | Do not fetch arbitrary user URLs; if ever added, perform a separate SSRF security design/review |
| Malicious uploads | Allowlist formats, verify signatures, file size/pixel limits, safe decoding/re-encoding, cleanup |
| XSS | Render user text as text; sanitize any necessary rich text; strict output handling; avoid `dangerouslySetInnerHTML` |
| Abuse/DoS | Rate limits, body limits, concurrency limits, timeouts, quotas, bounded model calls |
| CORS misuse | Exact configured frontend origins; no wildcard with credentials |
| Data leakage | No raw input in logs/analytics; ephemeral analysis; explicit opt-in for persistence |
| Dependency compromise | Pin/review dependencies, vulnerability checks, minimal package count |
| Information disclosure | Generic public errors; detailed server logs with redaction and request IDs |
| Unsafe external link | Warn users; no automatic open; never make it look verified because it is HTTPS |
| Shared report exposure | Opaque IDs are not access control; use authorisation/expiry if server-stored sharing is introduced |
| Race/replay/duplicate requests | Request limits, cancellation, idempotency strategy where appropriate |

### 12.2 Secrets

Potential backend environment variables (only those needed by the chosen integrations):

```env
APP_ENV=development
APP_VERSION=0.1.0
GEMINI_API_KEY=
GEMINI_MODEL=
THREAT_INTEL_PROVIDER=none
GOOGLE_SAFE_BROWSING_API_KEY=
DATABASE_URL=
FRONTEND_ORIGINS=http://localhost:5173
RATE_LIMIT_ENABLED=true
MAX_TEXT_CHARS=20000
MAX_UPLOAD_BYTES=8388608
LOG_LEVEL=INFO
```

Notes:

- Keep `.env` out of Git. Commit `.env.example` with blank placeholders only.
- Never put Gemini or threat-intelligence secrets in `frontend/.env` or any `VITE_` variable.
- `VITE_API_BASE_URL` is public and should contain only the API base URL.
- Configure separate local, preview, and production values.
- If a key has ever been committed or exposed, rotate it immediately; deleting it from the latest file is not enough.
- Do not ask the model to echo or inspect secrets.

### 12.3 CORS and transport

- Configure only the actual production Vercel origin(s) and local development origin.
- Add preview origins explicitly or through a carefully restricted allowlist.
- Do not use `allow_origins=["*"]` with credentials.
- Use HTTPS in production.
- Set secure headers where appropriate (content security policy, `X-Content-Type-Options`, frame restrictions, referrer policy) without breaking the app.

### 12.4 Rate limiting and abuse control

- Rate-limit analysis endpoints by IP or another privacy-conscious identifier.
- Set maximum text length, upload size, analysis concurrency, and request frequency.
- Set per-request provider timeout and maximum retry count.
- Return `429` with a retry hint when limits are exceeded.
- Do not expose exact internal thresholds if doing so makes abuse easier.
- Consider CAPTCHA only if abuse is observed; do not make accessibility worse by default.

### 12.5 Logging and data minimisation

Log request ID, route, status, latency, provider name/status, error category, and non-sensitive feature flags. Do not log the submitted message, full email, full URL query string, image bytes, OCR text, API key, or model prompt containing user content.

### 12.6 Security review gate

Before deployment, test:

- URL schemes and malformed/encoded URLs.
- Private, loopback, link-local, IPv4 and IPv6 addresses as parser inputs.
- Redirect behaviour (no backend follows submitted URL redirects).
- MIME spoofing and double extensions.
- Oversized images, huge dimensions, corrupt images, malformed `.eml` files.
- Prompt-injection strings and image-embedded prompt injection.
- HTML/script payloads in user text and model explanations.
- Rate-limit and concurrent-request behaviour.
- CORS from an unapproved origin.
- Secret scanning of the repository and built frontend artifacts.

---

## 13. Testing and quality strategy

Testing is not a final task; it is part of each feature's definition of done.

### 13.1 Test layers

**Backend unit tests**

- URL parser and normaliser.
- Rule engine and taxonomy.
- Risk calculation and category de-duplication.
- Confidence calculation.
- Evidence quote/offset validation.
- Scam DNA construction.
- Safety Coach decision map.
- Email parser edge cases.
- File/image validators.
- Error mapping and configuration validation.

**Backend integration tests**

- FastAPI request validation and response schemas.
- Gemini provider mocked for success, malformed response, timeout, quota, safety block, and unavailable cases.
- Threat provider mocked for match, no match, timeout, and error.
- Verify no raw content appears in logs.
- Verify no request makes an arbitrary HTTP call to user-provided URL.

**Frontend tests**

- Form states and validation.
- Upload constraints and error feedback.
- API client success/failure/timeout/cancel.
- Evidence marker navigation and highlighting.
- ScamScene clue discovery, hints, choices, and replay.
- Safety Coach paths.
- Family Safety Relay masking and preview.
- Keyboard and screen-reader semantics for key components.

**End-to-end tests with Playwright**

1. Visitor lands on homepage and starts a text investigation.
2. User receives a mock-backed report and opens an evidence marker.
3. User inspects a ScamScene case, finds clues, and completes the debrief.
4. User selects “I shared an OTP” and receives the right action plan.
5. User uploads a valid screenshot and gets extracted text or an understandable extraction failure.
6. User submits a malformed/unsupported URL and sees a safe error.
7. User clears an investigation and confirms that content is not retained in the active UI.
8. User navigates primary workflows using keyboard only.

### 13.2 Benchmark dataset

Create a small, documented, labelled test corpus. Target 150–200 cases if time permits, balanced across suspicious and legitimate content.

Suggested split:

- Phishing/credential requests.
- Fake job/upfront fee.
- Banking/KYC/UPI.
- Investment/guaranteed returns.
- Authority/digital arrest.
- Fake delivery/e-commerce.
- Tech-support/remote access.
- Social engineering.
- Legitimate messages that contain words such as “urgent,” “payment,” “account,” or “verify.”
- Ambiguous/incomplete examples.

Use synthetic or legally usable data. Do not include real victim details, live credentials, or active malicious links.

For every case, label:

- Ground-truth class (suspicious / legitimate / ambiguous).
- Scam category if relevant.
- Evidence spans.
- Expected action guidance.
- Whether confidence should be limited by missing context.

### 13.3 Metrics

Report at minimum:

- Precision.
- Recall.
- F1 score.
- False-positive rate on legitimate samples.
- Confusion matrix.
- Results by category, not only overall.
- Latency p50 and p95.
- Provider failure rate.
- Evidence-grounding validity rate.

Do not invent metrics or claim accuracy without running the benchmark. Record dataset version and run date. Keep the final test set separate from prompt/rule tuning where feasible.

### 13.4 Quality tools

Use compatible tools for the actual repository:

- Frontend: ESLint, TypeScript strict checks, Prettier, Vitest, Testing Library, Playwright.
- Backend: Ruff, pytest, optional mypy/pyright, pip-audit or equivalent dependency audit.
- Security: secret scanner, dependency vulnerability check, static checks, manual SSRF/prompt-injection review.
- CI: install, lint, type-check, unit tests, build, and selected integration tests on pull requests.

Do not silence lint/type errors with broad ignores. Explain any unavoidable exception.

---

## 14. Accessibility and inclusive design

Target **WCAG 2.2 AA** as the implementation goal.

Requirements:

- Full keyboard access for navigation, tabs, dialogs, evidence markers, scenario cards, and forms.
- Visible focus indicators and logical focus order.
- Semantic headings, landmarks, labels, buttons, lists, and dialogs.
- Correct accessible names for all interactive icons and controls.
- Status announcements for analysis loading, completion, and errors using appropriate live regions.
- Contrast that meets WCAG AA; do not convey risk only through colour.
- Pair risk colours with text labels and icons.
- Text alternatives for diagrams and graph visualisations.
- A list/timeline alternative to graph-only Scam DNA.
- Reduced-motion support.
- Touch targets sized for mobile use.
- No time-critical challenge that prevents users from completing the activity.
- Clear language and short paragraphs.
- Language metadata (`lang`) updated for translated content where practical.
- Test zoom/reflow, narrow widths, and browser text scaling.
- Test with keyboard, a screen reader where available, and automated accessibility checks; automated scans alone do not prove accessibility.

---

## 15. Efficiency, reliability, and graceful degradation

- Run cheap deterministic parsing/rules before calling Gemini.
- Skip Gemini only when a rule-only result is sufficient and the system can still explain it; otherwise use the model for context.
- Avoid repeated model calls for the same analysis.
- Set explicit per-provider timeouts and limited retries with exponential backoff/jitter for transient failures.
- Do not retry invalid input, auth errors, or permanent provider errors.
- Cache external reputation lookups with an appropriate bounded TTL; avoid caching raw user messages.
- Use request IDs and cancellation where feasible.
- Limit parallel model requests and image/OCR concurrency.
- Return partial results when safe and useful, clearly indicating unavailable components.
- If Gemini fails, return deterministic findings plus a provider-unavailable limitation where sufficient; otherwise return inconclusive.
- If URL reputation fails, show local structural analysis separately.
- If OCR fails, invite the user to paste the text.
- Keep the UI functional even when a secondary feature such as Scam Radar is unavailable.
- Avoid expensive 3D assets, heavy chart packages, and unnecessary infrastructure during the MVP.

---

## 16. Deployment plan — Vercel frontend + Render backend

### 16.1 Deployment topology

```text
User browser
   |
   | HTTPS
   v
Vercel — React/Vite frontend (static build)
   |
   | HTTPS requests to VITE_API_BASE_URL
   v
Render — FastAPI web service
   |
   +--> Gemini API (server-side key)
   |
   +--> URL reputation provider (server-side key, if enabled)
   |
   +--> Optional PostgreSQL (only if persistence is justified)
```

### 16.2 Vercel frontend

- Connect the Git repository to Vercel.
- Set the project root directory to `frontend/`.
- Select the Vite framework preset if the app uses Vite.
- Build command should match the actual package manager, normally `npm run build`.
- Output directory: `dist` for a standard Vite production build.
- Add `VITE_API_BASE_URL=https://<your-render-service>.onrender.com` to the relevant Vercel environments.
- Configure Local, Preview, and Production values appropriately.
- If using React Router history fallback in a Vite SPA, add a Vercel rewrite to `/index.html` only if required by the actual routing setup.
- Test deep links, refreshes, and query strings on preview deployment.
- Never configure `GEMINI_API_KEY` or threat-intelligence secret as a frontend environment variable.

Example SPA fallback, only if needed:

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ]
}
```

### 16.3 Render backend

- Create a Render Web Service connected to the repository.
- Set the root directory to `backend/` if the service supports the monorepo root setting.
- Runtime: Python 3 using the version supported by the project's dependencies.
- Build command: `pip install -r requirements.txt` or the project's chosen locked dependency command.
- Start command should reference the actual FastAPI import path and bind to all interfaces, for example:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

- If the existing app uses `main.py` at the root, adjust the import path accordingly after inspection.
- Configure health check path as `/health/ready` if supported.
- Configure backend secrets in Render Environment settings, not in source files.
- Set `FRONTEND_ORIGINS` to exact approved Vercel production and development origins.
- Check logs after deployment; logs must not contain private submitted content or secrets.
- Do not rely on local Render filesystem for durable data. If persistence is needed, use a managed database or object store with explicit retention and access controls.
- Confirm whether the selected Render plan sleeps/spins down or has resource constraints; test cold-start behaviour and explain it in the demo if relevant.

### 16.4 Environment variable matrix

| Variable | Where | Secret? | Notes |
|---|---|---:|---|
| `VITE_API_BASE_URL` | Vercel frontend | No | Public API base URL only |
| `GEMINI_API_KEY` | Render backend | Yes | Never expose to browser |
| `GEMINI_MODEL` | Render backend | No/low sensitivity | Configurable model name |
| `THREAT_INTEL_PROVIDER` | Render backend | No | `none` until configured/tested |
| `GOOGLE_SAFE_BROWSING_API_KEY` | Render backend | Yes | Only if usage terms are appropriate |
| `DATABASE_URL` | Render backend | Yes | Only if database used |
| `FRONTEND_ORIGINS` | Render backend | No | Exact comma-separated allowlist or structured config |
| `MAX_TEXT_CHARS` | Render backend | No | Validated positive integer |
| `MAX_UPLOAD_BYTES` | Render backend | No | Validated positive integer |
| `RATE_LIMIT_ENABLED` | Render backend | No | Environment-specific toggle |
| `LOG_LEVEL` | Render backend | No | Avoid debug logging of input payloads |

### 16.5 CORS deployment verification

Test:

- Local frontend origin is accepted in development.
- Deployed Vercel origin is accepted.
- Unapproved origin is rejected.
- Preflight `OPTIONS` requests work for required methods/headers.
- No credentials are enabled unnecessarily.
- API URL uses HTTPS in production.

### 16.6 Deployment workflow

1. Run local lint, type checks, tests, and frontend build.
2. Run backend tests and start service locally.
3. Push a feature branch and create a preview deployment.
4. Test the preview frontend against a non-production/staging backend if available.
5. Verify environment variables and CORS.
6. Test health endpoint, text analysis, URL analysis, upload, Scenario and Safety Coach flows.
7. Review Render logs and Vercel build output.
8. Promote/deploy production only after checks pass.
9. Record deployed frontend and backend URLs in project docs.
10. Keep rollback path via previous successful deployment/commit.

---

## 17. Suggested environment examples

### `frontend/.env.example`

```env
VITE_API_BASE_URL=http://localhost:8000
```

Do not add any provider secrets here.

### `backend/.env.example`

```env
APP_ENV=development
APP_VERSION=0.1.0
GEMINI_API_KEY=
GEMINI_MODEL=
THREAT_INTEL_PROVIDER=none
GOOGLE_SAFE_BROWSING_API_KEY=
DATABASE_URL=
FRONTEND_ORIGINS=http://localhost:5173
RATE_LIMIT_ENABLED=true
MAX_TEXT_CHARS=20000
MAX_UPLOAD_BYTES=8388608
LOG_LEVEL=INFO
```

The app must start in a clearly labelled demo/degraded mode without secrets if practical. In this mode, use deterministic rules and curated demo scenarios; never pretend a live Gemini or reputation check occurred. Show the capability status honestly.

---

## 18. Error, ambiguity, and edge-case catalogue

Implement and test at least the following categories.

### Input edge cases

- Empty input, whitespace-only input, emoji-only input.
- Extremely long text, repeated characters, malformed Unicode, null bytes/control characters.
- Mixed languages, transliterated text, code-switching, spelling errors, slang, screenshots with multiple languages.
- Legitimate message containing words like “urgent,” “verify,” “payment,” or “account.”
- Scam text with no obvious trigger words.
- Ambiguous content lacking sender/context.
- Duplicate input and repeated submit clicks.
- Unsupported format, corrupt image, incorrect file extension, MIME mismatch.
- Image with no text, tiny text, rotated text, blur, screenshot cut-off, multiple messages, or large dimensions.
- Very large or malformed URL, IDN/punycode, Unicode lookalike, trailing dot, unusual port, user-info, encoded separators, shortener, IP literal, fragments, query parameters containing secrets.
- Malformed email headers, giant `.eml`, nested/encoded content, suspicious attachment names.

### Model/provider edge cases

- API key missing/invalid.
- Model unavailable or model name invalid.
- Rate limit / quota exceeded.
- Timeout, connection reset, provider 5xx.
- Safety block.
- Empty model response.
- Malformed JSON or schema-invalid JSON.
- Unsupported enum/category.
- Evidence quote not present in source.
- Evidence offsets outside source bounds.
- Repeated/contradictory findings.
- Model falsely says “safe” or fabricates a URL/reputation result.
- Prompt injection in plain text, email, OCR, and retrieved content.
- External reputation service timeout, no match, match, quota, or changed response format.

### User/session edge cases

- User cancels or navigates away during analysis.
- Browser refreshes during a request.
- Multiple tabs run investigations.
- Slow or intermittent network.
- User clears data while processing.
- Share API unsupported or denied.
- Clipboard permission denied.
- Screen reader and keyboard-only use.
- Narrow mobile view and browser zoom.

### Safe expected behaviour

- Reject invalid/oversized inputs with clear messages.
- Never crash the whole app for a failed optional provider.
- Never convert an incomplete analysis into “safe.”
- Never expose private input in errors/logs.
- Never automatically visit a submitted suspicious URL.
- Never show a fabricated clue, evidence quote, or provider match.
- Never collect an OTP, password, PIN, or full card number.
- Preserve the ability to access static awareness content when backend is offline.

---

## 19. Implementation phases and exit criteria

### Phase 0 — Repository reconnaissance and contracts

Tasks:

- Inspect existing project and Git status.
- Identify current app stack and working features.
- Map current code to this plan; do not replace functional code without cause.
- Write/confirm API contract and shared enums.
- Define component/service ownership for parallel work.
- Create a baseline run/test/build record.

Exit criteria:

- Existing structure is documented.
- No user changes have been discarded.
- Frontend/backend contract is agreed before major parallel coding.

### Phase 1 — Product shell and local development

Tasks:

- Build navigation, home, investigate form, report shell, responsive layout, error/loading/empty states.
- Build FastAPI app, configuration, CORS, health endpoints, error envelope, request IDs.
- Add `.env.example` files and safe demo mode.

Exit criteria:

- Frontend and backend start locally.
- Frontend can call backend health/meta endpoints.
- No secrets required to render the app shell.

### Phase 2 — Core deterministic detector

Tasks:

- Implement input validation, normalisation, taxonomy, rules, evidence spans, risk engine, confidence, and report schema.
- Build initial labelled synthetic dataset and unit tests.

Exit criteria:

- Rule engine produces stable, explainable signals.
- Legitimate keyword-only samples do not all get flagged.
- Findings point to real evidence.

### Phase 3 — Gemini contextual analysis

Tasks:

- Implement provider adapter, structured response schema, prompt-injection containment, output validation, timeouts, and fallback paths.
- Add provider mocks and adversarial tests.

Exit criteria:

- Valid, schema-conforming response for supported cases.
- Provider outage or bad response produces safe degradation.
- The model cannot trigger arbitrary tools/network access.

### Phase 4 — Signature investigation UX

Tasks:

- Implement Scam Decoder Lens.
- Implement Scam DNA timeline/evidence board.
- Implement ScamScene scenario engine and at least three cases.
- Add mobile and accessible alternatives.

Exit criteria:

- Visitors can finish a full sample investigation without a live API key.
- All evidence links to real scenario content.
- Keyboard path is usable.

### Phase 5 — URL, screenshot, and email support

Tasks:

- Add URL parser and reputation adapter, with disclosure and no arbitrary fetch.
- Add safe image/OCR pipeline.
- Add email parsing and header limitations.

Exit criteria:

- Each input type has its own validation and error cases.
- External provider and extraction status are visible.
- No arbitrary URL is opened by backend.

### Phase 6 — Safety Coach, Family Relay, and Awareness Lab

Tasks:

- Implement deterministic exposure-response map.
- Add language-aware, simple explanations.
- Add privacy masking and share preview.
- Add branching learning challenges.

Exit criteria:

- OTP/payment/remote-access situations return the correct priority guidance.
- Share output does not leak sensitive identifiers by default.
- Training content never requests real secrets.

### Phase 7 — Quality, security, and accessibility hardening

Tasks:

- Complete test suite and benchmark evaluation.
- Fix false positives, invalid evidence, UI overflow, keyboard/focus issues, and provider errors.
- Run secret scan, dependency scan, security test matrix, and browser tests.

Exit criteria:

- All required checks pass or documented exceptions are accepted.
- Metrics are measured and honestly recorded.
- No known critical/high security issue remains unaddressed for the hackathon demo.

### Phase 8 — Vercel/Render deployment and demo readiness

Tasks:

- Configure Vercel frontend and Render backend.
- Configure environment variables and CORS.
- Test production URLs and all primary journeys.
- Prepare demo cases and a 2–3 minute narrative.

Exit criteria:

- Public frontend and backend are working.
- No secrets are exposed in frontend assets or Git history.
- Core journeys work on desktop and mobile.
- Demo gracefully handles missing optional provider credentials.

---

## 20. Parallel CLI session strategy

Parallel work should speed up development without causing agents to overwrite the same files or make incompatible assumptions.

### Recommended team: one coordinator + three implementation sessions

Use four total sessions if the CLI supports parallel agent sessions. If it does not, use four terminal/CLI sessions with the same strict ownership boundaries.

#### Session 0 — Lead architect / integrator (main CLI session)

Owns:

- Initial repository inspection.
- This plan and API contract.
- Shared types/enums and integration decisions.
- Root documentation, environment examples, deployment configuration, and final integration.
- Cross-agent task assignment and merge/review.

Must not ask all agents to edit the same shared files. Approves contract changes before implementation agents adopt them.

#### Session 1 — Frontend experience agent

Owns only `frontend/`.

Tasks:

- Inspect and preserve existing frontend.
- Build design system and responsive pages.
- Implement Home, Investigate, report, Scam Decoder, Scam DNA, ScamScene, Safety Coach, Awareness Lab, and Family Relay in priority order.
- Use typed API client and mock responses until backend integration is ready.
- Write frontend unit/component tests.

Must not edit backend code or independently redefine API schemas. If a contract gap is found, send it to Session 0.

#### Session 2 — Backend/AI agent

Owns only `backend/`.

Tasks:

- Build/extend FastAPI services and API contracts as agreed.
- Implement schemas, deterministic detection, Gemini adapter, evidence validator, risk engine, URL intelligence adapter, image/email input handling, and Safety Coach.
- Add backend unit/integration tests.
- Provide example responses and error codes to Session 0/Session 1.

Must not edit frontend code or change the agreed public schema without approval.

#### Session 3 — QA, security, and evaluation agent

Owns test data, test suites, and security/quality reports. It may edit `frontend/` or `backend/` only when explicitly assigned a specific test file or isolated fix; otherwise it should report findings to the owner.

Tasks:

- Create labelled synthetic benchmark cases.
- Create adversarial prompt-injection and URL/upload edge cases.
- Write Playwright end-to-end tests and backend integration tests where ownership is agreed.
- Review CORS, secrets, SSRF, uploads, logging, accessibility, and failure modes.
- Measure precision/recall/FPR/latency once the system is integrated.

### Parallelisation sequence

Do not launch all agents with vague prompts at the same time.

1. **Sequential setup:** Session 0 inspects the repo, confirms structure, and writes the API contract, enums, expected commands, and ownership map.
2. **Parallel implementation:** start Sessions 1, 2, and 3 using the frozen contract. Frontend can use mocks; backend can use sample fixtures; QA can create test data and test plans.
3. **Contract-change protocol:** any schema/route change must be proposed to Session 0 with impact analysis. Update the shared contract first, then notify all owners.
4. **Integration checkpoints:** integrate after the frontend shell, core backend endpoint, and first full sample case. Do not wait until every feature is complete.
5. **Quality pass:** Session 3 runs the integrated suite and provides defects ranked by severity. Feature owners fix their own defects.
6. **Release review:** Session 0 verifies build, deploy configuration, demo journey, and final checklist.

### Shared workspace vs Git worktrees

- If all sessions share one working directory, enforce strict folder ownership: frontend agent edits only `frontend/`; backend agent edits only `backend/`; QA edits agreed test locations; coordinator owns root files/contracts. Do not have two agents edit the same file simultaneously.
- If the CLI supports isolated worktrees, use one branch/worktree per agent, require each agent to commit focused changes, and integrate through the coordinator. Avoid simultaneous merges of large refactors.
- Do not let agents independently run destructive cleanup, dependency upgrades, or broad formatters across the whole repository.
- Limit active agents to the four defined sessions. More agents will likely increase integration overhead rather than reduce development time.

### Agent prompt template

Every sub-agent must receive:

- Product context and the six judging criteria.
- Its exact owned directories/files.
- The agreed API contract version.
- What it must not edit.
- Definition of done and required tests.
- Instruction to inspect before editing and preserve existing code.
- Instruction to report files changed, commands run, test outcomes, unresolved issues, and assumptions.

---

## 21. Main CLI operating instructions

The main CLI agent should work in controlled iterations:

1. Inspect, do not code immediately.
2. Write a short current-state inventory.
3. Identify blockers and unknowns without asking the user questions that the repository can answer.
4. Establish a working local run path.
5. Define/freeze contracts.
6. Delegate bounded tasks.
7. Implement one vertical slice end-to-end (input → backend → response → visible UI → tests) before adding every feature.
8. Run tests after each integration.
9. Fix root causes rather than masking failures.
10. Do not announce completion unless the app has actually been run and verified.

### Build a vertical slice early

The first complete slice should be:

- User pastes a fake job-offer message.
- Frontend validates and submits it.
- Backend detects explicit upfront fee and urgency indicators.
- Gemini contextual analysis may supplement with validated findings if configured.
- Response provides score/status, separate confidence, exact evidence, Scam DNA stages, and next steps.
- Frontend renders interactive Decoder Lens and report.
- Unit and Playwright tests verify the journey.

Use a deterministic fixture in automated tests; do not make tests depend on live model calls or external reputation APIs.

---

## 22. Definition of done for each feature

A feature is complete only when:

- It solves a stated user problem and aligns with the hackathon theme.
- It has loading, empty, validation, error, timeout, and responsive states where relevant.
- It has keyboard-accessible controls and meaningful accessible names.
- It uses typed, validated input/output contracts.
- It does not expose secrets or log private content.
- It has unit tests and at least one relevant integration/E2E test where appropriate.
- It has no known critical/high severity issue left unexplained.
- It is documented and works from the actual project setup instructions.
- It does not pretend unavailable capabilities are live.

---

## 23. Final acceptance checklist

### Product and problem alignment

- [ ] User can analyse suspicious text/message.
- [ ] User can analyse a URL without backend browsing it.
- [ ] User can submit a supported screenshot/image.
- [ ] User can analyse email content with clearly stated header limitations.
- [ ] Report gives understandable risk/status and separate confidence.
- [ ] Report explains why content appears risky using verified evidence.
- [ ] Report gives clear, actionable next steps.
- [ ] Scam DNA is grounded in evidence.
- [ ] ScamScene has at least three complete fictional cases.
- [ ] Scam Decoder Lens works with keyboard and touch.
- [ ] Safety Coach covers click, credential, OTP, payment, and remote-access exposure.
- [ ] Family Relay masks private data by default.
- [ ] Curated examples are clearly labelled and not represented as live intelligence.

### Code quality

- [ ] Existing code was inspected and preserved where valid.
- [ ] Frontend and backend modules have clear responsibilities.
- [ ] API schemas are consistent across Python and TypeScript.
- [ ] Lint/type checks pass.
- [ ] Environment examples and setup instructions are current.
- [ ] No unexplained dead code, debug prints, or placeholder features remain.

### Security

- [ ] No secrets in Git, frontend build, client source, logs, or screenshots.
- [ ] `.env` is ignored; `.env.example` contains placeholders only.
- [ ] Prompt-injection tests pass for text, email, and image/OCR inputs.
- [ ] No arbitrary submitted URL is fetched by the backend.
- [ ] Upload size/type/signature/dimension checks are enforced server-side.
- [ ] XSS and unsafe rendering tests pass.
- [ ] CORS is restricted to known origins.
- [ ] Rate limits and request limits are enabled/configured.
- [ ] Raw user content is not persisted by default.
- [ ] Error messages do not expose internal details.

### Efficiency and reliability

- [ ] Model calls are bounded and not repeated unnecessarily.
- [ ] External APIs have timeouts and graceful failure paths.
- [ ] UI supports cancellation or safe retry where practical.
- [ ] Static educational content works if the backend is offline.
- [ ] Latency is measured and recorded.

### Testing

- [ ] Backend unit tests pass.
- [ ] Frontend component tests pass.
- [ ] API integration tests pass with mocked providers.
- [ ] Playwright main journeys pass.
- [ ] Benchmark metrics are computed from labelled data.
- [ ] False positives and ambiguous cases are reviewed.
- [ ] Security edge-case matrix is exercised.

### Accessibility

- [ ] Keyboard-only main journey is possible.
- [ ] Focus states and order are visible/logical.
- [ ] Screen-reader labels/status announcements exist.
- [ ] Colour is never the only risk indicator.
- [ ] Reduced motion is respected.
- [ ] Mobile and zoom/reflow checks pass.
- [ ] Scam DNA has a textual alternative to the visual board.

### Deployment

- [ ] Vercel builds from `frontend/` successfully.
- [ ] Render starts FastAPI from `backend/` and binds to `$PORT` on `0.0.0.0`.
- [ ] Production CORS allows the intended Vercel origin only.
- [ ] Environment variables are configured in the hosting dashboards.
- [ ] Health endpoints work.
- [ ] Deep links and refreshes work on Vercel.
- [ ] Deployed text analysis and interactive scenarios work.
- [ ] No secrets appear in deployed frontend assets.
- [ ] Deployment URLs and rollback notes are documented.

---

## 24. Demo narrative for judges

Prepare a short, repeatable demonstration:

1. Open the homepage and show both direct investigation and mission entry points.
2. Start with a fictional but realistic-looking fake job message.
3. Show a risk assessment with separate confidence and evidence markers.
4. Click highlighted evidence and explain the exact manipulation technique.
5. Open Scam DNA and show the attack sequence.
6. Switch to ScamScene and let the judge inspect a separate case or make one safe decision.
7. Show Safety Coach for a user who has shared an OTP or paid money.
8. Show Family Safety Relay producing a simple-language warning.
9. Briefly show the testing/benchmark evidence, security controls, and the Vercel + Render deployment.

Do not use real victim messages or real personal data in the demo. Do not claim a model or API was used if the demo ran on a fixture. Be transparent about demo mode and external-provider availability.

---

## 25. Required project documentation and outputs

The implementation should leave the repository with:

- `README.md` with project overview, feature list, architecture, local setup, test commands, and deployment notes.
- `docs/PRODUCT_SPEC.md` or this plan copied into project docs.
- `docs/API_CONTRACT.md` with routes, enums, request/response examples, error codes, and version.
- `docs/SECURITY.md` with threat model, data handling, URL policy, upload policy, and secrets management.
- `docs/TESTING.md` with commands, benchmark methodology, dataset labels, and latest measured results.
- `docs/DEPLOYMENT.md` with Vercel/Render steps and environment variables.
- `.env.example` files with placeholder values only.
- Frontend and backend automated tests.
- A synthetic labelled test dataset.
- Optional `render.yaml` and `vercel.json` only when appropriate to the actual setup.
- A short `docs/DEMO_SCRIPT.md` for the judging presentation.

---

## 26. Official reference documentation

Use current official documentation and verify it again before deployment because API versions, pricing, quotas, and terms can change.

- Render FastAPI deployment: https://render.com/docs/deploy-fastapi
- Render web services: https://render.com/docs/web-services
- Render environment variables and secrets: https://render.com/docs/configure-environment-variables
- Vercel Vite framework deployment: https://vercel.com/docs/frameworks/frontend/vite
- Vercel CLI deployments/environments: https://vercel.com/docs/projects/deploy-from-cli
- Gemini API getting started / structured output: https://ai.google.dev/gemini-api/docs/get-started
- Gemini safety settings: https://ai.google.dev/gemini-api/docs/safety-settings
- Google Safe Browsing API reference and usage restrictions: https://developers.google.com/safe-browsing/reference/rest
- OWASP GenAI prompt injection: https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- OWASP SSRF Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
- OWASP File Upload Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- WCAG 2.2 quick reference: https://www.w3.org/WAI/WCAG22/quickref/

---

## Final instruction

Optimise for a complete, trustworthy, memorable product—not the largest number of features. SCAMTRACE wins by making one suspicious message feel like a real investigation, then turning the findings into understandable and safe action. Build the core end-to-end, validate it, and only then expand.
