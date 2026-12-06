# SCAMTRACE — Final Product Upgrade & Quality Hardening Roadmap

**Project:** SCAMTRACE — Don't just detect scams. Outsmart them.  
**Hackathon:** PromptWars × Sphoorthy  
**Repository:** https://github.com/MohammedBilalTanveer/ScamTrace  
**Frontend target:** Vercel  
**Backend target:** Render  
**Document purpose:** Upgrade the existing repository into a polished, reliable, multilingual, voice-enabled, secure and demonstrably tested product.  
**Baseline reference date:** 6 December 2026.  
**Important:** This is an upgrade plan, not permission to discard or rewrite working code.

---

## 0. Mission and non-negotiable rules

The goal is to take the existing SCAMTRACE repository to a strong hackathon-submission standard across all six evaluation dimensions:

1. Code Quality
2. Security
3. Efficiency
4. Testing
5. Accessibility
6. Problem Statement Alignment

The final product must let a person submit suspicious content, understand the evidence behind any warning, make a safer decision, and learn how to recognise similar scams. It must be approachable for everyday users, not just cybersecurity experts.

### 0.1 Do not rebuild the project

The repository already contains substantial functionality. Preserve and improve the existing architecture, API contracts, scoring controls, evidence validation, user journeys, tests and deployment configuration. Do not replace working modules with simplified mock implementations. Do not remove a feature merely because it is difficult to maintain; first understand it and propose a safe refactor.

### 0.2 Existing implementation is the starting point

The public repository already documents:

- React 18, TypeScript, Vite, Zod and i18next frontend.
- FastAPI, Pydantic v2 and Python backend.
- Deterministic scam rules and optional Gemini/OpenAI provider adapters.
- Text, URL, email and screenshot analysis.
- Evidence quote/offset validation, risk indicator score and separate confidence.
- Scam Decoder Lens, Scam DNA, Safety Coach, Family Safety Relay, ScamScene, Awareness Lab and Scam Radar.
- A privacy-first design where SCAMTRACE does not store submitted content and does not open submitted URLs.
- Existing unit, integration, Playwright, axe and security test suites.
- Vercel and Render deployment configuration.

Treat these capabilities as existing until the local code audit proves otherwise. Verify every capability before changing it.

### 0.3 Do not claim what has not been verified

Never mark a language reviewed without a native/fluent human review. Never call a report accurate based only on a small synthetic benchmark. Never claim the AI provider works live because a mock test passes. Never describe the Safe Browsing integration as production-verified until an actual permitted test succeeds. Never claim WCAG conformance based solely on automated axe checks.

### 0.4 Keep the product privacy-first

- No user account or stored investigation history is required for this upgrade.
- Do not persist raw messages, emails, screenshots, audio, transcripts, OTPs, passwords, payment details or reports.
- Keep only the user's interface-language preference if that remains the current product decision.
- Do not log submitted content, provider prompts, transcripts, audio, email headers or full URLs.
- Clearly disclose when submitted text, OCR text or audio/transcription data is sent to an external provider.
- Do not open user-submitted URLs or resolve user-controlled hosts from the backend.

### 0.5 Preserve the distinction between risk and confidence

The risk indicator is not a probability that content is fraudulent. Confidence measures the completeness and corroboration of the evidence. Keep them separate in backend logic, API contracts, UI copy and reports. A missing threat-intelligence match or absence of findings must never be represented as proof of safety.

---

# 1. Baseline: what already exists and what needs to improve

This section is a starting inventory from the current public README, `docs/FEATURES.md`, `docs/I18N.md`, `docs/SECURITY.md`, `docs/UPGRADE_AUDIT.md` and `qa/REPORT.md`. The local repository must be re-audited before implementation because the checked-out branch may be newer or different.

## 1.1 Existing strengths to preserve

| Area | Existing implementation to verify and preserve |
|---|---|
| Frontend | React, Vite, TypeScript strict mode, Zod response validation, i18next, responsive application shell and lazy-loaded routes |
| Backend | FastAPI, Pydantic v2, typed settings, modular API routes and services |
| Analysis inputs | Text, direct URL, raw email / `.eml` / `.txt`, screenshot image |
| Detection | Deterministic signal rules, category taxonomy, brand/domain heuristics, negation guards and risk engine |
| AI | Provider abstraction with Gemini and OpenAI adapters; optional AI analysis and OCR; circuit breaker and bounded calls |
| Evidence | Model-suggested evidence quotes verified against the submitted text; Unicode code-point offsets used for highlight positions |
| Reporting | Verdict band, indicator score, separate confidence, findings, actions, Scam DNA, source/limitation disclosures |
| Education | ScamScene fictional cases, Awareness Lab, curated Scam Radar patterns |
| Recovery | Safety Coach with nine situations and region-based India resources |
| Sharing | Family Safety Relay with masking, editable content, copy/share/download |
| Privacy | No account/database, no submitted content in browser storage, no URL fetching, content-free server logs |
| Testing | Pytest, Vitest, Playwright, axe-core, synthetic benchmark tooling and security checks |
| Hosting | Vercel frontend configuration and Render FastAPI configuration |

## 1.2 Current gaps established by the latest public documentation

These are known gaps, not assumptions. Recheck each against the local code and update this table in the final audit.

| Priority | Gap | Why it matters |
|---|---|---|
| P0 | No microphone capture, audio transcription workflow or spoken report playback is documented as implemented | A multilingual voice experience is not yet part of the product and must be added explicitly |
| P0 | Rules-only multilingual v2.0 holdout recall is 0.520 | Many unseen suspicious messages are missed even though precision is high; improve recall without creating excessive false positives |
| P0 | Live AI on the v2.0 multilingual benchmark is not run | Current rules-only results do not prove how the hybrid system performs on the multilingual set |
| P0 | OpenAI adapter is mock-tested only | Live model compatibility, structured output, OCR, error handling, latency and cost are unknown |
| P0 | Hindi and Kannada content is AI-drafted and marked unreviewed | Safety-critical advice and translations need review by fluent/native speakers |
| P1 | Tamil, Telugu, Bengali, Marathi and Hinglish are accepted by some backend paths but do not have complete interface/report/learning catalogs | Users may receive English fallback rather than a genuinely localised experience |
| P1 | Manual accessibility checklist remains incomplete | Automated checks do not prove keyboard, screen-reader, zoom or forced-colours usability |
| P1 | Deployed Vercel/Render end-to-end checks are not documented as complete | Local success does not prove the production integration works |
| P1 | Safe Browsing integration has not been verified against the live service | The service may be configured incorrectly or may fail under real provider conditions |
| P1 | In-memory rate limiting and circuit-breaker state are per process | Multiple Render instances can have inconsistent limits; document this limitation or use a shared store only if scale requires it |
| P1 | Documentation contains drift between README, FEATURES, API_CONTRACT, UPGRADE_AUDIT and backend/frontend content copies | Judges and developers need one truthful source of current behaviour |
| P2 | ScamScene and Scam Radar content has frontend/backend copies that can diverge | Duplicate content sources create maintenance and translation errors |
| P2 | Run 6 live benchmark had p95 latency around 19.3 seconds | The experience needs better latency measurement, progress and cost controls |
| P2 | Browser coverage is primarily Chromium; Safari/Firefox are not verified | Browser-specific audio, file and layout behaviour can fail for users |

