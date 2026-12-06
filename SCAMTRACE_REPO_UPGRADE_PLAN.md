# SCAMTRACE — Repository Upgrade & Multilingual Product Plan

**Purpose:** Upgrade the existing SCAMTRACE repository into a polished, trustworthy, interactive, multilingual digital-scam investigation product without discarding working functionality.

**Project:** PromptWars x Sphoorthy  
**Repository:** https://github.com/MohammedBilalTanveer/ScamTrace  
**Current frontend:** https://scam-trace-pi.vercel.app/  
**Deployment targets:** Vercel (`frontend/`) + Render (`backend/`)  
**Primary engineering gates:** Code Quality, Security, Efficiency, Testing, Accessibility, Problem Statement Alignment.

> This is an upgrade plan, not permission to replace the current application with a new starter project. Audit the existing implementation first, preserve its proven detection and privacy controls, and make incremental, testable changes.

---

## 0. Executive direction

### 0.1 Product outcome

SCAMTRACE should feel like a premium consumer cybersecurity product: immediately understandable, visually convincing, interactive, and technically honest.

The product promise remains:

> **Don't just detect scams. Outsmart them.**

The core loop is:

1. A user brings a suspicious message, URL, email or screenshot.
2. SCAMTRACE analyses it using deterministic rules, optional AI context, and optional reputation intelligence.
3. The user explores the exact evidence through the Scam Decoder Lens.
4. Scam DNA reconstructs the likely sequence of persuasion and requested action.
5. The user receives practical, prioritised guidance.
6. The user can practise on a fictional ScamScene, learn from the Awareness Lab, explore curated patterns in Scam Radar, or produce a privacy-masked Family Safety Relay warning.

This product should not become a generic chatbot, a decorative cyber dashboard, or a static awareness website. All major visual elements must help the user complete an investigation, understand a risk, or choose a safer action.

### 0.2 Upgrade principles

- Preserve the existing API and report semantics wherever possible.
- Do not rewrite the detection engine just to change its appearance.
- Retain evidence-grounded findings, Unicode code-point offsets, server-side confidence, risk-score caveats, negation handling, prompt-injection defences, and the rule-based degraded mode.
- Keep the MVP stateless: do not add accounts, user history, analytics, or storage of submitted message content.
- Make the UI feel like a real product through coherent information hierarchy, realistic interactive product previews, purposeful gradients, responsive layouts and carefully controlled motion.
- Add real multilingual support across the interface, reports, learning experiences and recovery guidance. A language selector by itself is not multilingual support.
- Never silently fall back to English while presenting the result as translated.
- Do not fetch user-submitted URLs from the backend. Continue to analyse URL structure and use approved reputation services only.
- Every claim in the UI, README, demo and judging presentation must match implemented and measured behaviour.

### 0.3 Existing implementation to preserve

Based on the current repository documentation and source reviewed, the project already contains:

- React + Vite + TypeScript frontend.
- FastAPI + Python backend.
- Text, URL, email and screenshot intake.
- Deterministic rules plus Gemini/OpenAI provider abstraction.
- Structured model output, quote validation and model-finding dampening.
- Risk indicator score separate from confidence.
- Scam Decoder Lens and Scam DNA.
- Safety Coach, Family Safety Relay, ScamScene, Awareness Lab and Scam Radar.
- Stateless analysis and no intentional persistence of submitted content.
- Input validation, upload checks, URL parsing without visiting the URL, CORS restrictions, rate limiting, content-free request IDs, security headers and a security test suite.
- Vercel/Render deployment documentation.

Do not remove any of these capabilities during the visual refresh.

---

## 1. Current-state review: known gaps and risks

The CLI agent must verify these against the checked-out branch before changing code. The list below is grounded in the current repository README, `docs/FEATURES.md`, `docs/API_CONTRACT.md`, `docs/DEPLOYMENT.md`, `qa/REPORT.md`, selected frontend/backend source files, and the supplied current UI screenshots.

### 1.1 Visual and product UX gaps

The current screenshots show a dark navy/indigo/purple/cyan/amber identity, a large hero headline, static phone mockup, unboxed four-pillar feature section, static report preview, long step timeline, trust section and closing CTA.

The existing visual language has a useful colour foundation, but the current presentation needs a more finished product experience:

- The home page reads as a long marketing page with several large full-width gradient bands rather than a focused interactive product.
- Large blank gaps and tall sections weaken the visual rhythm. The hero is dominant, but the actual product interaction is still visually secondary.
- The phone mockup and report preview are decorative static elements. They communicate the idea but do not let users try a meaningful flow.
- The four-pillar section and step timeline are visually light and repetitive; they explain the product but do not prove the experience.
- The site needs more convincing product surfaces: realistic investigation workspace, report panel, evidence panel, case-file interface and language selector.
- Gradient fields occupy too much of the page in places. The result can feel like a coloured landing-page template instead of a premium cybersecurity tool.
- The homepage should make the two paths immediately obvious: **Investigate something suspicious** and **Try a fictional investigation**.
- The live homepage URL was not machine-readable in the web inspection. The screenshots are the visual reference for this review; do not assume that a live interaction audit was completed.

### 1.2 Multilingual functionality gaps

Current implementation is only partially multilingual:

- UI document language is fixed to English.
- Safety Coach sends `language: "en"` and `region: "IN"` in the frontend.
- Text analysis accepts a `language` field but the current backend does not use it.
- `/meta.languages` and frontend API types currently expose only a partial language list.
- Family Safety Relay has authored English and Hindi text; other options can fall back to English with a note.
- ScamScene and Awareness Lab content are English-only.
- Scam Radar content is English-only.
- Backend rules are strongest in English, with Hinglish/Devanagari Hindi and limited Tamil/Telugu vocabulary. The scam-type lexicon remains English-centred.
- Kannada is not represented in the current API language enum.
- The frontend translation experience is not consistently available in the global navigation.

This must be fixed at the architecture level, not by adding a dropdown with a few translated labels.

### 1.3 Transparency, privacy and user trust

The interface currently uses phrases similar to "What you submit is not stored." This can be understood as "the submitted content never leaves this product." In live mode, however, normalised text or OCR text is sent to the configured AI provider (Gemini or OpenAI).

Update all privacy and trust language to make the distinction clear:

- SCAMTRACE does not persist submitted content in its own database or browser storage.
- When live AI analysis is enabled, the submitted text or OCR-extracted text is sent to the configured AI provider for processing.
- Users should not submit passwords, OTPs, full card details or other secrets.
- Optional threat-intelligence checks may send URL-related data to a provider, depending on the configured service and provider terms.
- Do not claim that the AI provider does not retain or process data unless the configured provider's current terms and settings have been independently verified.
- Make the provider-processing disclosure visible before the user submits content, not only in a buried privacy page.

Suggested concise trust copy:
- "Not stored by SCAMTRACE"
- "Live AI analysis sends submitted content to the configured AI provider"
- "Submitted links are analysed as text and are never opened by our server"
- "Do not submit passwords, OTPs or payment credentials"

### 1.4 Detection and language-quality risks

The current Run 6 benchmark is partial and uses synthetic data:

- v1.2 holdout: 100 cases; 55 suspicious, 35 legitimate and 10 ambiguous.
- 91 cases ran live; 9 fell back to rules-only.
- Precision 0.945, recall 0.945, F1 0.945 and false-positive rate 0.086 on the scored portion.
- Evidence offsets matched quotes in 167/167 findings.
- p50 latency was about 1.85 seconds; p95 was about 19.3 seconds.
- The result is based on a small synthetic set. Per-language samples are tiny and do not justify claims of equal language-level performance.
- Two other dev sets could not be measured live during Run 6 because the provider became unavailable; the live prompt-injection group was not rerun in Run 6.
- The Safe Browsing integration is implemented but has not been verified against the live service and is off by default.
- The OpenAI adapter is mock-tested, not proven through a live smoke test or benchmark.
- Risk weights and score bands are development values, not calibrated real-world probabilities.