## 1.3 Baseline numbers: retain with full caveats

The latest public README records the following Run 7 state:

- Backend lint and unit/integration: 528 passed.
- Frontend lint, typecheck, tests and build: 66 passed; build successful.
- Mock Playwright + axe: 90 passed, 1 skipped.
- Real backend rules-only E2E: 80 passed, 11 skipped.
- Security: 347 pass, 1 fail, 1 warning and 1 skipped, with the Spanish injection + OTP case outside current rules coverage in rules-only mode.
- Rules-only v2.0 multilingual holdout: precision 0.929, recall 0.520, false-positive rate 0.050.
- v2.0 per-language sample sizes are too small to report reliable language-level performance.
- Live Gemini/OpenAI on v2.0, live OpenAI smoke test, live Safe Browsing test, manual screen-reader pass and deployed Vercel/Render E2E are not recorded as run.

These results are an historical baseline, not release proof. Re-run the current checkout. Preserve old QA runs for traceability; append new runs rather than editing old results to make them look better.

---

# 2. Product direction and user experience

## 2.1 Product promise

SCAMTRACE should answer four questions for every investigation:

1. What are the suspicious signals?
2. Which exact evidence in the submitted content supports each signal?
3. What could the sender be trying to make the user do?
4. What is the safest next action for this user's situation?

The user should never need cybersecurity expertise to understand a report.

## 2.2 UX design direction: premium, realistic, interactive

The existing product has a dark gradient-based visual language. Retain the brand direction but refine its execution. The target is a premium, trustworthy cybersecurity SaaS product—not a generic template, neon gaming dashboard or page filled with oversized gradient panels.

### Visual principles

- Use a deep navy/ink base with carefully controlled indigo, violet, cyan/teal and amber gradients.
- Use gradients as atmospheric light, hero emphasis, selected states and a few prominent calls to action. Do not apply a different loud gradient to every full-width section.
- Use real surface hierarchy: page background, elevated panels, inset fields, evidence panels and modal surfaces.
- Use subtle border highlights, soft shadows, restrained backdrop blur and fine separators. Avoid excessive glassmorphism that reduces text contrast.
- Use strong typography, consistent line lengths, intentional whitespace, aligned grids and clear visual hierarchy.
- Make important data readable at a glance. Do not shrink body text to fit the design.
- Use real product UI previews showing actual interactions and grounded sample data—not fake activity counters, invented users or unsupported live threat statistics.
- Use a coherent icon style. Icons must have text labels when meaning is important.
- Build responsive layouts for desktop, tablet and mobile. Do not simply scale desktop panels down.
- Respect `prefers-reduced-motion`; no forced animation, flashing, pulsing warnings or auto-playing audio/video.

### Required visual system

First inspect `frontend/src/styles/tokens.css`, `global.css`, existing UI primitives and screenshots. Consolidate rather than duplicate CSS tokens.

Create/verify tokens for:

- Semantic text colours: primary, secondary, muted, inverse.
- Semantic surfaces: page, elevated, inset, interactive, disabled.
- Borders: subtle, default, strong, focus.
- Semantic status colours: high risk, warning, safe-action/info, success, inconclusive.
- Gradient roles: hero atmosphere, brand accent, primary CTA, selected state, evidence accent.
- Typography sizes, weights, line heights and content widths.
- Spacing scale, radii, elevation, focus ring and motion durations.

Run automated contrast checks against actual rendered surfaces, including gradient endpoints. Do not rely on a comment claiming contrast is sufficient.

## 2.3 Homepage upgrade

The homepage must become an interactive product entry point, not a long marketing page that only contains static mockups.

Implement:

1. **Premium hero:** concise headline, clear product promise and two visible CTAs: `Investigate something suspicious` and `Try an investigation mission`.
2. **Live sample investigation:** a clearly labelled fictional message that a visitor can interact with before submitting personal content. Let the user click evidence markers and see why a phrase is suspicious.
3. **Product preview:** show a realistic report preview with evidence, risk/confidence distinction and a safety action. All sample content must be fictional and marked as such.
4. **Feature discovery:** compact, interactive previews for Investigate, ScamScene, Safety Coach and Family Relay. Each preview should open its real route.
5. **Trust/privacy section:** explain what is processed locally, what is sent to an AI provider, what is never stored by SCAMTRACE and why submitted links are never opened.
6. **Language entry point:** make language selection discoverable without overwhelming the hero.
7. **Mobile-first CTAs:** actions should remain visible and tappable on smaller screens.

Do not use fake counters such as “1 million scams blocked”, invented threat maps or fabricated real-time trends.

## 2.4 Application shell and navigation

- Keep primary routes discoverable: Investigate, ScamScene, Safety Coach, Awareness Lab, Scam Radar.
- Add a clear language selector and a visible voice-entry point where appropriate.
- Mobile navigation must have a proper accessible menu, not only an overflowing horizontal row.
- Preserve skip link, focus management, one H1 per page and route-change focus behaviour.
- Add clear active-route states and keyboard support.
- Ensure the sticky header does not cover anchors, focused controls or report jump links.

## 2.5 Investigate workspace

Refine the current four input modes: Message, Link, Email and Screenshot. Add Voice as a distinct input mode after the voice endpoint and tests are implemented.

The workspace should include:

- Clear, labelled tabs for each input method.
- A concise explanation of accepted content and input limits.
- Input-language selector (`Auto-detect` plus supported choices).
- Report-language selector, independent from input language and interface language.
- A visible provider disclosure before submission in live mode.
- A privacy notice warning users not to submit passwords, OTPs, PINs, complete card numbers or other secrets.
- A clear action to remove the current content and return to a blank form.
- Progress states that accurately reflect validation, provider/transcription, analysis and report generation.
- Cancel, retry and timeout behaviours that do not create duplicate submissions.
- Helpful errors that do not expose stack traces, provider responses or submitted content.

## 2.6 Report experience

Keep the evidence-first report architecture. Improve visual hierarchy and comprehension:

1. Verdict and risk indicator score, clearly labelled as an indicator rather than probability.
2. Separate confidence label and explanation of what confidence means.
3. A short plain-language summary.
4. Top recommended action shown prominently.
5. Decoder Lens with exact evidence phrase, finding category, why it matters and safer next step.
6. Scam DNA stages with clear distinction between evidence-supported and inferred stages.
7. Link/email technical details and external reputation result provenance, if any.
8. Sources, model/provider mode, limitations and analysis completeness.
9. Safety Coach entry point for people who already acted.
10. Family Relay preview and language choice.
11. Read-aloud control for the report when a supported speech voice is available.