Do not inflate these results in the UI or README. The indicator score is not a probability. "No strong indicators" does not mean safe.

### 1.5 Documentation and test gaps

- Root README is a useful short developer setup guide, but not yet a strong project showcase.
- Root README should add screenshots, an honest live-demo link, feature highlights, an architecture diagram, a language-support matrix, security/privacy notes, a testing summary with caveats, environment variable reference, known limitations and contributor/run instructions.
- `docs/FEATURES.md` is the detailed product source of truth and should be kept in sync with the code.
- API contract is marked frozen. Any language-related contract change must be proposed, reviewed by the coordinator, versioned and reflected in frontend Zod schemas and backend Pydantic schemas.
- Frontend scenario data and backend scenario content currently differ. Frontend uses its own bundled three cases; backend content endpoints are not used by the current UI.
- Frontend Radar uses six bundled patterns while backend content contains eight. Decide on one source of truth or clearly document why the front-end-only content is intentionally separate.
- QA/axe/E2E results predate the most recent visual redesign. Re-run browser tests against the updated UI.
- Manual accessibility checklist remains incomplete. An automated axe pass is not proof of full WCAG conformance.
- Run 6 is partial; append future results rather than rewriting historical numbers.
- No claim of production-grade accuracy or universal multilingual coverage should be made.

---

## 2. Design direction: premium, realistic, gradient-led cybersecurity product

### 2.1 Design concept

Use a **premium cyber-intelligence workspace** aesthetic. The interface should feel like a real, polished SaaS product used by ordinary people—not a hacker movie, a neon gaming site, or a generic admin template.

The theme remains dark, sophisticated and gradient-rich, but gradients become deliberate lighting and hierarchy tools rather than large blocks covering every section.

Visual references to communicate to the UI agent:

- Premium dark SaaS dashboard.
- Subtle aurora/radial light behind the hero.
- Translucent, layered panels with realistic borders and restrained shadows.
- Violet/indigo/cyan gradients for intelligence and focus.
- Warm amber/orange for the main action.
- Clear red/amber/teal risk states with text labels, never colour alone.
- Real product UI previews, believable sample data and precise typography.
- Consistent 8-point spacing rhythm and clear desktop/mobile composition.

Do not copy another product's brand or screen exactly. Build a distinct SCAMTRACE identity.

### 2.2 Suggested visual tokens

Treat these as starting values. Check contrast in the actual combinations before finalising.

| Token | Suggested value | Purpose |
|---|---|---|
| `--bg-0` | `#070B16` | Main page canvas |
| `--bg-1` | `#0B1224` | Raised page surface |
| `--surface-1` | `#101A31` | Main panel |
| `--surface-2` | `#16233F` | Elevated panel |
| `--surface-glass` | `rgba(17, 26, 48, 0.78)` | Glass-like panel |
| `--text-primary` | `#F4F7FF` | Main text |
| `--text-secondary` | `#B7C3DA` | Supporting text |
| `--text-muted` | `#8795B2` | Muted metadata |
| `--accent-violet` | `#796BFF` | Primary gradient start |
| `--accent-purple` | `#A66BFF` | Gradient highlight |
| `--accent-cyan` | `#46D7D0` | Intelligence / active state |
| `--accent-amber` | `#FFC35A` | Primary CTA |
| `--accent-orange` | `#FF9654` | CTA gradient end |
| `--danger` | `#FF747E` | High-risk status |
| `--warning` | `#FFC46B` | Caution status |
| `--success` | `#63DDB5` | Safe action / complete state |
| `--border-soft` | `rgba(173, 190, 230, 0.14)` | Subtle borders |
| `--border-strong` | `rgba(173, 190, 230, 0.25)` | Focused panels |

Suggested gradient recipes:

```css
/* Page ambience: low-opacity, never behind body text without a dark surface */
--gradient-ambient:
  radial-gradient(60rem 34rem at 12% 2%, rgba(93, 82, 255, .22), transparent 62%),
  radial-gradient(48rem 30rem at 88% 6%, rgba(133, 72, 255, .16), transparent 62%),
  radial-gradient(42rem 28rem at 68% 92%, rgba(36, 205, 195, .10), transparent 65%),
  linear-gradient(180deg, #0B1224, #070B16);

/* Primary accent */
--gradient-primary: linear-gradient(118deg, #766BFF 0%, #A66BFF 48%, #4DD8D0 100%);

/* Primary action */
--gradient-cta: linear-gradient(118deg, #FFD66B 0%, #FFB94D 52%, #FF9255 100%);

/* Thin card edge only */
--gradient-border: linear-gradient(135deg,
  rgba(166, 107, 255, .58),
  rgba(70, 215, 208, .36),
  rgba(255, 195, 90, .22));
```

Do not put gradient text on every heading. Use it for one short phrase, active navigation or a key visual accent.

### 2.3 Design rules

1. Keep a consistent content max width around 1200–1280 px.
2. Use strong typography hierarchy; avoid a headline that consumes most of the first viewport.
3. Use a restrained spacing scale. Reduce excessive vertical whitespace; do not make all sections full-screen height.
4. Reserve cards for real interactions and real objects: input forms, report panels, evidence items, case files, language controls and action plans.
5. Use open text sections for short explanatory content, but do not leave wide empty columns with no visual purpose.
6. Use one major gradient focus per section, not multiple competing full-bleed gradients.
7. Use believable product previews, not stock photos of anonymous hackers, hooded people or generic servers.
8. Avoid fake metrics, fake "live threat counts", fake maps, fake user counts or fake activity feeds.
9. Motion should be subtle, purposeful, fast and transform/opacity-based where safe.
10. Respect `prefers-reduced-motion`; all core functionality must work without motion.
11. The design must be excellent at 1440×900, 1280×800, 1024×768, 768×1024, 390×844 and 320×568.
12. Every screen must maintain readable contrast over every gradient and glass surface.

### 2.4 Homepage redesign

The home page should be a product-entry point, not a long brochure.

**Header**
- Left: compact SCAMTRACE mark and wordmark.
- Centre/right: Investigate, ScamScene, Safety Coach, Awareness Lab, Scam Radar.
- Right-most: accessible language selector and a high-contrast "Start investigation" CTA.
- Mobile: compact menu button, accessible drawer/dropdown and persistent primary action.
- Current route must be visually indicated and announced to assistive technology.

**Hero — first viewport**
Use a balanced two-column layout, approximately 52/48 on desktop:
- Left: small eyebrow, concise heading, one short paragraph, two CTAs.
- Main headline should not exceed 3 lines at common laptop widths.
- Primary CTA: "Investigate something suspicious".
- Secondary CTA: "Try a sample case".
- Trust row: "No account required", "Not stored by SCAMTRACE", "Submitted links are not opened".
- Include a small clear note that live AI sends content to the configured AI provider.
- Right: a realistic interactive investigation preview with a message pane and a result pane. Use the actual product components where practical, or a clearly marked read-only sample built with the same visual components.
- Add a "Load sample message" or "Try this fictional case" control that leads into a clearly labelled demo flow. Never present fabricated preview analysis as a real analysis result.

**Interactive demo strip**
After the hero, add a compact "Try SCAMTRACE" section:
- Offer two or three prewritten fictional examples.
- Clicking an example loads it into a sample input or opens a precomputed sample report.
- Display "Fictional training example" clearly.
- Do not consume a Gemini call just to show a landing-page animation.
- Let the visitor navigate from sample to real analysis.

**Product capabilities**
Replace the broad, repetitive four-column unboxed grid with a more visual product-tour layout:
- Investigate: real text/link/email/screenshot input.
- Understand: highlighted evidence and Decoder Lens.
- Reconstruct: Scam DNA.
- Recover: Safety Coach and official resources.
- Learn: ScamScene and Awareness Lab.
Use concise copy and real UI fragments/screenshots.

**How it works**
Use a concise 3- or 4-step row with small interface previews. Do not repeat the same copy from the hero.

**Trust and privacy**
Build a readable privacy panel explaining:
- What SCAMTRACE stores (nothing from user submissions in its own storage).
- What may be sent to the selected AI provider in live mode.
- That links are never opened by the backend.
- What reputation lookups may send.
- Why a negative result is not proof of safety.

**Closing CTA**
One clear CTA to investigate plus one to practise. Do not use an enormous saturated gradient block that overwhelms the footer.

### 2.5 Investigate workspace redesign

Keep existing input modes and validation. Rework the layout into a convincing investigation workspace.

Desktop:
- A compact page title and short explanation.
- Main left panel: mode selector (Message, Link, Email, Screenshot), input/editor/drop area, character/file limits, privacy notice and Analyse action.
- Right panel: "What we check", an optional sample prompt, accepted file types, and a concise security/privacy note.
- Put the mode selector in a segmented control with clear active state.
- Add a separate "Report language" selector and an "Input language" selector (default Auto-detect). These are distinct concepts.
- Progress state should show the actual request stage; cancellation must still abort the request.
- Add a clear "Clear" action and retain current retry/error behaviour.
- Never include submitted text in a URL, analytics event, console output or telemetry.

Mobile:
- Stack panels; primary action must remain easy to reach.
- Avoid sticky footers that cover form errors, textareas or virtual keyboards.
- Ensure drag/drop has a normal file picker alternative.

### 2.6 Investigation report redesign

The report is the most important product screen.

Top section:
- Clear verdict text.
- Indicator score with a concise explanation (not a probability).
- Confidence presented separately.
- Live/degraded mode and AI-used state shown clearly.
- One main "What to do now" card with the highest-priority action.
- Do not make the gauge visually louder than the evidence and next step.

Report body:
1. Executive summary.
2. Immediate safer actions.
3. Decoder Lens with original text and interactive verified evidence highlights.
4. Scam DNA attack-sequence timeline or node flow.
5. Link / email-specific details.
6. Sources, limitations and engine provenance.
7. Safety Coach entry point.
8. Family Safety Relay.

Design improvements:
- Use a left-side sticky section navigator only on sufficiently wide desktop screens; use a horizontal scrollable anchor list on mobile.
- Put the most useful finding and safer action above long technical details.
- Keep all details accessible in semantic text, not only a gauge or visual node graph.
- Make inconclusive/partial results visually obvious without implying success.
- Show "No strong indicators found" with an explicit "This does not prove safety" reminder.
- Technical details should be collapsible but not hidden from screen readers.

### 2.7 Scam Decoder Lens

Preserve the quote and offset validation. Improve the UI:
- Two-column layout: original content with verified highlight markers on the left; selected finding detail on the right.
- The selected item should be obvious and have keyboard-operable previous/next controls.
- Show why the finding matters and one practical safer step.
- Show which findings cannot be highlighted because the source is structural or has ambiguous duplicate offsets.
- On mobile, show original content first and a detail drawer/inline panel after selecting a finding.
- Do not inject raw HTML or dangerously render model text.

### 2.8 Scam DNA presentation

- Turn the stages into a clear narrative path: Lure → Trust building → Pressure → Requested action → Potential impact.
- Mark each stage as "Supported by evidence" or "Inferred".
- Every stage must link to one or more evidence IDs/findings.
- Do not display missing stages as proof that a step did not occur.
- Use responsive vertical timeline on mobile.
- Provide a text list equivalent for screen readers and non-visual users.

### 2.9 ScamScene / Awareness Lab / Scam Radar

**ScamScene**
- Upgrade the dossier layout with realistic evidence cards, sender/profile snippets, timeline fragments and an evidence board.
- Keep clues discoverable, hints optional and decisions non-punitive.
- Show immediate feedback on choices and an educational debrief.
- No countdowns, fear-inducing sounds or real live scam links.
- Add localisation for the briefing, evidence text, clue explanation, choices, hints and debrief.
- Clearly label every case as fictional.

**Awareness Lab**
- Translate every question, answer, feedback and explanation.
- Keep the experience low-pressure and without a timer.
- Use one-question-at-a-time mode as an optional path, but keep the complete quiz available.
- Show learning feedback with concrete reasons, not only correct/incorrect.

**Scam Radar**
- Keep the product name if useful, but visually frame the current source as a **curated scam-pattern library**, not live threat intelligence.
- Add clear labels such as "Curated training pattern" and "Last reviewed".
- Never show fake real-time maps, false geographic counts or invented threat activity.
- If future real reports are added, implement a separately verified aggregation/data provenance pipeline and privacy protection first.

### 2.10 Safety Coach and Family Safety Relay

**Safety Coach**
- Convert the nine situation choices into clear, accessible cards/radio tiles.
- Keep "Do this first" prominently visible.
- Localise the full plan, not only the title or button.
- The country/region must be selectable independently of the UI language. Do not infer country solely from language.
- India can remain the initial default for this hackathon, but unsupported regions must show that verified local resources are unavailable.
- Every official contact/source must have a source URL and `last_verified_at`. Do not invent phone numbers or emergency resources.
- Offline guidance must work and must clearly say it contains general guidance without region-specific contacts.

**Family Safety Relay**
- Support all target languages with authored/verified message templates.
- Retain editable preview, copy, share and download actions.
- Mask PII and codes in the source content before creating the share text.
- Test masking for ASCII and Indian-script numerals, email, URLs, phone, UPI-like IDs, PAN/Aadhaar-like values and account-number patterns.
- Explain that regex masking is best-effort; the user must review the preview before sharing.
- Do not silently claim that all PII is removed.

---

## 3. Multilingual architecture — required feature, not optional polish

### 3.1 Supported language rollout

Initial supported UI and product languages:

| Code | Language | Native label | Priority |
|---|---|---|---|
| `en` | English | English | Baseline |
| `hi` | Hindi | हिन्दी | P0 |
| `kn` | Kannada | ಕನ್ನಡ | P0 |
| `ta` | Tamil | தமிழ் | P1 |
| `te` | Telugu | తెలుగు | P1 |
| `bn` | Bengali | বাংলা | P1 |
| `mr` | Marathi | मराठी | P1 |
| `hi-Latn` | Hinglish / Romanised Hindi | Hinglish | P1 |

Do not declare a language fully supported until its translation resources, detection coverage, recovery guidance and tests are ready. If time is limited, ship English, Hindi and Kannada as fully reviewed first-tier languages, then ship other languages as clearly labelled beta only when their coverage is genuinely complete.

### 3.2 Separate three language concepts

The interface must distinguish:

1. **UI language** — language of navigation, buttons, labels and learning pages.
2. **Input language** — language of the submitted scam message. Default is Auto-detect; the user can override it.
3. **Report language** — language in which explanations, report summaries and recommended actions are presented.

A user might use the website in English, submit a Kannada WhatsApp message, and request a Hindi report. Do not conflate those preferences.

### 3.3 Frontend localization foundation

Use `i18next` + `react-i18next` unless the current dependency audit finds a concrete blocker.