Do not make the risk gauge the only prominent element. People need the actual evidence and action more than a large score.

## 2.7 Existing interactive modules

Upgrade rather than replace:

- **ScamScene:** improve dossier navigation, clue discovery, evidence board, decision branches, debrief and localisation. Keep fictional-case labels visible.
- **Awareness Lab:** add explanation and safer alternative after each choice; make the experience useful without turning it into a timed exam.
- **Scam Radar:** label it as curated training-pattern intelligence unless it is genuinely connected to verified live sources. Do not imply community reports or live geographical data exist if they do not.
- **Safety Coach:** keep deterministic, prioritised advice. Do not let a language model invent emergency contact details.
- **Family Safety Relay:** make the preview editable, preserve privacy masking, make the user review before sharing and label unreviewed translations.

---

# 3. Multilingual product completion

## 3.1 Language model: three independent language choices

Preserve the existing separation:

- **Interface language:** labels, navigation, buttons, validation messages and page text.
- **Input language:** language of the submitted message/audio/email/screenshot; allow auto-detect or manual override.
- **Report language:** language used for explanations, recommended actions and spoken output.

Do not conflate the Safety Coach's region selection with language selection. Region controls which official contacts/resources are shown; language controls how those resources are explained.

## 3.2 Target languages

The longer-term target is:

| Language | Code | Required work |
|---|---|---|
| English | `en` | Maintain as reviewed source language |
| Hindi | `hi` | Complete native/fluent review and tests |
| Kannada | `kn` | Complete native/fluent review and tests |
| Tamil | `ta` | Add complete interface/report/Coach/Relay/learning catalogs and tests |
| Telugu | `te` | Add complete interface/report/Coach/Relay/learning catalogs and tests |
| Bengali | `bn` | Add complete catalogs and detection tests |
| Marathi | `mr` | Add complete catalogs and detection tests |
| Hinglish | `hi-Latn` | Add romanised-Hindi UX/report content and code-switching tests |

Do not claim full support just because a language code is accepted by the backend. The language matrix must state support separately for interface, report, Coach, Relay, learning content, text detection, voice transcription and read-aloud speech.

## 3.3 Implementation rules

1. Keep English as the source catalog.
2. Every new locale must include all required keys and the same interpolation placeholders.
3. Use lazy loading for non-English frontend bundles where appropriate.
4. Use the existing backend language registry and catalog loader as the source of truth for available languages and review state.
5. Never translate evidence quotes, URLs, email addresses, payment identifiers, phone numbers, account numbers or code-point offsets.
6. Continue detecting the original source content. Localise only explanatory content, report labels, actions and learning material.
7. Keep `translation_status` truthful: `reviewed`, `unreviewed`, `ai_assisted`, `partial` or `fallback` as applicable.
8. Unreviewed machine-generated translations must never be labelled reviewed.
9. Never machine-translate emergency instructions or official contact details and silently present them as verified.
10. Make fallback obvious: tell the user which language was requested and which language is actually displayed.
11. Use proper locale formatting, script-specific fonts/fallbacks and `lang` attributes at document and component level.
12. Test mixed scripts, romanised Hindi, Indic numerals, digits separated by spaces, punctuation and URLs embedded in multilingual text.

## 3.4 Native-speaker review process

Create a language review checklist and a glossary of safety-critical terms. Prioritise:

- “Do not share your OTP/PIN/password.”
- Bank and UPI safety instructions.
- Remote access and app installation warnings.
- What to do after payment or credential disclosure.
- Official contact/help text.
- Fraud/impersonation terminology.

For each locale, record reviewer role/name only with consent, date, reviewed catalog version, and any terminology notes. If no fluent reviewer is available, keep that locale clearly marked unreviewed. Do not pretend an AI review is a native review.

## 3.5 Detection coverage

The current rules-only v2.0 multilingual holdout recall is 0.520, and no per-language performance claim is supported by the sample sizes. Improve coverage without tuning on the holdout.

Prioritise:

- Hindi Devanagari and Hinglish romanisation variants.
- Kannada warnings and asks, including negated safety language.
- Tamil and Telugu common scam requests and warning/negation forms.
- Bengali and Marathi baseline signals before claiming support.
- Code-switching across scripts and Latin text.
- Polite, low-pressure requests for OTPs, PINs, credentials, money, remote access or app installation.
- Legitimate messages that mention OTP, KYC, urgency or verification as warnings.
- Unicode normalisation, zero-width characters, bidi controls and Indic digits.

Rules must not assign risk purely because text is non-English or contains a particular script.

## 3.6 Benchmark policy

- Keep existing datasets and historic reports unchanged.
- Do not tune scoring weights against the current v2.0 holdout after it has been measured.
- Create a fresh, independently labelled, differently worded evaluation set for new measurements.
- Keep development, validation and holdout sets separate.
- Native/fluent review should be sought for non-English test samples.
- Report precision, recall, F1, false-positive rate, evidence grounding, language-detection accuracy, and sample sizes.
- Suppress per-language metric claims when sample size is too small; state the limitation explicitly.
- Report rules-only and live AI results separately. Never combine them into one headline without showing the live/degraded split.
- Add false-positive analysis for legitimate messages, especially banking, delivery, OTP warnings, job notifications and refunds.

Acceptance for language completion: every advertised locale has end-to-end coverage or a clear labelled fallback. No report may claim that a locale is fully supported when its core UI, guidance or voice functionality is absent.

---

# 4. New feature: multilingual voice investigation

**Status at baseline:** voice recording, audio transcription and spoken report playback are not documented as implemented. Treat this as new functionality and verify the local repository before creating files.

## 4.1 Voice product experience

Add a voice input path that feels like a natural extension of Investigate—not a separate chatbot and not an always-listening assistant.

### User journey

1. User opens Investigate and selects **Voice**.
2. Explain why microphone permission is needed and what will happen to audio.
3. User explicitly presses **Start recording**.
4. Browser requests microphone permission only after that action.
5. UI shows a clear recording state, elapsed time and accessible stop button. Do not rely only on a waveform or colour.
6. User presses Stop. Recording ends immediately.
7. User can preview the recorded audio locally, discard it or submit it for transcription.
8. Audio is sent to the backend transcription endpoint only after explicit confirmation.
9. Backend validates the audio file and sends it to the configured transcription provider if enabled.
10. UI displays transcript, detected language and any transcription uncertainty.
11. User can edit the transcript. Do not automatically submit an unreviewed transcript for scam analysis.
12. User presses **Analyse transcript**. The existing text analysis pipeline runs on the edited transcript.
13. Report includes an honest source label such as `voice transcription`, input-language information and any limitations.
14. Raw audio and temporary buffers are discarded. Do not persist audio or transcripts.

### Voice UX requirements