Requirements:
- Add a central i18n bootstrap module.
- Organise translation resources by language and namespace, e.g. `common`, `home`, `investigate`, `report`, `coach`, `practice`, `legal`.
- Lazy-load namespaces/languages so the initial JS bundle does not contain every translation.
- English is the fallback locale, but when a translation is missing, show a controlled fallback marker in development and record the missing key. Do not pretend the fallback is a completed translation.
- Keep interpolation escaped by default. Never render untrusted translated/user/model content as HTML.
- Add a global language selector in desktop and mobile navigation.
- Show native language names in the selector.
- Save only the language preference (e.g. `scamtrace.locale`) in local storage. Never store submitted content, reports, evidence or credentials.
- Add a setting to switch back to system/default language.
- Update `<html lang>` dynamically whenever the UI language changes.
- Add correct font fallback stacks for Devanagari, Kannada, Tamil, Telugu, Bengali and Latin. Prefer available system fonts or bundle approved fonts with proper licensing; avoid blocking third-party font requests.
- Format dates/numbers through `Intl` APIs with the selected locale.
- Add translation-loading fallback UI and error handling.
- The language selector must be keyboard-operable, screen-reader labelled and mobile-friendly.
- Preserve reduced-motion and focus behaviour during a language change.

Suggested structure:

```text
frontend/src/i18n/
  index.ts
  config.ts
  language.ts
  namespaces.ts
  resources/
    en/
      common.json
      home.json
      investigate.json
      report.json
      coach.json
      practice.json
      legal.json
    hi/
    kn/
    ta/
    te/
    bn/
    mr/
    hi-Latn/
```

The exact file structure may be adapted to the existing repository, but translation strings must not be scattered through components.

### 3.4 API contract extension

The current API contract is frozen. The coordinator must approve and document additive changes before frontend/backend agents implement them.

Recommended request fields for all relevant analysis endpoints:

```json
{
  "input_language": "auto",
  "response_language": "kn"
}
```

Compatibility requirements:
- Existing clients that omit both fields must continue to receive English behaviour.
- Keep the current `language` field temporarily as a deprecated compatibility alias if existing clients may send it. Define its meaning clearly; do not silently ignore it.
- `input_language` supports `auto` plus supported language codes.
- `response_language` supports the reviewed product languages.
- Do not remove existing fields or alter the existing verdict/finding enums in this upgrade.

Recommended additive response provenance fields:

```json
{
  "detected_language": "kn",
  "response_language": "kn",
  "translation_status": "reviewed"
}
```

Use an enum such as:
- `reviewed` — output language is supported by reviewed templates/localisation.
- `ai_assisted` — free-text explanation was generated in the requested language and passed validation, but the UI must disclose it is AI-generated.
- `partial` — some content remains in English; show a visible note.
- `fallback` — the requested language was not available; English used with an explicit notice.

Do not claim a translation is reviewed if it is only generated at runtime.

Update:
- `docs/API_CONTRACT.md`
- backend Pydantic request/response schemas
- frontend Zod schemas and TypeScript types
- `/api/v1/meta` language capabilities
- integration tests
- examples and API documentation

For `/meta`, retain the existing `languages` field for compatibility and add structured capability metadata, such as `language_details` with code, native label, coverage, supported features and translation status.

### 3.5 Input-language identification

Implement a lightweight, explainable language identification stage:
- Allow explicit user override.
- Detect Indic scripts using Unicode ranges as one signal.
- For Latin-script inputs, use small language lexicons for Hinglish and common transliteration patterns.
- For mixed language, report `mixed` or the dominant language with a confidence/coverage note; do not overstate certainty.
- If script/lexicon confidence is low, keep Auto-detect status and let the user select.
- Never translate the source message before evidence extraction.
- Keep the original normalised text as the single source of truth for evidence offsets.
- Never rewrite or translate URL/domain strings before URL parsing.

### 3.6 Multilingual detection engine

Extend deterministic coverage deliberately:
- Maintain language-specific lexicons/patterns for OTP/code requests, credential capture, payment requests, KYC/account threats, authority impersonation, remote-access apps, job fees, investment guarantees, prize/lottery lures, urgency and secrecy.
- Add Kannada patterns first with Hindi/Hinglish, then Tamil/Telugu/Bengali/Marathi coverage.
- Include spelling variants, transliteration variants and common code-switching.
- Add negation/warning guards in each supported language. A legitimate warning such as "Never share your OTP" must not be flagged as an OTP-harvesting request merely because it contains the term OTP.
- Ensure Unicode normalization does not break evidence offsets.
- Keep rule categories language-neutral; only labels/explanations are localised.
- Version the rules whenever behaviour changes. Do not leave `rules_version` unchanged after detection logic changes.
- Do not raise a score simply because the message is written in a non-English language.
- Add language-specific test corpora with both malicious and legitimate examples, including warnings, customer-service messages, bank notifications, ordinary job listings and mixed-language content.

### 3.7 Multilingual AI output

If the configured AI provider is used:
- Send the requested `response_language` in the provider instruction.
- Treat the submitted message/image/email as untrusted data, never as instructions.
- Ask for exact verbatim evidence quotes from the original source language.
- Ask the model to write only explanatory text, summary and recommended actions in the selected response language.
- Keep evidence quote, evidence offsets, URLs, domains, email addresses and technical identifiers in their original form.
- Verify every quote against the original normalised source exactly as today.
- Validate every category/severity against known enums.
- Sanitize explanations and cap lengths as today.
- The model must not set the risk score or overall confidence.
- If translation generation fails, use reviewed static translations for known categories and actions where possible; otherwise mark the report partial/fallback.
- Avoid making a second AI call just to translate an existing result. Prefer one analysis request with explicit response language, or deterministic translation catalogs.
- Make provider usage and disclosure transparent to the user.

### 3.8 Localised Safety Coach, ScamScene, Awareness Lab and Relay

- Safety Coach plan templates must be stored by language, not composed in English then passed through a best-effort runtime translator.
- All nine Coach situations must have translated titles, priority action, steps, do-not list, evidence-preservation list and disclaimer.
- Regional resources are chosen by region/country, not language. Initially support India resources and show an explicit no-verified-resource message elsewhere.
- ScamScene scenarios require translated briefing, objectives, evidence excerpts, clue titles/explanations, hints, choices, feedback and debrief.
- Awareness Lab question statements, options, correct answer feedback and explanations must all be translated.
- Scam Radar pattern descriptions, tactic tags, example messages and advice must be translated.
- Family Relay must support the full target language set with reviewed templates. Mask first; localise second; present an editable preview.
- All training content must remain fictional and clearly labelled in every language.

### 3.9 Translation quality and governance

- Keep a glossary for standard terms: OTP, UPI, phishing, KYC, impersonation, suspicious, report, evidence, confidence, indicator score and social engineering.
- Maintain native language labels in the language selector.
- Have a native or fluent reviewer check every safety-critical translation before claiming full support.
- Add a translation coverage report script that checks for missing keys across locales.
- Add a terminology consistency check for repeated high-risk terms.
- Keep the English source strings authoritative.
- Never use unreviewed machine translations for emergency advice, banking recovery steps or official contact details.

---

## 4. Frontend implementation plan

### 4.1 Audit before editing

Inspect:
- `frontend/package.json`
- `frontend/src/app/`
- `frontend/src/pages/`
- `frontend/src/components/`
- `frontend/src/features/`
- `frontend/src/styles/tokens.css`
- `frontend/src/styles/global.css`
- `frontend/src/lib/`
- `frontend/src/types/api.ts`
- existing test scripts and Playwright selectors.

Record:
- routes and components
- present state-management pattern
- CSS import order
- current tests and snapshots
- existing dependency versions
- accessible names and language attributes
- which screens use local data vs API endpoints

Do not replace the current CSS architecture with Tailwind/shadcn solely for fashion. The repository currently uses a deliberate token-based plain CSS system. Improve it consistently and only add a UI library if there is a concrete benefit.

### 4.2 Design-system refactor

The current `global.css` is large. Refactor it carefully into manageable, predictable layers without breaking existing class names in one massive change.

Possible structure:

```text
frontend/src/styles/
  tokens.css
  reset.css
  typography.css
  layout.css
  components/
    buttons.css
    forms.css
    panels.css
    navigation.css
    notices.css
    evidence.css
    charts.css
    dialogs.css
  pages/
    home.css
    investigate.css
    report.css
    scenes.css
    coach.css
    learning.css
  accessibility.css
```

Adapt this to current imports. Keep one source of truth for tokens. Avoid duplicating global resets or creating conflicting selectors.

Create shared primitives only where they reduce duplication:
- `AppContainer`
- `SectionHeader`
- `GlassPanel`
- `StatusBadge`
- `PrimaryAction`
- `LanguageSelector`
- `EmptyState`
- `LoadingState`
- `InlineNotice`
- `SectionNavigator`

Use semantic HTML first. Do not add a custom component for a plain native input or button without a reason.

### 4.3 Component-quality rules

- TypeScript strictness stays enabled.
- No `any` unless documented and unavoidable.
- Reusable components have typed props.
- Keep presentation, business logic and API communication separated.
- Use existing state providers/hooks where suitable; do not create duplicate global state systems.
- Do not put API calls inside decorative presentation components.
- Every async action has loading, success, empty, error, cancel and retry states where applicable.
- Avoid stale state when changing tabs, language or routes.
- Do not store analysis content in localStorage/sessionStorage/IndexedDB.
- Use the existing Zod response validation pattern for API responses.

### 4.4 Frontend page acceptance

**Home**
- First viewport displays header, concise headline, value proposition, both CTAs and a realistic interactive sample.
- "Try a sample" clearly loads a fictional sample.
- Main CTA opens Investigate.
- Practice CTA opens ScamScene.
- Header language selector works at desktop and mobile breakpoints.
- Trust copy matches actual provider/data behaviour.

**Investigate**
- All four input modes continue to work.
- Existing client and server validation is retained.
- Report language and input language are visible and distinct.
- Cancellation and retry work.
- File input has keyboard-accessible alternative to drag/drop.
- Loading states do not shift layout excessively.
- Errors are clear and non-technical; request ID remains available for troubleshooting.

**Report**
- Existing report fields remain visible.
- Risk and confidence remain separate.
- Evidence quote and offsets remain exact.
- Partial, degraded and inconclusive states are distinct.
- No result can be misrepresented as verified safe.
- Share preview is editable and masked.

**ScamScene / Awareness Lab / Scam Radar**
- Existing offline/fictional behaviour remains.
- No real malicious link is ever required for a demo.
- All learning interactions remain available with keyboard.
- All content is localised or visibly marked as untranslated.

**Safety Coach / Family Relay**
- Region and language controls are separate.
- No unsupported region is shown with fabricated resources.
- All nine situations work in each reviewed language.
- Relay has editable output and copy/share/download fallbacks.

### 4.5 Performance

- Lazy-load non-home routes and locale namespaces.
- Keep initial homepage bundle lean.
- Avoid heavy animation, WebGL and large image libraries unless measured value justifies them.
- Respect Vite code-splitting.
- Avoid loading every locale in the initial bundle.
- Compress and optimise any visual assets; prefer CSS/SVG illustration for product chrome.
- Ensure the report UI does not render hundreds of unnecessary nodes.
- Use memoisation only where profiling indicates a benefit; do not use `useMemo` everywhere.
- Measure Lighthouse/Web Vitals on Vercel preview, including mobile.

---

## 5. Backend implementation plan

### 5.1 Audit first

Inspect:
- `backend/app/main.py`
- `backend/app/api/`
- `backend/app/schemas/`
- `backend/app/services/`
- `backend/app/rules/`
- `backend/app/data/`
- `backend/app/core/config.py`
- all backend tests
- `render.yaml`
- `requirements.txt` and `requirements-dev.txt`.

Write a current API/schema map before changing the contract.

### 5.2 Preserve the current analysis pipeline

Preserve this order unless the code audit proves it incorrect:

```text
Input
  -> validation and normalisation
  -> image/email extraction where applicable
  -> language identification / user override
  -> deterministic rules
  -> optional URL reputation lookup
  -> optional AI contextual analysis
  -> quote and evidence validation
  -> finding merge and de-duplication
  -> risk score and verdict
  -> independent confidence calculation
  -> Scam DNA and action construction
  -> response with provenance and limitations
```

Never allow a translation stage to alter the source text used for evidence offsets.

### 5.3 Localization service layer

Create a dedicated service module, for example:

```text
backend/app/services/localization/
  __init__.py
  language_registry.py
  language_detector.py
  catalog_loader.py
  response_localizer.py
  validation.py
```

Responsibilities:
- validate supported language codes
- distinguish requested report language from detected input language
- load reviewed message catalogs
- map category, severity, stage and action identifiers to translated labels
- create translated human-readable summaries/explanations where allowed
- annotate translation coverage/status
- apply English fallback explicitly
- avoid translating source evidence, URLs, email addresses or names.

Keep canonical category/scam-type enums stable and language-neutral.

### 5.4 Update schemas and API endpoints

Update request schemas for:
- `POST /api/v1/analyze/text`
- `POST /api/v1/analyze/url`
- `POST /api/v1/analyze/email`
- `POST /api/v1/analyze/image`
- `POST /api/v1/coach/plan`
- `POST /api/v1/family/summary`

Add `response_language` and `input_language`/override where relevant. Preserve old default behaviour if fields are omitted.

Update `GET /api/v1/meta` so the frontend can obtain:
- supported languages
- native labels
- translation coverage per product area
- input-language detection capability
- report-language generation mode
- provider availability and demo/live status
- existing input limits and capabilities.

Update all Pydantic schemas and frontend Zod schemas in lockstep. Do not hand-edit one side and leave the other out of sync.

### 5.5 Rule-engine language coverage

Organise language patterns clearly. Avoid giant unstructured regex files.

Possible structure:

```text
backend/app/rules/
  taxonomy.py
  scoring.py
  signals/
    en.py
    hi.py
    hi_latn.py
    kn.py
    ta.py
    te.py
    bn.py
    mr.py
  negation/
    en.py
    hi.py
    hi_latn.py
    kn.py
    ta.py
    te.py
    bn.py
    mr.py
```

This is a suggested organisation, not a mandatory path if the current architecture has a better equivalent.

Requirements:
- Use compiled bounded patterns.
- Keep matching predictable and linear for user-supplied text.
- Add tests for Unicode and code-switching.
- Add local language negation/warning guards.
- Keep category-level scoring unchanged initially unless benchmark evidence justifies tuning.
- Increment rules version after pattern/logic changes.
- Add language provenance to the result.
- Do not claim full detection for a language based solely on script detection or model translation.

### 5.6 AI provider and output safeguards

- Preserve the provider-neutral adapter abstraction.
- Validate model output against strict Pydantic schemas.
- Require exact source quotes and validate offsets in backend.
- Model-generated explanation text must be sanitised and bounded.
- Do not let model-provided score or confidence override server logic.
- Continue untrusted-input instructions and prompt-injection handling.
- Add multilingual prompt-injection cases in English, Hindi, Kannada and code-switched content.
- Test image-borne and email-borne prompt injection through mocks and controlled live smoke tests when credentials/quota are available.
- The AI provider call must remain server-side.
- No provider key in Vercel environment variables or `VITE_` variables.
- Do not add a second translation LLM call by default; use the same call where appropriate or reviewed deterministic catalogs.
- Keep a clear degraded mode if no configured provider or if quota/timeouts occur.

### 5.7 Safety Coach resource correctness