- Explicit microphone permission, no background recording, no hidden listening.
- Recording, paused/stopped, transcribing, transcript-ready, failure and cancelled states.
- Duration limit and clear remaining time.
- Clear recording waveform/level indicator that does not create a false impression of transcription quality.
- Play, pause, stop, discard and retry controls.
- Editable transcript before analysis.
- Language selection: Auto-detect plus configured input language.
- Report language remains independently selectable.
- User can cancel recording, transcription and analysis.
- Explain microphone permission denied, no microphone, microphone in use, unsupported browser and insecure context (`getUserMedia` requires HTTPS or localhost).
- Respect reduced motion and provide text status updates for assistive technology.
- Never ask users to read out or submit actual passwords, OTPs, PINs or payment credentials. Show a warning against recording secrets.

## 4.2 Frontend implementation

Use browser APIs behind a dedicated abstraction so components are testable:

- `navigator.mediaDevices.getUserMedia` for microphone permission and stream capture.
- `MediaRecorder` for recording.
- `MediaRecorder.isTypeSupported` to choose a supported audio MIME type rather than assuming WebM/Opus exists on every browser.
- `URL.createObjectURL` only for temporary local playback; revoke object URLs on discard, unmount and completion.
- `AudioContext` only if a simple recording-level visualisation is useful; close it and release tracks on cleanup.
- Stop all `MediaStreamTrack`s on stop, cancel, unmount and error.
- Do not keep microphone streams active after recording.
- Feature-detect all APIs and provide a text-input fallback.

Create a dedicated feature area, for example:

```text
frontend/src/features/voice/
  VoiceRecorder.tsx
  VoiceRecorderControls.tsx
  RecordingPreview.tsx
  TranscriptReview.tsx
  voiceRecorder.ts
  audioMime.ts
  useVoiceRecording.ts
  voice.types.ts
  voice.test.ts
```

Adapt names to the repository's existing conventions; do not create duplicate hooks or state managers.

## 4.3 Backend transcription architecture

Treat transcription as a separate capability from the existing LLM scam-analysis provider.

Recommended flow:

```text
Browser microphone
  -> MediaRecorder blob
  -> explicit user confirmation
  -> POST /api/v1/transcribe (multipart)
  -> FastAPI validation
  -> audio transcription adapter
  -> structured transcript response
  -> user edits/approves transcript
  -> existing POST /api/v1/analyze/text
  -> normal evidence validation + report pipeline
```

Add a dedicated provider abstraction for speech-to-text. Do not force audio files through a text-only LLM adapter.

Before selecting a provider/model:

- Verify official API support for transcription, file formats, duration and the target languages.
- Verify account/key access and current limits using an opt-in smoke test.
- Compare expected cost and latency.
- Keep model ID configurable; do not invent or hardcode an unverified model name.
- Keep provider secrets only in Render environment variables.
- Avoid adding a provider solely because its marketing page claims multilingual support; test actual supported language behaviour.

Potential provider direction: an official speech-to-text/transcription API (for example, an OpenAI transcription endpoint) behind an adapter. Gemini audio input may be evaluated as an alternative if its current endpoint and response behaviour meet the requirements. Use official current provider documentation at implementation time.

### Suggested additive API contract

`POST /api/v1/transcribe`

Request: multipart form with audio `file`, optional `input_language` (`auto` or allowed code), and any required explicit consent indicator if the product's privacy architecture needs it. Do not send `response_language` unless the transcription provider uses it.

Response should be typed and content-limited, for example:

```json
{
  "request_id": "req_example",
  "transcript": "Transcribed words from the recording",
  "detected_language": "hi",
  "language_status": "detected",
  "transcription_status": "completed",
  "provider": "configured-provider",
  "duration_seconds": 18.2,
  "limitations": []
}
```

This is an illustrative contract. Align the actual field names with the existing Pydantic response conventions and update `docs/API_CONTRACT.md` before implementation.

Do not return provider raw payloads or internal errors. A confidence field is optional only if the provider returns a meaningful and documented confidence measure; do not fabricate one.

### Validation and safety

- Audio file size cap and duration cap, both configurable.
- Validate actual bytes/magic signatures; do not trust extension or browser-supplied MIME alone.
- Allow-list audio containers/codecs actually supported by the chosen transcription provider.
- Reject empty, corrupt, truncated, oversized and unsupported audio.
- Protect against decompression/resource exhaustion where the decoder is involved.
- No arbitrary audio URL fetching.
- No temporary persistent file unless essential; if one is unavoidable, use a private temporary directory, strict lifecycle cleanup and tests proving deletion.
- No raw audio, transcript, file name, provider payload or exception body in logs.
- Apply per-IP/request rate limits and provider concurrency limits to transcription separately from text analysis.
- Enforce provider timeouts, bounded retries, circuit breaker and safe degraded responses.
- Add cost controls: maximum recording length, output length and per-IP request budget.
- Keep the privacy notice explicit that live transcription sends the audio to the named/configured transcription provider.

## 4.4 Voice playback / text-to-speech

Add a **Read aloud** action for the report summary, next steps and Safety Coach plan.

MVP approach:

- Use browser `speechSynthesis` only after the user presses Read aloud.
- Query available voices using `speechSynthesis.getVoices()` and select a voice that matches the report's actual language tag when available.
- Provide play, pause/resume and stop controls.
- If no suitable voice exists, show a clear message and retain the complete text.
- Do not claim a language is voice-supported merely because a language code is in the UI.
- Do not auto-play speech when opening a report.
- Do not send report content to a third-party TTS provider without a separate provider disclosure and deliberate architecture decision.
- Test that speech stops on navigation, user stop and component unmount.

The browser's available voices vary by device and OS. The UI must show capability based on actual installed voices, not a hardcoded assumption.

## 4.5 Voice language matrix

Create an explicit matrix that distinguishes:

- Speech recognition/transcription availability.
- Input-language detection.
- Scam rules coverage.
- Report translation/localisation.
- Browser speech playback availability.

Start with languages that can be tested reliably. The target set is English, Hindi, Hinglish, Kannada, Tamil, Telugu, Bengali and Marathi, but only mark a language voice-ready after real tests with representative speech samples. A graceful text fallback is mandatory.

## 4.6 Voice test matrix

### Automated tests

- Permission granted, denied, dismissed and revoked.
- Missing `navigator.mediaDevices` or `MediaRecorder`.
- Unsupported MIME type and fallback MIME selection.
- User starts, stops, discards and restarts recording.
- Tracks stop after every terminal state.
- Object URLs are revoked.
- Recording duration and file-size caps.
- Empty/silent/corrupt/unsupported files.
- Backend rejects spoofed MIME types and file extensions.
- Transcription timeout, 429/quota, unavailable provider, malformed provider response and circuit-breaker open state.
- Unknown language, very short utterance and low-confidence/uncertain transcription handling.
- Transcript edit before analysis; prove no automatic analysis occurs before confirmation.
- UI state and status messages are accessible through keyboard and screen reader.
- Read-aloud starts only on user action and can be stopped.

### Real-device/manual tests

Test actual microphone and audio playback on:

- Windows desktop: current Chrome and Edge.
- Android: current Chrome on a representative device.
- iOS Safari where the MediaRecorder and microphone flow is supported.
- Firefox and Safari desktop if supported by the feature's compatibility matrix.

Test quiet speech, moderate background noise, common accents, code-switching, numbers, dates, currency values, common scam terms and false friends. Do not treat a synthetic browser mock as proof of transcription quality.

Record transcription accuracy by language and sample size. For numeric/code-like speech (OTP, amount, phone number), tell users to inspect and correct the transcript before analysis. Never auto-correct a transcript in a way that changes the evidence.

---

# 5. Detection quality and explainability improvements

## 5.1 Keep the hybrid architecture

The existing architecture uses deterministic checks, optional AI contextual analysis, quote validation, a risk engine and server-computed confidence. Preserve this design. The model must not set the score or confidence directly.

## 5.2 Improve recall without destroying precision

Current rules-only multilingual v2.0 holdout metrics (precision 0.929, recall 0.520, FPR 0.050) show a conservative system with many misses. Do not simply lower every threshold.

Work through the following:

1. Analyse false negatives by scam category, language, writing style and signal.
2. Identify missing semantic patterns: polite OTP requests, indirect payment requests, task/job deposits, UPI collect/PIN manipulation, investment promises, remote-access installation and impersonation.
3. Add targeted, bounded rules with explanations and safe actions.
4. Add negation/warning guards so genuine bank warnings such as “never share your OTP” are not flagged as OTP theft.
5. Add legitimate hard negatives for every new rule.
6. Add tests for mixed-script text, transliteration, punctuation, OCR-like spaces and Unicode obfuscation.
7. Calibrate category weights on development data only.
8. Measure on a fresh holdout that has not been used to select rules or thresholds.
9. Report the precision/recall trade-off honestly.

## 5.3 AI provider verification

- Run one controlled live Gemini smoke test and a small live benchmark using a configured key.
- Run one controlled live OpenAI smoke test before making any claim about OpenAI support.
- Verify structured output schema compatibility, refusals, malformed output, timeout, quota, auth failure and output language.
- Verify OCR on supported image types separately from text-only analysis.
- Test email-borne and image-borne prompt injection with live AI, not only mocked adapters.
- Keep provider failure as partial/rules-only analysis with a visible notice.
- Record the actual provider, model, rules version, commit, mode and latency in QA reports.
- Do not include user content in logs or QA reports.

## 5.4 Evidence rules

- Every evidence quote must be found in the original normalised source text.
- Offsets must use the same Unicode code-point convention across backend and frontend.
- Keep original source quotes unchanged across translations.
- Drop unverifiable model-generated quotes.
- Do not create evidence from paraphrases.
- If a finding is inferred, label it as inferred; do not present it as confirmed.
- Ensure offsets remain correct for astral Unicode characters, Indic scripts, emoji and combining marks.

## 5.5 Report quality

Every report must show:

- Input type and input language (detected/selected/unknown).
- Report language and translation status.
- Engine mode: live AI, rules-only/degraded or partial.
- Provider/model information at an appropriate disclosure level; never reveal secrets.
- Risk indicator score and separate confidence.
- Each finding's quote, explanation, severity, source and safer step.
- Analysis limitations, including unavailable reputation or AI services.
- Clear next step and a warning that no findings do not prove safety.

---

# 6. Security and privacy hardening

## 6.1 Security controls to preserve and re-verify

- Exact-origin CORS allow-list.
- Backend-only provider secrets; never use `VITE_` for secrets.
- Pydantic schemas and strict request validation.
- Request body, text, URL, email, image and audio limits.
- URL parser that never fetches or resolves user-supplied hosts.
- Prompt-injection containment and evidence verification.
- HTML/email parsing safety and bounded MIME traversal.
- Image magic-byte validation, pixel/side limits and re-encoding.
- Content-free request logs and fixed error envelopes.
- Rate limiting and provider concurrency controls.
- Security headers and safe frontend rendering.
- Family Relay masking and explicit user review before sharing.

## 6.2 New voice-specific security

- Microphone must only start after a deliberate click/tap.
- Show a persistent recording indicator while capture is active.
- Stop microphone tracks on every exit path.
- Validate audio by bytes and decode safely.
- Limit audio size, duration, decode complexity, transcription calls and provider cost.
- Apply `Permissions-Policy` narrowly so the app's own microphone use works without granting arbitrary third-party origins. Verify the actual Vercel-served response headers.
- No hidden or background capture.
- No transcription request before confirmation.
- No raw audio or transcript in logs, analytics or browser persistence.
- Disclose the configured provider before sending audio.

## 6.3 Provider data disclosure

Update Home, Investigate, Privacy, About/Method and voice UI so disclosures agree:

- SCAMTRACE does not store submitted content.
- Live analysis may send normalised text/OCR text to the configured AI provider.
- Voice transcription may send the chosen recording to the configured transcription provider.
- Optional URL reputation lookups may send the documented hash-prefix data.
- External providers have their own terms and retention practices; SCAMTRACE cannot promise their retention policy.

Use precise names and conditional copy based on actual configuration. Do not display “nothing leaves your device” if provider processing is enabled.

## 6.4 Threat tests

Test:

- SSRF and URL parser bypasses, including private/reserved IPs and encoded hosts.
- XSS in every user-visible report field, filename and transcript.
- Prompt injection in text, email body, HTML comments, screenshot OCR and voice transcript.
- MIME spoofing and corrupt/malicious audio and image uploads.
- Request body size, decompression and parser resource limits.
- CORS and preflight on preview and production origins.
- Rate limiting under bursts and multiple worker/process caveats.
- Secret leaks in source, build output, logs and deployment configuration.
- Provider error content does not leak to client.

Do not weaken a security control to make the UX demo easier. If a security test fails, record the exact risk and fix or explicitly block release.

---

# 7. Efficiency, reliability and cost

## 7.1 Latency measurement

Measure by request path and provider mode separately:

- Rules-only text.
- Live AI text.
- URL-only rules/reputation.
- Email parse and analysis.
- Screenshot OCR plus analysis.
- Voice transcription.
- Read-aloud (browser local capability, not server latency).

Report p50, p90 and p95, sample size, provider/model, timeout/retry settings and degraded-call counts. Do not merge local and deployed measurements.

## 7.2 Optimisation work

- Keep deterministic checks before paid AI calls.
- Skip unnecessary AI when a clear deterministic outcome already satisfies the safety goal, but do not hide relevant uncertainty.
- Keep concurrency bounded.
- Use bounded retries with jitter; do not retry non-retryable 4xx errors.
- Use a circuit breaker and show when it is open/degraded.
- Apply a strict input, output and timeout budget.
- Avoid repeated URL reputation lookups where privacy and TTL policy allow a short-lived safe cache.
- Do not cache raw message, email, audio or screenshot content.
- Limit image resizing and OCR cost.
- Limit audio duration and transcription token/output length.
- Avoid oversized frontend bundles; lazy-load heavy feature modules and locale bundles.
- Remove duplicate CSS and avoid unnecessary animation/large JS dependencies.