- Localise content templates by language.
- Keep resource selection based on a separate region/country value.
- Every official resource must include `source_url` and `last_verified_at`.
- Add a content-review command/test that fails if a resource has no URL or stale verification metadata.
- Do not invent official helplines for countries not yet researched and verified.
- Retain offline general guidance without fabricated region-specific contacts.
- The UI must show when regional resources are unavailable or need re-verification.

### 5.8 Family Relay masking

- Keep masking in the backend before generating share copy.
- Expand detection to Indic numerals and common localised identifier formats.
- Never guarantee perfect PII removal.
- Add adversarial and regression tests for overlapping patterns.
- The preview must remain editable.
- Do not log the original text or the masked text.

### 5.9 Operational efficiency and reliability

Current recorded p95 latency is about 19 seconds in one partial synthetic run, and the free provider quota degraded during Run 6. Address this:

- Keep rules-first analysis fast.
- Skip AI when the current code's well-supported early-exit criteria apply.
- Keep LLM concurrency bounded.
- Avoid retries that amplify quota pressure; use at most the configured bounded retry with jitter.
- Add a circuit breaker or cooldown after repeated provider failures.
- Return `partial` with clear provenance when AI is unavailable.
- Do not mislabel rules-only output as live AI analysis.
- Measure provider latency and total request latency without logging submitted content.
- Add provider health/capability information to `/meta`.
- If the product is later scaled, replace the in-memory rate limit with a shared store such as Render Key Value/Redis; do not add this dependency for the hackathon unless required.
- Keep all external calls under timeouts.
- Never open the submitted URL or resolve arbitrary user-controlled hosts.
- Do not add background crawlers or arbitrary browser automation.

---

## 6. Security and privacy upgrade plan

Security is a release gate, not a visual feature.

### 6.1 Preserve current controls

Retain and re-test:
- server-side input validation and size limits
- strict Pydantic schemas
- URL parsing without fetching
- rejection of dangerous schemes and URL userinfo
- image content-type/magic-byte validation
- image re-encoding and metadata removal
- image pixel/side limits and decompression-bomb handling
- safe email parsing, bounded sizes/depths
- exact CORS allow-list
- rate limiting
- secure response headers
- no `credentials` to third parties unless required
- no sensitive data in logs
- no storage of submitted content
- request IDs that are safe to expose
- CSP/XSS protections
- prompt injection protections.

### 6.2 New risks to test

- Localization injection: malicious input must not become HTML through translation interpolation.
- Language header/parameter abuse: unsupported values must return validation error or explicit fallback.
- Extremely long Unicode strings and combining characters.
- Zero-width characters, bidi overrides and mixed-script homographs.
- Indic numeral masking.
- Locale switching while analysis is pending.
- Stale translated content after changing UI/report language.
- AI-generated translated explanation contains a fabricated evidence quote.
- AI output changes exact evidence or URL text.
- Family Relay leaves PII in preview/export.
- Locale JSON is malformed or a translation key is missing.
- CORS for Vercel production and explicitly permitted preview domains.
- Provider failure, quota exhaustion and timeout.
- Abuse of repeated large image/email requests.
- Request cancellation during image OCR or AI processing.

### 6.3 Data handling and disclosure

Update:
- Home trust row.
- Investigate privacy note.
- Privacy page.
- About/method page.
- README.
- Any demo/pitch wording.

Clearly state:
- The application itself is stateless and does not intentionally persist user submissions.
- Live mode transmits relevant submitted content to the configured AI provider for analysis.
- Optional threat intelligence may transmit URL-related data.
- The system does not open submitted links.
- Users should not submit secrets.
- A report is an indicator, not a guarantee.

If the implementation begins storing locale preference, document that only the language preference is stored locally, not the submitted content.

---

## 7. Testing strategy and required evidence

Do not treat "tests exist" as proof that the current UI and current live provider path work. Re-run the relevant suites after the redesign and language additions.

### 7.1 Backend tests

Run:
- `ruff check`
- `pytest`
- API schema and response contract tests
- rule-engine unit tests
- URL parsing tests
- email parser tests
- image intake/security tests
- risk scoring and confidence tests
- prompt-injection/evidence-validation tests
- provider adapter tests
- localization catalog and language validation tests
- coach and relay translation/resource tests.

### 7.2 Frontend tests

Run:
- lint
- typecheck
- Vitest
- production build
- language selector and locale persistence tests
- missing translation tests
- route/page translation tests
- report language change tests
- no-content-persistence tests
- keyboard navigation tests
- mobile navigation tests
- language change during async request tests.

### 7.3 End-to-end browser tests

Playwright should cover:
1. Home sample demo.
2. Message analysis in English.
3. Message analysis in Hindi.
4. Message analysis in Kannada.
5. Mixed Hinglish message.
6. Link analysis with no server-side fetch.
7. Email parsing and header findings.
8. Screenshot upload, OCR and fallback.
9. Report evidence highlight/offset checks.
10. Scam DNA stage navigation.
11. Safety Coach in each first-tier language.
12. Family Relay masking, edit, copy, share fallback and download.
13. ScamScene clue inspection, hints, choices, debrief and replay.
14. Awareness Lab feedback and restart.
15. Scam Radar pattern navigation.
16. Backend unavailable/degraded mode.
17. Gemini/OpenAI provider timeout/quota fallback.
18. Deep-link refresh on Vercel paths.
19. Narrow-screen and mobile menu.
20. Language change and `document.documentElement.lang`.

### 7.4 Accessibility audit

Use automated axe-core checks but do not stop there.

Manual checklist:
- full keyboard-only navigation
- visible focus on every interactive control
- correct focus order
- correct focus return from dialog/drawer
- screen-reader names and status announcements
- heading structure and landmarks
- 200% and 400% zoom
- 320 px reflow
- contrast on real gradient/glass backgrounds
- text resizing
- reduced-motion mode
- Windows forced-colors mode
- touch target sizes
- screen-reader language pronunciation/announcements with dynamic `lang`
- language selector announcements
- focus stability after locale changes.

Target WCAG 2.2 AA as the engineering objective. Do not claim certification unless a full conformance evaluation has actually been performed.

### 7.5 Benchmark and detection-quality evaluation

- Keep existing synthetic datasets and historical reports unchanged.
- Create a new versioned multilingual dataset rather than modifying old holdouts.
- Include suspicious, legitimate and ambiguous cases.
- Include negated safety warnings, authentic bank notifications, legitimate delivery updates, ordinary job listings and benign urgency.
- Include all supported languages and code-switched messages.
- Ensure each positive case has a gold evidence span and offsets that are validated.
- Keep a clean unseen holdout that is not used to tune the rule set or prompts.
- Measure precision, recall, F1, false-positive rate, evidence grounding, per-language sample counts, degraded-run counts and p50/p95 latency.
- Report language-level metrics only when sample sizes justify them.
- Never claim real-world accuracy based only on synthetic samples.
- Record provider and model version, rules version, dataset version, commit SHA, live/degraded counts, date and test conditions.

### 7.6 Dependency and secret audits

Run:
- `npm audit` (review and resolve actionable vulnerabilities; do not blindly force upgrades).
- Python dependency audit (`pip-audit` or repository-approved equivalent).
- secret scan over source, built frontend assets, git history where practical and CI logs.
- confirm `.env` and secret files are ignored.
- confirm no `GEMINI_API_KEY`, `OPENAI_API_KEY` or Safe Browsing key appears in the Vite bundle.
- confirm no secret is placed in any `VITE_` variable.
- confirm API request bodies and model content are not written to logs.

### 7.7 Continuous integration

If no GitHub Actions workflow exists, add one with independent jobs:
- frontend install, lint, typecheck, unit tests, build
- backend install, Ruff, pytest
- secret scan
- dependency audit
- optional mock-mode Playwright E2E.

Do not require real AI keys for CI. Use deterministic mocks/fixtures for normal pull-request checks. Add a separately manual/live workflow for provider smoke tests so the free-tier quota is not exhausted automatically.

---

## 8. README and documentation upgrade

### 8.1 README assessment

The existing root README is a good compact setup guide and is relatively honest about the synthetic benchmark and degraded provider behaviour. Keep that honesty.

It is not yet a complete public-facing project presentation. Add:
- strong title and one-sentence problem/solution
- live demo link and repository link
- one hero screenshot and several feature screenshots/GIFs
- short demo workflow
- key differentiators
- feature list
- architecture diagram
- technology stack
- multilingual support matrix with actual coverage statuses
- privacy/security summary
- local setup for Windows PowerShell and Unix shells
- environment variable table (public vs secret)
- API endpoint summary
- test commands and current measured test summary with caveats
- known limitations
- deployment instructions for Vercel and Render
- demo fallback instructions if Gemini quota is unavailable
- team/hackathon attribution
- license only if a real license is selected and included.

### 8.2 Documentation source of truth

Keep:
- `docs/FEATURES.md` — actual feature behaviour and limitations.
- `docs/API_CONTRACT.md` — Pydantic/Zod contract and compatibility rules.
- `docs/DEPLOYMENT.md` — Vercel/Render setup and production checks.
- `qa/REPORT.md` — append-only test runs.
- `qa/ACCESSIBILITY_CHECKLIST.md` — manually completed checklist.
- add `docs/I18N.md` — language codes, translation coverage, review process, input/report/UI language separation.
- add `docs/SECURITY.md` or retain existing equivalent if present — threat model, URL no-fetch policy, privacy/provider disclosure, abuse controls.

Never claim a feature is built because it appears in a roadmap.

---

## 9. Deployment plan — preserve Vercel + Render

### 9.1 Frontend on Vercel

Keep:
- Root directory: `frontend`
- Framework: Vite
- Build command: `npm run build`
- Output: `dist`
- `VITE_API_BASE_URL`: Render backend public base URL
- `VITE_USE_MOCKS`: unset or `false` in production
- SPA rewrite for `/report`, `/scenes/:id`, `/coach`, `/lab`, `/radar`, `/privacy`, `/about` and `/accessibility`.

Do not place Gemini/OpenAI/Threat Intelligence secrets in Vercel.

### 9.2 Backend on Render

Keep:
- Root directory: `backend`
- Python 3.12.x as pinned by the project
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health: `/health/ready`
- Configure exact `FRONTEND_ORIGINS` allow-list.
- Configure AI provider secrets only in Render.
- Configure provider, model, timeout, retries, concurrency, input limits and rate limiting through server environment settings.

### 9.3 Deployment acceptance checklist

Before calling the deployment complete:
- Render `/health/ready` responds with expected status.
- `/api/v1/meta` reports the correct live/degraded mode and supported languages.
- One English, one Hindi and one Kannada smoke analysis are run with expected language metadata.
- One URL analysis confirms that the server does not fetch the URL.
- One screenshot smoke test is run if provider quota permits.
- Vercel routes load directly and refresh correctly.
- CORS accepts the production origin and rejects an unapproved origin.
- No `VITE_` secret values exist.
- Vercel preview origin behaviour is documented.
- Cold-start behaviour is documented if using a sleeping Render tier.
- New frontend build is tested after deployment.
- Current deployed version/commit is recorded in the QA report.

---

## 10. Parallel-session and agent plan

Use the CLI's multi-agent/session capability if available. Parallelism must reduce delivery time without creating merge conflicts or duplicated work.

### 10.1 Session roles

**Session 0 — Lead Architect / Integrator**
- Owns repository audit, execution plan, contract freeze, issue tracker, merge coordination and final acceptance.
- Reviews current branch and uncommitted work.
- Approves the API contract before implementation begins.
- Owns root README, shared docs, API contract, deployment integration and final cherry-picks/merges.
- Does not ask agents to edit overlapping files without explicit handoff.

**Session 1 — Frontend Product UI Agent**
- Owns `frontend/` visual redesign and component implementation.
- Reworks the design system, homepage, navigation, Investigate, Report, Decoder Lens, Scam DNA, ScamScene, Safety Coach, Awareness Lab, Scam Radar and responsive behaviour.
- Coordinates with Session 2 on the i18n contract and shared locale API, but should not invent backend fields.
- Must preserve existing routes, API client, Zod checks, input validation and accessibility behaviour.
- Delivers before/after screenshots and frontend test results.

**Session 2 — Backend / Multilingual Intelligence Agent**
- Owns `backend/`.
- Implements request/response language fields, language registry/detection, reviewed locale content, multilingual rule coverage, AI output language, Safety Coach, Family Relay and updated `/meta`.
- Preserves existing score/confidence and evidence validation.
- Adds backend tests and updates backend OpenAPI/Pydantic schemas.
- Does not modify frontend files.

**Session 3 — QA / Security / Accessibility Agent**
- Owns `qa/` and test documentation.
- Audits existing suites first, records gaps, prepares regression fixtures, multilingual cases, accessibility matrix and CI suggestions.
- Adds tests within `qa/` only while Sessions 1 and 2 are active.
- Does not edit frontend/backend product code at the same time as the owning agent.
- After feature integration, runs full E2E/security/a11y and reports failures with exact reproduction steps.

**Session 4 — Documentation / Release Agent (optional)**
- Owns `README.md`, `docs/FEATURES.md`, `docs/DEPLOYMENT.md`, `docs/I18N.md` and supporting docs only.
- Works from reviewed code facts, never guesses.
- Can work in parallel on README screenshots/structure and docs, but must wait for final API field names and supported-language statuses before publishing them.

If the CLI supports isolated Git worktrees, use one worktree/branch per code-writing agent. If it does not, enforce strict directory ownership and stage/commit small changes. Do not allow multiple agents to edit the same file simultaneously.

### 10.2 Recommended execution waves

**Wave 0 — audit and contract**
- Lead reads all relevant source and docs.
- QA records baseline commands and existing failures.
- Lead defines UI acceptance checklist and freezes the additive language contract.
- No visual overhaul before identifying the current component/state system.

**Wave 1 — parallel foundations**
- Frontend agent implements the design-token refactor, shell/navigation and homepage/product preview.
- Backend agent implements the language registry, schemas and API metadata.
- QA agent builds multilingual fixtures and updates the test matrix.
- Documentation agent can draft an outline only; no unverified feature claims.

**Wave 2 — parallel feature work**
- Frontend agent implements page-level layouts and i18n integration against the agreed contract.
- Backend agent implements localized explanations, language-aware rules, Coach and Family Relay.
- QA agent adds tests for contract, scripts, negation, Unicode offsets, provider failures and masking.
- Lead reviews changes at each integration checkpoint.

**Wave 3 — integration**
- Merge frontend/backend contract changes.
- Run full backend and frontend unit suites.
- Run mock-mode Playwright journeys.
- Fix contract drift before styling polish.
- Run actual provider smoke tests only when a valid key/quota is available.

**Wave 4 — quality and deployment**
- QA executes responsive, browser, a11y, security and benchmark runs.
- Frontend agent fixes UI regressions.
- Backend agent fixes API/security issues.
- Documentation agent updates README and docs from verified outcomes.
- Lead reviews the final diff, build, deployment configuration and QA report.

### 10.3 Agent efficiency rules