## 7.3 User-facing reliability

- Show truthful progress state; don't fake a percentage when the provider does not supply one.
- Display whether an analysis is live, partial or rules-only.
- Let users cancel work; ensure cancelled requests do not continue indefinitely or leave media tracks running.
- Give a useful retry action for retryable failures only.
- Keep text analysis available when voice APIs are unavailable.
- Keep ScamScene and static learning modules usable during backend downtime.
- Provide clear empty, loading, error, timeout, offline and degraded states.

## 7.4 Render constraints

Review Render's request/body/time limits against the new audio upload path. Do not assume an 8 MB image limit automatically applies to audio. Set audio limits below the deployed service/proxy limit, test them in production-like conditions and document expected cold-start behaviour.

If in-memory rate limiting remains, clearly document that it is per process/instance. Introduce Redis or another shared limiter only if needed for multi-instance correctness; do not add infrastructure merely for appearance.

---

# 8. Accessibility and inclusive design

Target WCAG 2.2 AA as a product goal, but do not claim conformance until the manual audit is completed.

## 8.1 Automated checks

- Run axe on every route, all key interaction states, both desktop and mobile.
- Include reports with evidence detail panel open, modal/dialog states, language menu, recording state, transcript review, Safety Coach and ScamScene result/debrief.
- Check 320 px and 360 px reflow, long translated strings and script-specific glyphs.
- Check visible focus, accessible names, label-content match, landmarks, heading structure and live regions.
- Check reduced motion and forced-colours-friendly controls.

## 8.2 Manual checks

Complete and record the checklist for:

- Keyboard-only navigation across every page and modal.
- NVDA on Windows with a supported browser.
- VoiceOver on iOS/macOS where available.
- TalkBack on Android where available.
- 200% and 400% zoom.
- Windows forced-colors/high contrast.
- Screen reader announcements for recording, transcription, analysis progress and errors.
- Language changes including `<html lang>` and nested text language attributes.
- Right-to-left/bidi and mixed-script stress cases where relevant.
- Touch targets, orientation and device keyboard behaviour.

## 8.3 Voice accessibility

- Recording status must be a textual live announcement.
- Start/Stop/Discard/Transcribe controls must have descriptive accessible names.
- Provide a non-audio path for users who cannot or do not want to speak.
- Provide a transcript edit area and clear focus placement.
- Do not announce every waveform update.
- Include text alternatives for spoken content.
- Never make a timed challenge the only route to essential safety guidance.

---

# 9. Quality engineering and test strategy

## 9.1 Unit tests

Frontend:

- Locale selection, lazy locale loading and fallback notices.
- Input validation, tabs, retry/cancel state machine and language selectors.
- Evidence text offsets and highlight behaviour with Unicode.
- Voice recording lifecycle, MIME selection, object URL cleanup and permissions.
- Transcript editing/confirmation path.
- SpeechSynthesis feature detection, locale mapping and stop behaviour.
- Family Relay masking UX and safe sharing.

Backend:

- Normalisation, URL parsing and email extraction.
- Rule signals, negation guards and language registry.
- Risk score and confidence caps.
- Evidence validation and Unicode offsets.
- AI provider adapters and circuit breaker (mocked unit tests plus separate live smoke tests).
- Image and audio file validation.
- Transcription provider adapter and timeout/quota/error mapping.
- Locale catalogs, translation status and official-resource selection.
- Privacy-safe logging and error response handling.

## 9.2 Integration tests

- Text → detection → evidence validation → report response.
- Link → parser → structural indicators → reputation status.
- Email → headers/body → findings; continue to state SPF/DKIM/DMARC are not checked unless implemented.
- Screenshot → file validation/re-encode → OCR → normal text analysis.
- Voice → validated audio → transcription → user transcript review → normal text analysis.
- Safety Coach → selected situation + region + language → deterministic plan.
- Family Relay → PII masking → translated/labelled preview.
- Provider failure → partial/degraded result and honest disclosure.

## 9.3 End-to-end tests

Run Playwright in both mock and real backend modes:

- Guest opens homepage and enters sample investigation.
- User analyses text and inspects each evidence marker.
- User checks URL, email and screenshot inputs.
- User changes interface, input and report language independently.
- User uses Safety Coach after a click/OTP/payment event.
- User uses Family Relay and edits warning before sharing.
- User completes ScamScene and Awareness Lab.
- User records audio, reviews transcript and starts analysis.
- User reads report aloud if supported.
- Provider unavailable, quota exceeded, backend down, timeout, cancel and retry.
- No account/history/persistence regression.
- 320 px mobile layout and long translated strings.

For browser microphone tests, mock the API in regular CI and maintain a separate manual hardware test plan. A mocked MediaRecorder is not evidence that a real microphone works on a phone.

## 9.4 Benchmark and security suites

- Create new evaluation data before changing scoring based on a holdout.
- Report rules-only and live model metrics independently.
- Keep synthetic and native-reviewed data provenance clear.
- Add multilingual voice transcripts as a separate input-source test group, but do not use generated transcripts as gold labels without checking against the original audio.
- Re-run all security suites after provider, i18n, audio or upload changes.
- Keep every failing security case visible in the final QA report.

## 9.5 Dependency and build checks

- Run `npm audit` or the repository's chosen advisory scanner; review severity and reachability, do not blindly force breaking upgrades.
- Run `pip-audit` or an equivalent Python dependency audit.
- Run secret scanning against source and built `frontend/dist`.
- Run frontend lint, typecheck, tests and production build.
- Run backend Ruff and pytest.
- Run Playwright and axe.
- Verify the GitHub Actions workflow actually ran successfully. A workflow file existing is not proof that it passed.

---

# 10. Repository consistency and documentation

## 10.1 Single source of truth

The current documentation notes drift between frontend/backend scenario and radar content, older API contract rows and newer language extensions, and a partially stale `docs/UPGRADE_AUDIT.md`. Resolve those inconsistencies deliberately.

- Decide whether frontend static content is authoritative or API-served content is authoritative.
- If the UI continues bundling scenarios and radar patterns, do not claim they are mirrored from backend data.
- Remove unused duplicate endpoints only if safe and documented, or generate both frontend and backend assets from one validated source.
- Keep API schemas and `docs/API_CONTRACT.md` synchronised.
- Keep `/api/v1/meta` language/provider/feature status accurate.
- Update configuration docs and `.env.example` for real settings, including any new transcription provider configuration.
- Do not put actual keys in `.env.example`.

## 10.2 README upgrade

The README should be a credible hackathon/project showcase, not just setup notes.

Include:

1. Project name, tagline and concise problem/solution statement.
2. Current deployed frontend URL and backend health/API documentation URL only after verification.
3. High-quality screenshots of the latest deployed UI; do not use stale local screenshots.
4. A short demo GIF or video link, if available.
5. Key differentiators: evidence-first, risk/confidence separation, interactive investigation, privacy transparency, multilingual and voice capabilities only when implemented.
6. Feature table with statuses: implemented, partial, planned or disabled.
7. Architecture diagram showing frontend, API, detection pipeline, providers and voice transcription path.
8. Tech stack.
9. Supported language matrix distinguishing interface, input detection, output/report, learning content, speech-to-text and text-to-speech.
10. Privacy/security section that accurately explains provider disclosure and no-storage design.
11. Local setup for Windows PowerShell and Unix.
12. Environment-variable table with secret indicators.
13. Vercel/Render deployment guide.
14. Testing section with exact run date, commit/build, mode, sample size and caveats.
15. Known limitations and not-yet-tested features.
16. Credits/team/hackathon details and a licence decision. Do not invent a licence.

Do not report “94% accuracy” or other unqualified headline language. Prefer precision/recall/FPR with sample size, dataset version and mode.

## 10.3 Required docs to update

- `README.md`
- `docs/FEATURES.md`
- `docs/API_CONTRACT.md`
- `docs/I18N.md`
- `docs/SECURITY.md`
- `docs/DEPLOYMENT.md`
- `docs/UPGRADE_AUDIT.md`
- `qa/README.md`
- `qa/REPORT.md`
- Accessibility checklist
- `.env.example` and Render/Vercel deployment docs

Keep the docs honest and avoid repeating contradictory language matrices.

---

# 11. Deployment and production readiness

## 11.1 Vercel frontend

- Root directory: `frontend`.
- Build command and output directory must match the current Vite project configuration.
- Configure `VITE_API_BASE_URL` to the verified Render backend URL.
- Keep `VITE_USE_MOCKS=false` in production.
- Never put Gemini, OpenAI, transcription or threat-intelligence secrets in Vite environment variables.
- Confirm SPA rewrite and security headers.
- Verify deployed language assets and route refresh/deep links.
- Ensure microphone permissions are not blocked by an overly strict or misconfigured `Permissions-Policy`.

## 11.2 Render backend

- Root directory: `backend`.
- Use the repository's supported Python version; reconcile local/CI/Render version pins.
- Start FastAPI on `0.0.0.0:$PORT`.
- Health check must use the actual readiness endpoint.
- Configure exact `FRONTEND_ORIGINS`; do not use wildcard CORS.
- Store provider secrets only in Render environment settings.
- Set appropriate request/body limits, transcription duration limits, timeouts and rate controls.
- Verify the live provider and model via `/api/v1/meta` without exposing keys.
- Review free-plan cold starts and document the first-request delay.

## 11.3 Post-deploy smoke test

After deploying the verified commit:

1. Check frontend load and asset requests.
2. Check every SPA deep link and refresh.
3. Check Render `/health/live`, `/health/ready` and `/api/v1/meta`.
4. Check CORS preflight from the exact Vercel origin.
5. Run text analysis rules-only and live mode as configured.
6. Run URL analysis and prove the URL is not fetched.
7. Run a synthetic screenshot OCR test only if OCR is enabled.
8. Run an audio transcription smoke test only after voice is implemented and the provider is explicitly configured.
9. Check provider disclosure, privacy copy and no-content logs.
10. Run deployed browser smoke tests desktop and mobile.
11. Record the commit SHA, deployment identifiers, provider mode and run date in QA report.

The current README notes that the public Vercel site was deployed from an earlier commit. Confirm whether that remains true. Do not claim production is updated until the current repository commit has been deployed and verified.

---

# 12. Parallel development strategy

Parallelism should make the work faster without creating conflicting edits or incompatible APIs.

## 12.1 Coordinator / lead agent

Owns:

- Initial repository audit and baseline tests.
- Product scope, architecture decisions and acceptance criteria.
- API contracts and data schemas.
- File ownership map and worktree/branch strategy.
- Integration, conflict resolution and final verification.
- Final QA report and release decision.

The lead should not let other agents edit shared API contracts independently.

## 12.2 Agent assignments

| Agent | Ownership | Deliverables |
|---|---|---|
| Agent 1 — Frontend Product UI | Existing visual system, pages, responsive behaviour, homepage, report layout and interaction polish | Premium consistent UI and visual regression checks |
| Agent 2 — Backend Detection & i18n | Language registry/catalogs, detection rules, localisation, report translations, risk/evidence regressions | Measured multilingual quality improvements and tests |
| Agent 3 — Voice Backend | Audio validation, transcription provider abstraction, transcription API, provider config and backend tests | Secure and typed transcription endpoint |
| Agent 4 — Voice Frontend | Microphone capture, preview, transcript editing, playback/read-aloud and accessibility | Voice feature module and frontend tests |
| Agent 5 — QA/Security/Docs | Benchmark process, E2E, security, accessibility checklist, README and deployment docs | Verified test report and aligned documentation |

If only a small number of parallel sessions are available, combine Agent 3 with Agent 2 and Agent 5 with the lead, but preserve clear ownership.

## 12.3 Avoid merge conflicts

- First agree the API contract for `/transcribe`, audio metadata, error codes and language status.
- Use separate git worktrees/branches when available.
- Do not let two agents edit `InvestigationForm.tsx`, `API_CONTRACT.md`, `global.css`, `README.md` or shared config simultaneously.
- Agent 1 owns existing UI and global styling; Agent 4 builds a self-contained voice feature module and tests. The lead integrates the voice tab into the shared form after both are ready.
- Agent 2 owns backend language registry/catalog and detection rules. Agent 3 owns the transcription module and route. Both must use separate service/schema files and ask the lead before changing shared API models.
- Agent 5 owns `qa/` and documentation only unless assigned an isolated test fix.
- Use small commits with meaningful messages. Do not create giant unreviewable changes.
- Run tests after each merge wave.

## 12.4 Work waves

**Wave 0 — Audit and freeze contracts**
- Inspect branch, worktree, current docs, package scripts and all test entry points.
- Run baseline lint, typecheck, build, unit/integration tests and existing QA suites.
- Produce a findings report with exact current-state evidence.
- Agree the voice API and language support matrix.

**Wave 1 — Product and detection improvements in parallel**
- Frontend UI agent refines design system and high-value user journeys.
- Backend detection/i18n agent improves rules and localisation.
- QA agent prepares fresh evaluation data, test coverage and checklists without changing benchmark holdout labels.

**Wave 2 — Voice implementation in parallel**
- Voice backend adapter and endpoint.
- Voice frontend recorder, preview, transcript and read-aloud.
- Use the frozen API contract; do not invent response fields independently.

**Wave 3 — Integration and consistency**
- Lead integrates voice mode into Investigate and reports.
- Resolve duplicate content/document drift.
- Update privacy disclosures and `/meta` feature flags.

**Wave 4 — Hardening and verification**
- Run all unit, integration, E2E, security, benchmark, accessibility, dependency and build checks.
- Complete manual device tests.
- Fix blockers and repeat relevant tests.

**Wave 5 — Deployment and final submission package**
- Deploy Render first, then Vercel.
- Verify production URLs and headers.
- Update README screenshots and QA status.
- Prepare a concise demo script showing real user value.

---

# 13. Acceptance criteria and release gates

A feature is not complete because a page renders. It is complete only when its functionality, failure states, tests, accessibility and documentation are verified.

## 13.1 Product / UX gate

- All primary routes are responsive and coherent.
- Home has a working sample interaction, not only a static preview.
- Investigate supports all advertised input types.
- Report evidence and next steps are understandable.
- Sample content is visibly fictional.
- No fake live counters, invented community data or misleading security claims.
- Language selector is usable on desktop and mobile.

## 13.2 Voice gate

- Microphone starts only after explicit user action.
- Unsupported/denied permission states have a functional text fallback.
- Audio format, duration and size are validated on client and server.
- Audio reaches provider only after user confirmation and disclosure.
- Transcript is visible and editable before scam analysis.
- Transcript language is recorded honestly.
- Report is generated through the existing evidence-backed text pipeline.
- Audio and transcript are not persisted or logged.
- Read-aloud works only where the device offers a compatible speech voice, and can always be stopped.
- Automated browser tests plus actual device tests are recorded.

## 13.3 Multilingual gate

- Language support matrix matches actual behaviour per feature.
- No missing translation key silently appears to users as an apparently reviewed translation.
- Evidence text and offsets remain in the original language.
- Hindi/Kannada review status remains unreviewed until a human reviewer signs off.
- Other locales either have complete reviewed/labelled catalogs or an explicit fallback.
- Voice support is documented per actual transcription and speech playback capability.

## 13.4 Detection gate

- 100% of returned evidence spans validate against the exact source quote in the test suite.
- Risk score and confidence remain separate.
- Warning/negation tests prevent common legitimate warning messages from being misclassified.
- Holdout data remains untouched during tuning.
- Precision/recall/FPR and confidence intervals are reported with sample sizes.
- Rules-only and live-AI results are reported separately.
- Unavailable providers result in an honest partial/degraded report, never a fabricated live result.

## 13.5 Security gate

- All high-severity security findings are fixed or explicitly block release.
- No raw user data appears in logs, URLs, browser storage or error responses.
- URL submission never triggers a backend fetch.
- No API key is exposed in frontend build output.
- Upload MIME spoofing and audio resource exhaustion tests pass.
- Exact CORS and security headers verified on deployed environments.
- Dependency and secret audits executed and recorded.

## 13.6 Accessibility gate

- Automated axe checks have no unresolved serious/critical violations in tested routes/states.
- Manual keyboard, screen reader, zoom and forced-colours checks are completed and recorded.
- All voice interactions have accessible text controls and status.
- Reduced-motion setting is honoured.
- Language switching updates relevant language attributes.

## 13.7 Efficiency gate

- p50/p95 latency and provider failure rates are measured by path.
- Upload sizes/durations and provider concurrency are bounded.
- Frontend bundle remains within an agreed budget; document any increase caused by i18n/voice.
- Cost estimate per typical text, image and audio analysis is documented for configured providers.
- No repeated provider retries or runaway processing.

## 13.8 Documentation and deployment gate

- README and docs match actual source code.
- CI workflow has a recorded successful run for the release commit.
- Vercel and Render deployment are verified using the release commit.
- Production smoke tests pass.
- QA report records exact commit, test mode, date, skipped tests and caveats.
- No planned feature is presented as complete.

---

# 14. Recommended prioritisation

## P0 — Must do before claiming the project is complete

1. Audit the exact local checkout and run baseline tests.
2. Validate current deployed version; redeploy the current verified commit if production is behind.
3. Fix the remaining security-suite failure or document and explicitly accept it as a language-coverage limitation; do not hide it.
4. Run live AI multilingual smoke tests and a controlled benchmark on a suitable fresh dataset.
5. Verify OpenAI live path or clearly mark it experimental/unsupported.
6. Complete or clearly scope the multilingual support matrix and review critical Hindi/Kannada content.
7. Implement the basic safe voice transcription workflow and its transcript-review gate, if voice is in the final feature scope.
8. Complete voice permission/upload/provider failure tests.
9. Run dependency audits, secret scans and deployed smoke tests.

## P1 — Strongly recommended for judging quality

1. Refine premium UI and report visual hierarchy.
2. Make the homepage sample investigation genuinely interactive.
3. Improve detection recall using development data and a fresh holdout.
4. Add real device voice tests across target platforms/languages.
5. Complete manual accessibility verification.
6. Improve provider progress, latency handling and cost disclosure.
7. Add a demo video/GIF and high-quality screenshots to README.

## P2 — Only after P0/P1 are stable

1. Add more ScamScene cases and localised learning content.
2. Introduce a shared rate limiter if scaling requires multiple backend instances.
3. Consider live community intelligence only with a clear moderation, privacy, consent and provenance design.
4. Consider report export/history only if the product's privacy-first no-storage model is deliberately changed and reviewed.

---

# 15. Final QA report template

Append a new dated run to `qa/REPORT.md`. Do not overwrite earlier runs.

```text
## Final Upgrade Run — YYYY-MM-DD

Commit:
Frontend deployment:
Backend deployment:
Python / Node / browser versions:
AI provider and model:
Transcription provider and model:
Rules version:
Dataset version:

Frontend lint:
Frontend typecheck:
Frontend tests:
Frontend build:
Backend lint:
Backend pytest:
Playwright mock:
Playwright real backend:
Axe desktop/mobile:
Security suite PASS/FAIL/WARN/SKIP:
Secret scan source + dist:
Dependency audit:
Rules-only benchmark: precision / recall / F1 / FPR / sample sizes:
Live AI benchmark: precision / recall / F1 / FPR / live/degraded counts:
Per-language metrics (only when sample size supports reporting):
Evidence quote/offset grounding:
Latency p50/p90/p95 by path:
Voice transcription accuracy/sample size by language:
Voice browser/device matrix:
Manual accessibility checklist completed:
Deployed CORS / health / deep-link / upload tests:
Known issues:
Skipped tests and reason:

Release decision: PASS / CONDITIONAL / BLOCKED
```

---

# 16. Final instruction to the implementation team

Build a product people can trust. The goal is not to maximise the number of features, visual effects or AI calls. The goal is a coherent safety experience that identifies suspicious signals, shows evidence, explains uncertainty, and helps a person act safely.

Protect the working detection and privacy architecture. Improve measured weaknesses rather than tuning to a number. Make each language and voice capability honest about its coverage. Make the interface feel premium, realistic and effortless without sacrificing accessibility. Test the actual production deployment—not just local mocks.

**Definition of done:** SCAMTRACE is ready only when the six judging criteria have objective evidence, every advertised capability works end to end, every known limitation is disclosed, and the deployed site is running the verified release commit.