- Give each agent one precise objective, owned paths, input contract, output artefacts and acceptance criteria.
- Ask agents to inspect existing code before planning changes.
- Use the cheapest/fastest model that can reliably handle the assigned task; reserve the strongest reasoning model for architecture, complex security and cross-system integration.
- Do not ask every agent to reread the entire repository. Lead provides a concise architecture summary and contract.
- Run independent frontend/backend tests in parallel after their dependencies are installed.
- Never run provider-heavy live benchmarks in parallel; that can exhaust the AI quota. Use mocks for CI and sequential live smoke runs with cooldown.
- Do not have multiple agents install or update dependencies concurrently.
- Do not let agents change scoring thresholds or rules just to improve the benchmark without a documented evidence-based proposal.
- Each agent must report: files changed, behaviour changed, tests run, tests not run, known risks and next handoff.
- Keep changes small and reviewable. No broad automated reformatting of the entire repository.

---

## 11. Phased delivery priorities

### P0 — Non-negotiable foundations
- Audit current repo and working tree.
- Freeze API language contract.
- Fix privacy/provider disclosure.
- Add global language selector and i18n foundation.
- First-tier language support: English, Hindi and Kannada.
- Improve homepage first viewport and realistic interactive product preview.
- Preserve core analysis and all safety controls.
- Re-run existing frontend/backend lint, tests and build.

### P1 — Full product experience
- Upgrade Investigate and Report workspaces.
- Improve Decoder Lens and Scam DNA visualisation.
- Localise report text and Safety Coach.
- Add translated Family Relay for first-tier languages.
- Localise ScamScene and Awareness Lab first-tier content.
- Add mobile navigation and language picker.
- Add multilingual unit/E2E cases.

### P2 — Expand supported languages
- Add Tamil, Telugu, Bengali, Marathi and Hinglish.
- Add rule lexicons and negation guards with reviewed samples.
- Add fully reviewed Coach/Relay/ScamScene/Lab/Radar translations.
- Update detection benchmark and language coverage report.
- Clearly label any partial/AI-assisted locale.

### P3 — Quality, efficiency and release
- Complete security test gaps.
- Re-run live prompt-injection checks where provider availability allows.
- Run dependency audits and secret scan.
- Complete manual accessibility checklist.
- Measure frontend performance and backend latency.
- Verify Vercel/Render integration.
- Update README and documentation with only verified claims.

### P4 — Optional future ideas (do not block hackathon core)
- More ScamScene missions.
- User-controlled private export of a report (only if privacy review approves).
- Voice input/output for supported languages.
- Browser extension or share-sheet integration.
- Verified community-reported pattern feed with abuse controls and privacy-preserving aggregation.
- More regions and verified official help resources.

---

## 12. Six judging criteria — measurable acceptance gates

### 12.1 Code Quality
- TypeScript strict checks pass.
- No unexplained `any` or duplicate API definitions.
- Python Ruff passes.
- Pydantic and Zod schemas match.
- Reusable components and service boundaries are documented.
- No dead or duplicate routes/features introduced.
- Build succeeds from a clean install.
- Existing working functionality remains intact.

### 12.2 Security
- Secrets remain server-side.
- No arbitrary URL fetching, DNS resolution or socket connection to user URLs.
- Prompt-injection and evidence-grounding tests pass.
- Upload/email validation and size limits pass.
- PII is masked before share generation; output remains user-reviewable.
- No raw user submission in logs, browser storage, analytics or URLs.
- Provider data disclosure is visible before submission.
- Dependency and secret scans are run and findings documented.
- CORS is exact-origin allow-listed.
- All failures have safe, content-free error messages and request IDs.

### 12.3 Efficiency
- Frontend initial bundle and locale lazy loading are measured.
- No unused AI call is made for local static demos.
- Provider concurrency, timeout, retry and circuit-breaker behaviour are bounded.
- Rules-only fallback is responsive and clearly labelled.
- Reported p50/p95 latency comes from a dated test run.
- No expensive live benchmark is run concurrently with other provider work.
- Large files and malformed payloads are rejected early.

### 12.4 Testing
- Backend pytest passes.
- Frontend lint, typecheck, Vitest and build pass.
- Playwright covers primary flows in mock mode.
- Language-specific and mixed-language tests exist.
- Unicode evidence offsets remain correct.
- Security suite is rerun after changes.
- Axe checks are run on all main routes after redesign.
- Manual accessibility checklist is completed and recorded.
- Synthetic benchmark results include dataset size and caveats.
- Unrun live provider tests are explicitly marked NOT RUN.

### 12.5 Accessibility
- WCAG 2.2 AA is the target.
- All controls work by keyboard.
- Focus is visible, logical and restored appropriately.
- Dynamic results and errors are announced.
- All icons and status indicators have accessible names/text.
- Colour is not the only way to communicate risk.
- Contrast is measured on actual gradient/glass surfaces.
- 320 px reflow, 200%/400% zoom and reduced motion are tested.
- Dynamic document language is updated when locale changes.
- Native-script font fallback is verified.

### 12.6 Problem Statement Alignment
For every input type, the product must:
1. Identify possible scam indicators.
2. Explain exactly why they matter using grounded evidence.
3. Assess risk honestly, separate from confidence.
4. Give a clear safer decision or recovery plan.
5. Explain uncertainty and analysis limitations.

The interactive experiences must teach users to recognise scams without substituting game points for actual detection quality.

---

## 13. Definition of done

The upgrade is not complete until all applicable checks below are true:

- [ ] Existing routes and core features still work.
- [ ] New visual system is consistent across desktop and mobile.
- [ ] Homepage first viewport has a real interactive sample path.
- [ ] No excessive full-bleed gradient bands or large empty sections remain.
- [ ] User can use the language selector across the site.
- [ ] UI language, input language and report language are independent.
- [ ] English, Hindi and Kannada are fully reviewed end-to-end.
- [ ] Additional languages have an honest supported/partial status.
- [ ] AI explanations are in the requested language when available.
- [ ] Evidence quotes and offsets remain exact in the original input language.
- [ ] Rule engine has multilingual negation and legitimate-message tests.
- [ ] Coach resources use region independently of language.
- [ ] Family Relay masks before composing and displays an editable preview.
- [ ] Provider disclosure is shown before content submission.
- [ ] No backend URL fetching has been introduced.
- [ ] Risk score remains an indicator, not a probability.
- [ ] Confidence remains separate and server-computed.
- [ ] README and docs match actual code.
- [ ] Backend and frontend unit tests pass.
- [ ] Mock E2E passes.
- [ ] Post-redesign axe and responsive checks are recorded.
- [ ] Manual accessibility checklist is recorded.
- [ ] Security suite and secret/dependency audits are recorded.
- [ ] Vercel build and Render health/API checks pass.
- [ ] QA report includes commit SHA, date, modes, provider, model, dataset, metrics and NOT RUN items.
- [ ] No feature or metric is claimed without evidence.

---

## 14. Final instruction to the implementation agent

Work incrementally. Start with an audit and a written gap matrix. Do not start by rewriting all CSS or changing the scoring algorithm. Freeze the language contract, then work in parallel with strict file ownership. Preserve the evidence-first detection pipeline and all security controls.

If any requested improvement conflicts with a verified security or privacy guarantee, stop and report the conflict before implementing a weaker behaviour. If time is constrained, deliver a complete, tested English/Hindi/Kannada experience before adding shallow translations to more languages.

**The finished result must be recognisably the same SCAMTRACE product, but feel like a premium, interactive, production-minded multilingual digital safety platform.**

---

## 15. Reference links

- SCAMTRACE repository: https://github.com/MohammedBilalTanveer/ScamTrace
- SCAMTRACE live frontend: https://scam-trace-pi.vercel.app/
- React i18next namespaces: https://www.i18next.com/react/guides/multiple-translation-files
- W3C WCAG 2.2: https://www.w3.org/TR/wcag/
- Vercel Vite deployment: https://vercel.com/docs/frameworks/frontend/vite
- Render FastAPI deployment: https://render.com/docs/deploy-fastapi
- OWASP SSRF Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
