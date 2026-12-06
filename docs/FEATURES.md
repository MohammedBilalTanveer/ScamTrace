# SCAMTRACE: complete feature and system description

*Don't just detect scams. Outsmart them.*

This document is written to be read **on its own**, by a person or an AI that has no access to the repository. It describes everything implemented so far: the product, every page, the design system, the detection engine, the multilingual (v1.1) layer, the API, the security and privacy controls, the architecture, how it was tested, every measured result with its caveats, how to run and deploy it, and what is not built or not proven.

**How it was produced.** It was derived by reading the code in `frontend/src`, `backend/app` and `qa/`, plus `docs/API_CONTRACT.md` (including section 8, the v1.1 multilingual extension), `docs/UPGRADE_AUDIT.md`, `docs/SECURITY.md`, `docs/I18N.md`, `docs/DEPLOYMENT.md` and `qa/REPORT.md` (Runs 1 to 7). It was last brought up to date after the multilingual and redesign upgrade merged (state of the `main-7bxem8` branch, 2026-12-06). Where the code and a doc disagree, this document describes the **code** and lists the difference in [section 13.4](#134-discrepancies-between-docs-and-code). Every measured number comes from `qa/REPORT.md` (Runs 1 to 7); each result is labelled with the run, date, engine mode and rules version it belongs to. No benchmark case text or case id is quoted here except ids that `qa/REPORT.md` itself prints. Nothing was run to write this document (no tests, no app); statements about behaviour come from reading code.

## Contents

1. [Executive summary](#1-executive-summary)
2. [User journeys end to end](#2-user-journeys-end-to-end)
3. [Pages, sections, widgets, states and interactions](#3-pages-sections-widgets-states-and-interactions)
4. [Design system](#4-design-system)
5. [Accessibility features](#5-accessibility-features)
6. [Detection engine, step by step](#6-detection-engine-step-by-step) (includes 6.4 languages and negation, 6.13 response localisation, 6.14 provider circuit breaker)
7. [API reference](#7-api-reference)
8. [Security and privacy controls](#8-security-and-privacy-controls)
9. [Architecture and folder maps](#9-architecture-and-folder-maps)
10. [Testing and evaluation methodology, and every measured result](#10-testing-and-evaluation-methodology-and-every-measured-result) (10.9 is Run 7, the latest)
11. [Configuration, run and deployment](#11-configuration-run-and-deployment)
12. [What is live, mocked or not built](#12-what-is-live-mocked-or-not-built)
13. [Known limitations, risks, open issues and discrepancies](#13-known-limitations-risks-open-issues-and-discrepancies)
14. [Glossary](#14-glossary)

The languages support matrix is in [section 3.13](#313-languages-support-matrix).

---

## 1. Executive summary

**Problem.** Ordinary people receive suspicious SMS, WhatsApp messages, emails, links, job offers and "your account will be blocked" alerts, and cannot tell quickly whether they are scams or what to do. Most tools either give a bare score or a verdict with no reasoning, collect the message, or open the link on a server. People who already clicked or paid get little practical help, and almost none of it is in their own language.

**Solution.** SCAMTRACE is a web app that investigates one suspicious item (pasted message, link, email or screenshot) and returns an **evidence-backed report**: a verdict band, an indicator score, a separate confidence level, the exact words behind each warning sign (highlighted in the original text), the likely attack sequence ("Scam DNA"), and concrete next steps. The same app trains people (fictional case files, a quiz, curated examples), helps people who already acted (Safety Coach), and produces a privacy-masked warning to share with family. Since the v1.1 upgrade the interface, the report, the Coach, the Family Relay and the learning content can be shown in English, Hindi and Kannada (Hindi and Kannada text is AI-drafted and **not yet reviewed by native speakers**, and the product says so wherever it appears). It is a hackathon project (PromptWars x Sphoorthy), content-leaning towards India (KYC, UPI, OTP, the 1930 helpline, Hindi, Hinglish and Kannada patterns) but not India-only.

**Differentiators (all verifiable in code):**

| Differentiator | What it means in practice |
|---|---|
| Evidence before conclusions | Every quoted finding carries Unicode code-point offsets. The backend drops any quote it cannot find verbatim in the analysed text. The frontend highlights only spans whose offsets reproduce the quote. Quotes are never translated. |
| Risk is not confidence | The 0 to 100 *indicator score* (how many and how serious the warning signs are) is shown separately from *confidence* (how complete and corroborated the evidence is). Confidence is computed only on the server; the model's own confidence never sets it. |
| Hybrid detection, code decides | Deterministic regex rules plus an optional AI reading (Gemini or OpenAI adapter). Model output is schema-constrained, quote-verified, and capped or dampened by code when nothing independent supports it. Model prose never decides the score. The report language never changes the score. |
| Privacy by default, with honest disclosure | No accounts, no database, no analytics, nothing stored or logged from submissions by SCAMTRACE, no content in URLs or browser storage (the only stored key is the interface-language preference). Links are parsed as text and never opened. In **live mode** the submitted text (or text read from a screenshot) is sent to the configured AI provider, and the product says so before you submit. |
| No false reassurance | "No strong indicators" never means safe. A reputation "no match" and HTTPS never lower a score. Nothing ever subtracts from the score. |
| Honest provenance | Every report states engine mode (`live` or `degraded_demo`), whether AI was used, rules version, how the text was read (typed, OCR, email parse), detected input language, rendered report language and translation status, reputation-lookup status, and a list of limitations. |
| Honest languages | Three separate language concepts (interface, input, report). Each language is labelled `reviewed`, `unreviewed`, or English fallback, with a visible notice whenever text is not reviewed. Detection coverage is stated per language and never claimed beyond what the rules cover. |
| Teaches as well as detects | Three fictional case files, a five-message quiz, six curated pattern cards (all available in English, Hindi and Kannada), a nine-situation recovery coach and a shareable masked family warning. |

**Current status (honest):**

- Frontend (React + Vite + TypeScript, i18next) and backend (FastAPI) are implemented and run locally. Deployment targets are Vercel (frontend) and Render (backend); a deployment guide exists. This document does not claim a deployment is live.
- The backend runs in **live** mode (rules + an AI provider) when the selected provider has both a key and a model, otherwise in `degraded_demo` mode (rules only). The AI layer is **provider-neutral**: `LLM_PROVIDER` = `gemini`, `openai` or `none` (empty infers Gemini when its key and model are set). Models come from `GEMINI_MODEL` or `OPENAI_MODEL`; the code has no default model. All live-AI measurements (Runs 4 to 6) used **Gemini `gemini-3.1-flash-lite`**; an earlier model (`gemini-3.8-flash`) was too slow and quota-limited on the key used and was abandoned.
- The **OpenAI adapter has only been tested with mocks.** No live OpenAI call and no OpenAI benchmark has been made.
- **Live AI on the multilingual v2.0 dataset: NOT RUN** (no provider key was available for the upgrade). The only multilingual measurement is rules-only (Run 7).
- A **provider circuit breaker** (defaults: 3 consecutive failures, 60 s pause) now stops repeated calls to a failing provider and degrades to rules-only with a note.
- The UI has been **redesigned** (sticky header, language selector, mobile menu, interactive sample preview, redesigned report). The Run 1 and Run 4 browser results predate the redesign; **Run 7 re-tested the redesigned UI** (mock 90 passed / 1 skipped; real backend rules only 80 passed / 11 skipped / 0 failed; axe 0 violations on desktop and mobile; see 10.9). Manual screen-reader, forced-colors and zoom checks, and live-AI E2E, were not run. A GitHub Actions workflow (`.github/workflows/ci.yml`) is defined; no run result is recorded in this repository.
- Reputation lookup (Google Safe Browsing) is implemented but **unverified against the real service** and off by default.
- Only small **synthetic** benchmarks exist (non-English text written by AI, not native-reviewed). There is no real-world accuracy measurement.

**Headline numbers, with caveats** (all synthetic data; positive = verdict `suspicious` or `high_risk`; ambiguous cases excluded; full tables in [section 10](#10-testing-and-evaluation-methodology-and-every-measured-result)). Runs 3 to 6 used rules `rules-2026.12.1`; Run 7 used `rules-2026.12.3`, so rows are not strictly comparable:

| Stage | Result on data the rules were never tuned on | Caveat |
|---|---|---|
| **Rules only, multilingual v2.0 holdout (Run 7, latest, rules-2026.12.3)** | v2.0 holdout (106 cases, 90 scored): precision 0.929, recall 0.520, FPR 0.050. Other sets re-run rules-only in Run 7: v1.0 test recall 0.600 / FPR 0.000, v1.1 holdout recall 0.417 / FPR 0.125, v1.2 holdout recall 0.564 / FPR 0.029 | No AI. Every language has fewer than 20 scored cases, so **no per-language recall or FPR is reported**. The v2.0 dev split was visible to the lead while fixing one Kannada pattern; the holdout was not inspected case by case. **Live AI on v2.0: NOT RUN.** |
| Rules only (Run 3, rules-2026.12.1) | v1.1 holdout: recall 0.417 (10 of 24), FPR 0.125 (2 of 16), precision 0.833 | Rules fit the dev sets perfectly (recall 1.000), so the gap is overfitting. A 95% interval on 10/24 is roughly 0.24 to 0.61. |
| Live Gemini (Run 4, older, English-centred sets) | v1.1 holdout: recall 1.000 (24/24), FPR 0.125 (2/16), precision 0.923; v1.0 test: recall 1.000 (25/25), FPR 0.100 (1/10) | "1.000" means no misses in 24 or 25. Live flagged 5 of 81 legitimate messages overall (rules only: 2). Confidence calibration got worse. |
| Capped and dampened (Run 5, live Gemini) | v1.1 holdout: recall 0.875 (21/24), FPR 0.125; v1.0 test: recall 0.880 (22/25), FPR 0.100 | Two LLM-only false positives removed (legitimate false positives 5 to 3 of 81), confidence calibration much better, but 6 of 49 unseen suspicious messages were missed. Those sets were no longer pristine. |
| Rebalanced, fresh v1.2 holdout (Run 6, live Gemini, partial) | precision 0.945, recall 0.945 (52 of 55), FPR 0.086 (3 of 35); 91 cases answered live, 9 degraded to rules. Counting only live-answered cases: recall 50/51 = 0.980, FPR 3/32 = 0.094. Run 6 also re-measured v1.0 test (recall 0.920) and v1.1 holdout (recall 0.875) | Small sample: one case moves recall about 2 points and FPR about 3 points. 9 of 100 cases ran without AI. **Run 6 is partial:** the Gemini key's free-tier quota ran out partway, so the two dev sets and the live prompt-injection group were not measured live. |

Security suite: Run 7 (rules-only, v1.1 backend, `--assume-v11`) 347 PASS / 1 FAIL / 1 WARN / 1 SKIP of 350, with the warning fixed and the i18n group re-run at 196 PASS / 0 FAIL / 0 WARN afterwards; the one FAIL is a Spanish prompt-injection case that rules-only mode scores `no_strong_indicators` (Spanish is outside rule coverage; not an AI-guard bypass). Earlier: 156 PASS / 0 FAIL / 1 SKIP (157 checks) live in Run 4; prompt-injection group 12/12 live with the injected canary never appearing in output (Runs 4 and 5; not re-run live in Runs 6 or 7).

---

## 2. User journeys end to end

All journeys are in-browser; the only network calls are the ones named.

**J1. "I got a suspicious message" (typed text).**
1. Home (`/`): hero CTA "Investigate something suspicious" goes to `/investigate`.
2. Investigate: tab **Message** (default). Paste text; a live counter shows "N of 20,000 characters". Two language selectors sit under the field: **Input language** (default Auto-detect) and **Report language** (defaults to the interface language when the backend offers it, otherwise English). The privacy notice, including the AI-provider disclosure, is visible before the **Analyse** button. Nothing is sent yet.
3. Press **Analyse**. Client checks run (not empty, within the character limit, no NUL). Then `POST /api/v1/analyze/text` with `{text, input_language, response_language}`. A four-step progress list (Checked your input, Sending securely, Analysing, Building report), an elapsed-seconds readout and a polite live region show progress; **Cancel** aborts.
4. On success the app navigates to `/report`. The report shows the verdict panel (badge, gauge, confidence, engine and language chips, "What to do now"), a section navigator, then Summary, Safer actions, the Decoder Lens, Scam DNA, Details, Sources and limits, the Safety Coach entry and the Family Relay. A translation notice appears whenever the report text is not reviewed English.
5. The user clicks highlighted phrases to see why each matters, steps through findings with Previous and Next, reads the safer step, and optionally shares a masked warning.
6. **Clear this investigation** removes the result from memory and returns to Investigate. Reloading also loses it.

**J2. "I got a link."** Tab **Link**. The field accepts only `http://` or `https://`, no spaces, no username or password. `POST /analyze/url` with the same language fields. The server never opens the link; it parses the text and flags lookalike domains, raw IPs, shorteners, hidden zero-width or text-direction characters and so on. The report's details section is titled **Link details**.

**J3. "I got an email."** Tab **Email**. Paste the raw email (headers help) or load a `.eml`/`.txt` file, which is read in the browser into the box. `POST /analyze/email` with JSON `{raw, input_language, response_language}`. The server parses From, Reply-To, Subject, attachment names and body, and raises header findings (Reply-To mismatch, brand display name from another domain, risky attachment types). SPF/DKIM/DMARC are not checked, and the report says so.

**J4. "I have a screenshot."** Tab **Screenshot**. Drag and drop or choose PNG/JPEG/WebP up to 8 MB. `POST /analyze/image` (multipart: `file`, `input_language`, `response_language`). The server validates by content, re-encodes the image (dropping metadata), reads the text with the AI provider's vision input, then analyses the text. Without an AI provider, or while the circuit breaker is cooling down, the result is an `inconclusive` report asking the user to paste the text instead.

**J5. "I already clicked, replied or paid."** From a report ("Did you already click or reply?" then "Get a safety plan") or from `/coach`, pick one of nine situations and, if needed, change the **Where are you?** region (India or Another country or region; independent of language). A deterministic plan appears in the interface language (English reviewed; Hindi and Kannada unreviewed, with a notice): "Do this first", steps, what not to do, what to keep as evidence, and official help (India resources only when the region is India). If the service is unreachable, bundled general guidance is shown instead, without hotlines.

**J6. "Warn my family."** In the report, **Family Safety Relay** shows a short masked warning (links, emails, UPI ids, phones, ID numbers, account numbers and codes, including codes written in Devanagari or Kannada digits or split into groups, are removed). Pick a warning language (defaults to the interface language), edit, then **Share**, **Copy** or **Download**. Nothing is sent automatically. For fictional sample reports the text is built in the browser and no request is made.

**J7. "Let me practise."** Home CTA "Test my skills in ScamScene" or the nav item ScamScene opens three fictional case files, which are available in English, Hindi and Kannada. The user inspects evidence cards, finds clues, optionally takes hints, chooses an action, and gets feedback and a debrief. Awareness Lab (five one-line messages, shown all at once or one at a time) and Scam Radar (six curated pattern cards) are lighter practice. All three work with no backend.

**J8. "Show me what it does first."** On Home, the interactive preview (three fictional samples) lets the user select highlighted phrases and read findings with no network call. "Try a sample case", the "Try SCAMTRACE" cards and the preview's "Open full sample report" open a precomputed, clearly labelled fictional report at `/report`; "Load into Investigate" prefills the Investigate textarea with the sample text (only the sample id travels in router state).

**J9. "I read another language."** The header selector (or the mobile menu) switches the interface between System default, English, Hindi and Kannada. `<html lang>` updates, the choice is saved as `localStorage['scamtrace.locale']`, and an "unreviewed translation" banner appears for Hindi and Kannada.

**J10. Degraded and failure paths.**
- Backend with no AI provider configured (no key and model for the selected provider): Investigate shows "Demo mode: the service is running without live AI"; reports carry "Demo / rules-only mode".
- Backend unreachable when the page loads: Investigate says it could not reach the analysis service and points to ScamScene (works offline). The report language selector then offers the interface languages (en, hi, kn).
- Request fails: a danger notice with a friendly message (in the interface language) and "Reference: req_..." (the request id); **Try again** appears for retryable errors.
- AI quota or timeout during an analysis: the request still succeeds with rules only, status `partial`, and the report says "AI contextual check unavailable (kind)".
- AI provider failing repeatedly (circuit breaker open): the request still succeeds with rules only and the report says the AI check was skipped because the provider failed several times in a row and is paused for a short time.
- Nothing found and AI unavailable: verdict `inconclusive`, score shown as "n/a".
- A report language without a catalog (Tamil, Telugu, Bengali, Marathi, Hinglish) is accepted by the API; the report comes back in English with `translation_status: "fallback"` and a notice. (The Investigate form only offers languages that have a catalog.)

---

## 3. Pages, sections, widgets, states and interactions

### 3.0 Routes, shell and shared page structure

Routes are defined in `frontend/src/app/App.tsx`. All sit inside `AppShell`. Every route except Home is code-split with `React.lazy`; while a chunk loads a skeleton with `role="status"` fills the content area while the header and footer stay in place (no layout jump). Toast and investigation providers wrap the router. i18next is initialised in `frontend/src/i18n/index.ts` before the first render (`applyInitialLanguage`), so a returning Hindi or Kannada user does not see an English flash.

| Route | Page | Source |
|---|---|---|
| `/` | Home | `pages/HomePage.tsx`, `features/samples/SamplePreview.tsx` |
| `/investigate` | Investigate | `pages/InvestigatePage.tsx`, `features/analysis/InvestigationForm.tsx` |
| `/report` | Report | `pages/ReportPage.tsx` |
| `/scenes` | ScamScene list | `pages/ScenePages.tsx` |
| `/scenes/:id` | One case | `ScenePages.tsx`, `features/scam-scene/ScenePlayer.tsx` |
| `/coach` | Safety Coach | `pages/LearnPages.tsx`, `features/safety-coach/SafetyCoach.tsx` |
| `/lab` | Awareness Lab | `LearnPages.tsx` |
| `/radar` | Scam Radar | `LearnPages.tsx` |
| `/about`, `/privacy`, `/accessibility` | Static pages | `pages/StaticPages.tsx` |
| `*` | 404 | `StaticPages.tsx` |

**Shell (`components/layout/AppShell.tsx`).**
- **Skip link** "Skip to main content" is the first tab stop and targets `<main id="main">`.
- **Header** is sticky and translucent (`rgba(7,11,22,0.72)` with a 14 px backdrop blur). After 6 px of scroll it becomes more opaque (0.94) and gains a shadow. Brand mark (search icon tile) plus the word SCAMTRACE; the brand link's accessible name is "SCAMTRACE home". Primary nav (`aria-label` "Primary"): Investigate, ScamScene, Safety Coach, Awareness Lab, Scam Radar, each with an icon (icons are hidden under 1100 px); the current page is highlighted. To the right: the **language selector** (compact), a **Start investigation** button, and a menu button (visible only under 960 px). Under 960 px the primary nav and the header language selector are hidden and live inside the mobile menu. Header height token `--header-h` is 64 px; under 480 px the Start investigation button shrinks, and under 360 px the word SCAMTRACE is visually hidden (kept for screen readers).
- **Language selector (`LanguageSelector.tsx`).** A native `<select>` labelled "Interface language" (visually hidden label in the compact header variant, a visible label in the mobile menu) with options: **System default (name)** (shown as "Auto (name)" in the header; the name is the first browser language that is en, hi or kn, else English), **English**, **हिन्दी**, **ಕನ್ನಡ** (each option has its own `lang` attribute). Interface languages are exactly `en`, `hi`, `kn` (`i18n/config.ts`); the other product languages (ta, te, bn, mr, hi-Latn) are not interface languages. Choosing a language loads its lazy chunks (one per namespace), re-renders, and updates `<html lang>` (and `dir="ltr"`). The only thing written to browser storage is `localStorage['scamtrace.locale']` (removed again when "System default" is chosen); the UI language is never sent to the backend. If the language chunks fail to load, the interface stays in English and a status line says "That language could not be loaded. Showing English." The element is never re-mounted, so keyboard focus stays on it.
- **Unreviewed-translation banner.** Shown in the header on every page whenever the interface language is not reviewed, that is Hindi or Kannada (`reviewedUiLanguages` is only `en`): "Translation not yet reviewed by a native speaker." (`role="note"`), in the interface language.
- **Mobile menu (`MobileMenu.tsx`).** A slide-in modal dialog (`role="dialog"`, `aria-modal`, labelled "Menu"): focus moves inside on open, Tab and Shift+Tab are trapped, Esc and the backdrop close it, the header, main and footer are made `inert` while it is open, focus returns to the menu button, and it closes on in-app navigation. It contains the primary nav, the full language selector and a Start investigation button.
- **Footer** is a three-column grid (1.5fr, 1fr, 1fr; one column under 700 px): brand, tagline, a disclaimer ("SCAMTRACE gives indicators and guidance, not certainty. If you are in immediate danger or have lost money, contact your bank and your local official reporting service.") and a privacy line ("Not stored by SCAMTRACE. Live AI analysis sends submitted content to the configured AI provider."); an **Explore** `<nav>` repeating the five nav links; an **About** `<nav>` (About & method, Privacy, Accessibility). The two footer navs are labelled landmarks (`aria-labelledby` their headings), in addition to the header's "Primary" nav.
- **Back to top** button appears after 700 px of scroll (smooth scroll). Scroll listeners are passive and state only flips at thresholds.
- **Route-change behaviour:** on in-app navigation the page scrolls to the top (instantly), the mobile menu closes and focus moves to the `<h1>` inside `<main>` (`tabindex=-1`). It is deliberately skipped on first load so the skip link and nav stay first in tab order. The comparison is by path, which is React StrictMode-safe.

**Shared page primitives (`components/ui/Widgets.tsx`).**
- `PageHead`: gradient header (eyebrow, the page's single `<h1>`, lead paragraph) used by the inner pages.
- `Body`: the standard inner-page container with top and bottom padding.
- Also `Accordion`, `Switch`, `Tip`, `Drawer` (native `<dialog>`), `ToastProvider`, `Steps` and `Skeleton`. (The `Band` and `Reveal` helpers of the earlier design no longer exist.)

**Shared notices (`components/ui/Feedback.tsx`).**
- `PrivacyNotice`: the pre-submit disclosure (see 3.2).
- `ContentFallbackNotice`: on the learning pages, "Some of this content is not available in this language yet and is shown in English." (partial) or "This content is not available in this language yet, so it is shown in English." (full).
- `TranslationStatusNotice`: shown for any `translation_status` other than `reviewed` (see 3.3).

### 3.1 Home (`/`)

*Purpose:* explain the product in seconds, let people try it with no input, and send them to "I have something" or "I want to practise". Static content; **no API calls**. Sections in order:

1. **Hero.** Radial aurora glow behind the hero only (the rest of the page background is a quiet static gradient). Two columns (stacks under 960 px). Left: eyebrow "Scam investigation, explained", headline "Check a suspicious message. *See exactly why.*" (the second sentence has a gradient text treatment), lead ("Paste a message, link, email or screenshot. SCAMTRACE highlights the exact evidence, reconstructs the scam's playbook and tells you what to do next."), two buttons (**Investigate something suspicious** to `/investigate`; **Try a sample case**, which opens the bank-KYC sample report), a trust row with exactly these three lines (**No account required**; **Not stored by SCAMTRACE**; **Submitted links are never opened by our server**), and a provider note: "Live AI analysis sends the submitted content to the configured AI provider. Do not submit passwords, OTPs or card details."
2. **Interactive preview** (right column of the hero, `features/samples/SamplePreview.tsx`). A framed window labelled "Investigation preview" with a "Fictional training example" tag, three sample chips (Bank KYC, Job offer, Parcel fee), a message with numbered, selectable highlighted phrases, a verdict badge, score and confidence, and a live detail panel showing the selected finding (severity, category, title, explanation). It is built from the same code-point span logic as the real Decoder Lens, from precomputed data in `data/samples.ts` and the interface-language strings; **it makes no network call**. Buttons: **Open full sample report** and **Load into Investigate**. The sample message text stays in English (`lang="en"`); the findings are shown in the interface language.
3. **"Try SCAMTRACE"** (eyebrow; heading "Start with a fictional sample"): a strip of the same three samples, each with the fictional tag, an excerpt, **Open sample report** (builds a complete, schema-shaped report in the browser: `engine.mode = degraded_demo`, `llm_used = false`, `rules_version = "sample"`, limitation "Fictional training example: precomputed, not a live analysis.") and **Load into Investigate**. The sample report's own translation status is `reviewed` in English and `unreviewed` in Hindi or Kannada.
4. **Product tour** ("One investigation, five steps"): five cards (Investigate, Understand, Reconstruct, Recover, Learn), each with an icon, one sentence and a small decorative fragment of the real UI (mode tabs, highlighted text, a Scam DNA path, a "Do this first" box, a clue chip).
5. **"How it works"**: four numbered steps (Bring it in; Rules and context; Read the evidence; Act and share), each with a screen-reader-only "Step N:" prefix.
6. **Privacy panel** ("What happens to what you submit"): five items with exact copy. *Not stored by SCAMTRACE* ("Submissions are analysed in memory and discarded. Nothing is saved to our database or your browser storage."); *Sent to the AI provider in live mode* ("When live AI analysis is on, the submitted text (or text read from a screenshot) goes to the configured AI provider."); *Links are never opened* ("Our server analyses the address as text and never visits it."); *Optional reputation lookups* ("If a reputation service is enabled, link details may be sent to it. The report always says whether this happened."); *A clean result is not proof* ("'No strong indicators' never means safe. Verify through contacts you already trust."). A "Full privacy details" link goes to `/privacy`.
7. **Closing CTA** ("Got a message that feels off?"): **Investigate a message** and **Test my skills in ScamScene**.

### 3.2 Investigate (`/investigate`)

*Purpose:* collect one thing to analyse and send it only when the user presses **Analyse**.

**Layout.** Page header ("Investigate something suspicious... Nothing is sent until you do."), then a two-column layout (a glass form panel on the left and an aside on the right; one column under 960 px). The aside has "What we check" (text that changes with the active mode, plus three tips), "We never open links", and "No message to hand?" with **Load a fictional sample** (cycles through the three samples and prefills the Message tab; a notice then says the text is a fictional sample).

**Form (`InvestigationForm.tsx`).**
- **Banners:** "Demo mode" if `/meta` reports `degraded_demo`; "We could not reach the analysis service yet" if `/meta` failed.
- **Mode tabs:** an ARIA tablist (Message, Link, Email, Screenshot). Left/Right arrows wrap, Home and End jump; only the active tab is in the tab order (roving tabindex). Switching clears the field error.

| Mode | Input | Client checks (`lib/validators.ts`) | Request |
|---|---|---|---|
| Message | Textarea with code-point counter (its `lang` follows the chosen input language unless Auto) | not empty; at most the limit in code points; no NUL | `POST /analyze/text` `{text, input_language, response_language}` |
| Link | Single-line field (`placeholder="https://"`, `inputMode="url"`) | not empty; within max length; no whitespace; starts `http://` or `https://`; parses with `new URL`; no username or password | `POST /analyze/url` `{url, input_language, response_language}` |
| Email | Textarea for the raw email, plus a file input (`.eml`, `.txt`) read in the browser into the box; files larger than 4 x the text limit are refused ("paste the email text instead") | same as text | `POST /analyze/email` JSON `{raw, input_language, response_language}` |
| Screenshot | Drag-and-drop zone with "Choose image" button (the real file input is the keyboard alternative) and a selected-file chip (name and KB) | file chosen; type in the server's `image_types`; not over the size limit; not empty | `POST /analyze/image` multipart: field `file` plus form fields `input_language` and `response_language` |

Limits come from `GET /api/v1/meta` via `hooks/useMeta.ts` (fetched once per page load and shared) and fall back to `lib/config.ts` defaults (20,000 characters, 8 MB, 2,048 URL characters, PNG/JPEG/WebP). Client checks are convenience only; the backend repeats all validation.

- **Language selectors** (a `<fieldset>` named "Languages", disabled while a request is running). **Input language**: Auto-detect (default) plus all eight product languages by native name (English, हिन्दी, ಕನ್ನಡ, தமிழ், తెలుగు, বাংলা, मराठी, Hinglish). **Report language**: the response languages that have a catalog according to `/meta.language_details` (currently English, Hindi, Kannada); if `/meta` is unavailable, the three interface languages. The report language follows the interface language until the user picks one explicitly. Both values are sent with every request; the interface language is never sent. Hints say that Auto-detect works for most messages and that quotes from the message are never translated. The **Clear** button empties the input fields and any result but does not reset the two language selectors.
- **Privacy notice (`PrivacyNotice`)** is always visible before the Analyse button (it is a labelled block with `id="privacy-note"`). It says: "Privacy: Not stored by SCAMTRACE: your submission is analysed in memory, kept out of web addresses and logs, and discarded." Then the **provider disclosure**: when `/meta` returns `privacy.provider_disclosure` (non-null in live mode) its text is shown verbatim (it names Google Gemini or OpenAI, says the text or the re-encoded screenshot is sent to that provider, and that the provider processes it under its own terms); otherwise (demo mode or `/meta` unreachable) the fixed line "When live AI analysis is on, the submitted text (or text read from a screenshot) is sent to the configured AI provider for processing." Then "Do not include passwords, OTPs or card numbers." In Message, Link and Email modes it adds "Link checks: if a reputation service is switched on, link details may be sent to it, and the report will say so." A "Read the privacy details" link goes to `/privacy`.
- **Status area:** while busy, a polite live region says "Analysing. This can take a few seconds." and the four-step list shows with an elapsed-seconds readout. After cancel: "Analysis cancelled." After a retryable failure: "Analysis failed. You can use the Try again button."
- **Buttons:** **Analyse** (disabled and `aria-busy` while busy, icon changes to an hourglass), **Try again** (only after a retryable failure), **Cancel** (only while busy), **Clear**.
- **Errors:** field errors appear in a `role="alert"` paragraph with `aria-invalid` on the field; request errors appear as a danger notice with the request id. All of this text is in the interface language.

**State machine (`features/analysis/InvestigationContext.tsx`)**

```
idle -> submitting -> processing -> completed   (response.status == "completed")
                                 -> partial     (status partial or inconclusive)
                                 -> failed      (ApiError)
                                 -> cancelled   (user abort)
```
`validating` exists in the `Phase` type but is not entered (validation runs before `submit`). A second submit while a request is in flight is ignored (`inFlight` ref). The result lives only in React state above the router: never in `localStorage`, `sessionStorage`, IndexedDB or the URL. The context also has `loadSample(report)`, which puts a precomputed fictional report in memory and flags it `isSample`.

**Network client (`lib/api-client.ts`).** One `request()` function: 45-second timeout (`TIMEOUT`), cancellation, `credentials: 'omit'`, `referrerPolicy: 'no-referrer'`, zod validation of every response (`BAD_RESPONSE`, retryable), `NETWORK` on fetch failure, `CANCELLED` on user abort. Language fields that are undefined are omitted, so a v1 backend receives exactly what it did before. Backend error codes map to fixed friendly messages (interface language) in `lib/errors.ts` and the `errors` strings. With `VITE_USE_MOCKS=true` the client serves typed fixtures from `lib/mocks.ts` instead (development and E2E only).

**Limits:** one input at a time; the UI never sends `context_text` with a link (so link-only analysis never uses AI).

### 3.3 Report (`/report`)

*Purpose:* present one analysis (real, or a fictional sample). With no result in memory it shows an empty state: "No investigation open. Reports are never stored, so there is nothing to show here yet." with a button to start one.

**Layout.** A page header, optional notices, a **verdict panel** whose accent colour follows the verdict, then a two-column body: a **section navigator** on the left (sticky under the header on wide screens; a horizontally scrolling, sticky pill strip under 1100 px) and the report sections on the right.

Top to bottom:

1. **Notices** (only when relevant): for a fictional sample, "Fictional sample report. This is a precomputed training example, not a real analysis. No AI or network call was made."; otherwise "Demo / rules-only mode: No live AI was used for this result" (or "Partial analysis" if AI was used but mode is degraded); "This is a partial result..." when `status == partial` (`role="status"`).
2. **Translation notice** (`TranslationStatusNotice`, `role="note"`), rendered for every `translation_status` except `reviewed`. It has a bold label and a sentence in the interface language, with language names in the interface language:

| `translation_status` | Label | Meaning shown |
|---|---|---|
| `unreviewed` | "Unreviewed translation." | "This text is in {language} and has not yet been reviewed by a native speaker." |
| `ai_assisted` | "AI-assisted wording." | "Some explanations were written by AI in {language} and checked against the original message. Wording may be imperfect." |
| `partial` | "Partly translated." | "Some parts are not available in {language} yet and are shown in English." |
| `fallback` | "Shown in English." | "{requested language} is not available for this yet, so it is shown in English." |

   Below it, the server's `language.notes` (written in the rendered language) are listed with `lang` set to that language. Notes include: fallback and unreviewed explanations, "detection is basic or not available for this language", mixed or unidentified language, and "you chose X but the text looks like Y".
3. **Verdict panel** (`section.verdict-panel.verdict--<verdict>`; accent colour by verdict). Contents: the **risk badge** (text + icon + colour; the label is in the interface language) and **confidence** label with a three-bar decorative meter; "Looks most like" and the scam-type label; the **risk gauge** (`RiskGauge.tsx`: a semicircular SVG dial for 0 to 100, `role="img"` with `aria-label` "Indicator score N out of 100" or "No score available"; inconclusive shows "no score" and no arc); an **Indicator score** stat ("N / 100" or "Not available") with a tooltip and "An indicator, not a probability."; an **Analysis** stat with chips (Live analysis or Rules-only (demo); AI context used or No AI used); and a **Languages** stat with two **language chips**: "Message: <detected language>" (including Mixed languages or Not identified) and "Report: <rendered language>". A **How to read this report** button opens a modal drawer (score, confidence, highlights, "no strong indicators" never means safe, and a Languages paragraph explaining that quotes are never translated and that the report says when a translation is unreviewed, AI-assisted or falls back to English).
4. **"What to do now"** (`aside.do-now`, inside the verdict panel): the first `now`-priority recommended action (title and description, `lang` = report language) and an "All safer actions" link to the actions section.
5. **Section navigator** (`nav` labelled "Report sections", an ordered list of anchors): Summary, Safer actions, Decoder Lens, Scam DNA, Details, Sources & limits, Safety plan, Share a warning.
6. **Summary:** the server's summary sentence (`lang` = rendered language); for `no_strong_indicators` a notice ("No strong indicators found. This does not prove it is safe..."); for `inconclusive` a caution notice; the `score_disclaimer`.
7. **Immediate safer actions:** ordered recommended actions with a Now, Next or Later priority chip (the chip text is in the interface language; the action text carries the report language) ([section 6.10](#610-recommended-actions-summary-and-limitations-servicesreport_textpy)).
8. **Scam Decoder Lens** ([3.4](#34-scam-decoder-lens)) and **Scam DNA** ([3.5](#35-scam-dna-timeline)).
9. **Details** (titled **Link details** when a URL was assessed, otherwise **What was analysed**): for links, the display URL (query shown as `?[hidden]`), the ASCII host, structural flags (IP address, International characters, Link shortener, or "None of the structural flags"), the indicator list and "We analysed the address only. We never opened it. HTTPS does not mean a site is trustworthy."; for every input, "Text read by" (Pasted text, Reading text from the image, Email parser, Link only), "Read completely", and notices when the text was shortened or could not be read completely, plus extraction notes.
10. **Sources and limits:** reputation lookup status in words (not used; checked, no match "this does not mean safe"; match found; unavailable; timed out; error) with the check time and any provider disclosure, the limitations list (report language), and a **Technical details** accordion (engine mode, AI used, rules version, detected language with its confidence, the report id marked "not stored", engine notes).
11. **Safety plan:** "Did you already click or reply?" with a button "Get a safety plan" that reveals the Safety Coach in place ([3.7](#37-safety-coach-coach-and-inside-the-report)).
12. **Share a warning:** the **Family Safety Relay** ([3.8](#38-family-safety-relay)); for sample reports it runs local-only.
13. **Buttons:** **Investigate something else** and **Clear this investigation** (drops the result, shows a toast "Investigation cleared from this page.", navigates to `/investigate`).

**`lang` attributes.** Report prose generated by the server (summary, actions, finding titles and explanations, Scam DNA text, limitations, engine and extraction notes, link indicators) carries `lang` = the rendered report language. The submitted text and evidence quotes carry the effective input language when it is a single known language, and `und` (Decoder Lens text) or no attribute (quote) when it is mixed or unknown. Chips and priority labels that the interface itself writes carry the interface language.

Limits: the report is built only from the server response; reloading loses it; there is no export or history.

### 3.4 Scam Decoder Lens

*Purpose:* show the exact words behind each finding, in the original text, so the user can judge for themselves.

**Layout.** Two columns on wide screens (left: toolbar and text pane; right: a detail panel that is **sticky** below the header; the full findings list follows below). One column under 1000 px, where the panel is static and selecting a finding scrolls it into view.

**Interactions**
1. The submitted text appears in a bordered, scrollable, focusable pane (max height 26 rem, `role="region"`) as plain React text, in the input language's `lang`. Each evidenced phrase is a button with a small number badge and hidden text "Evidence N:".
2. Click (or focus and Enter) a highlight, or choose a finding in the **All findings (N)** list. **Previous finding** and **Next finding** buttons step through findings with wrap-around (the first press from nothing selects the first or last finding); a polite status shows "N findings" or "Finding X of Y".
3. The detail panel (an `aria-live="polite"` region) shows category, severity, the finding title (report language), the evidence quote (plus "Part of the link: host" for link findings), **Why it matters**, **Safer step**, confidence and "Found by" (source). With nothing selected it shows a hint.
4. The **Highlight evidence in the text** switch (`role="switch"`) turns highlighting off; findings remain in the list and the stepper still works.
5. **Non-highlightable findings.** Findings without a verifiable span (link-structure checks, or a quote that appears more than once so offsets are null, or offsets that do not reproduce the quote) cannot be highlighted. They are listed in a separate note ("N findings could not be highlighted in the text:") with the reason (about the structure of the link or message, or the position could not be verified) and remain in the All findings list and in the stepper.

**How it works.** `lib/text.ts` works in Unicode code points (the API's offsets are code-point indices, which is also what makes Kannada and Devanagari text align) and `validSpans` keeps only spans whose slice equals the quote; overlapping spans are split into segments. Limits: for overlapping spans only the first finding on a segment is clickable inline (all remain in the list).

### 3.5 Scam DNA timeline

*Purpose:* show the likely sequence of the attack, built only from evidence. Presentation: a compact decorative path of the five stages (stages with evidence are lit; this path is `aria-hidden`), then the primary, accessible content: an ordered list of stage cards for the stages that have evidence, in the order **Lure, Trust building, Pressure, Requested action, Potential impact**. Each card has the stage name, a tag ("Supported by evidence" or "Inferred"), a title and description (report language) and "Based on:" links to the findings it cites (anchors to the findings list). With no stages: "Not enough evidence to reconstruct an attack sequence. We only show stages that the evidence supports." When some stages are missing: "Stages that are not listed were not identified in the evidence. That does not mean they did not happen." Derivation is in [6.9](#69-risk-score-verdict-confidence-dna-and-report-text). Limits: a missing stage means "no evidence found", not "did not happen"; Potential impact is always inferred.

### 3.6 Recommended actions (inside the Report)

An ordered "Immediate safer actions" list and the single most urgent action repeated as "What to do now" in the verdict panel. Built server-side ([6.10](#610-recommended-actions-summary-and-limitations-servicesreport_textpy)) and rendered in the report language; each finding also carries its own "Safer step", shown in the Lens.

### 3.7 Safety Coach (`/coach` and inside the report)

*Purpose:* a short prioritised plan for someone who already acted. `/coach` has a page header ("Tell us what happened and get a short, prioritised plan. No judgement, and nothing you choose is stored.") and the component.

**Interactions**
1. Read the warning "Never type an OTP, password or card number here. We will never ask for them."
2. Choose one of nine situations (a radio group inside a fieldset; the labels come from the localised learning content and each tile carries its own `lang`): `received_only`, `clicked_nothing_entered`, `entered_password`, `shared_otp`, `shared_bank_card_upi`, `paid_money`, `installed_app_remote_access`, `shared_identity_info`, `unsure` (English labels: "I only received it and did not click"; "I clicked a link but entered nothing"; "I entered a password or login details"; "I shared an OTP or verification code"; "I shared bank, card or UPI details"; "I sent money"; "I installed an app or gave remote access"; "I shared identity documents or personal details"; "I'm not sure what happened").
3. **Region selector** "Where are you?": **India** (default) or **Another country or region**. It is independent of the interface language: "Official contacts are chosen by region, not by language." Changing it re-requests the plan.
4. A "Preparing your plan..." status with skeleton lines shows while loading.
5. The plan (focus moves to it): a **translation notice** when the plan is not reviewed English (see below), **Do this first**, "This is not your fault. Scammers are good at this.", **Next steps** (ordered, with Now, Next or Later chips), **What not to do**, **Keep as evidence**, **Official help** and a disclaimer. The plan text carries the `lang` of the language it is actually written in.

**How plans are produced.** There is no AI and no scoring. The frontend calls `POST /coach/plan` with `{situation, region, response_language: <interface language>}`; `services/safety_advisor.py` looks the situation up in a static catalog (English: `backend/app/data/coach/situations.json`; Hindi and Kannada: the `coach` section of `backend/app/data/i18n/hi.json` and `kn.json`) and adds regional resources **by region only** from `backend/app/data/regional_resources/resources.json` (three: National Cyber Crime Reporting Portal; the 1930 helpline, shown only for money, credential or device situations; Chakshu/Sanchar Saathi, shown for `received_only`, `clicked_nothing_entered`, `unsure`). Each resource has a `source_url` and a `last_verified_at` (2026-12-06), both displayed. For region "Another country or region" no resources are returned and the plan says "Verified local resources are not available for this region yet..." (with generic advice to use the bank's official app and the country's official reporting service). Resource names and descriptions are never translated.

**Translation status of a plan.** The response carries `translation_status`: English `reviewed`; Hindi and Kannada `unreviewed`; but when official resources are included in a Hindi or Kannada plan (region India) the status becomes `partial`, because the resource names and descriptions stay in English. A language with no coach catalog (for example Tamil) would return English with `fallback`.

**Offline.** If the request fails, the bundled plan from `frontend/src/data/coach.ts` (or its Hindi or Kannada counterpart from `data/locales/*`) is shown with no hotlines and the notice "We could not reach our service. This is built-in general guidance without regional contacts." Its status is `reviewed` for English, `unreviewed` for bundled Hindi or Kannada, and `fallback` if English text is shown to a non-English interface.

**Limits:** plans are general guidance, not legal or financial advice; recovery cannot be promised; the report's scam type is not used to pre-select a situation; resources exist only for India.

### 3.8 Family Safety Relay

*Purpose:* a short warning to send to relatives, with personal data removed. Appears at the end of the report.

**Interactions**
1. A **Warning language** dropdown listing all eight product languages by native name (it starts at the interface language). Languages that have no Relay catalog (ta, te, bn, mr, hi-Latn) are marked "(English fallback)".
2. A **Translation notice** when the text is not reviewed English, and the server's `translation_note` when it sends one.
3. A **Preview** textarea (editable, `lang` = the language of the text). A hint says masking is best-effort and the user should read the preview and remove anything personal.
4. **Share** (Web Share API where supported), **Copy** (clipboard) and **Download** (`scam-warning.txt`). Each reports the outcome through a toast and a screen-reader status; failures fall back to advising Copy or Download.

**How it works.** The frontend builds a local draft from the top three secondary categories ("It shows signs of: ...", built from category labels, never from the submitted text) and masks it (`lib/privacy.ts`), then calls `POST /family/summary` with the English draft, the categories, the chosen language and the analysis id, and replaces the preview with the masked reply (masked again client-side). The backend (`services/share_summary.py`) **masks first, then localises**. Masks, in order: links, emails, UPI-style ids (`name@bank`), phone-like numbers, PAN-format ids, 12-digit ids (Aadhaar-like), 9 to 18 digit account numbers, codes typed with separators (for example "4 8 2 9"), codes split into small groups (for example "482 913" or "48-29-13"), then any 4 to 8 digit run (codes). The digit patterns are Unicode-aware on the backend, so Devanagari (०-९) and Kannada (೦-೯) digits are masked exactly like ASCII digits. It assembles a title, the body, up to four fixed tactic lines for the findings' categories, "Never share an OTP, PIN or password" and a safest-next-step line, all from the language catalog.

**Languages.** English, Hindi and Kannada have authored Relay text (English `reviewed`; Hindi and Kannada `unreviewed`). For Hindi and Kannada the English draft is not machine-translated: the fixed localised line replaces it unless the summary is already in that script. For ta, te, bn, mr and hi-Latn the backend returns English with `translation_status: "fallback"` and a `translation_note`.

**Local-only mode.** For fictional sample reports the Relay never calls the API: the text is built in the browser from the bundled interface strings in the chosen language when that language's catalog is loaded, otherwise in English with the note "Translation is unavailable right now, so this is shown in English." The same local draft is the fallback when the API is unreachable.

**Limits:** the text is built from category labels, not from the message; masking is regex-based and can over-mask (any 4 to 8 digit run becomes a code placeholder) or miss unusual formats, which is why the preview is editable. The browser-side mask (`lib/privacy.ts`) matches ASCII digits only; Indic-digit masking is done by the backend (the local drafts contain only category labels, not user text). See also [13.4](#134-discrepancies-between-docs-and-code) for how the Relay labels an offline Hindi or Kannada draft.

### 3.9 ScamScene (`/scenes`, `/scenes/:id`)

*Purpose:* train people on fictional case files with no time pressure. Content comes from `hooks/useLearningContent.ts` and `data/localized.ts`: English is bundled and is the source of truth; Hindi and Kannada are loaded on demand from `frontend/src/data/locales/{hi,kn}/` as their own chunk, validated at runtime and merged item by item over English. A translated scenario is used only if it parses and every clue excerpt can be found in its evidence text (so clue highlighting is guaranteed to work); anything missing or invalid falls back to the English item. Every item carries the `lang` it is really written in, and the page shows a "shown in English" notice (`ContentFallbackNotice`) when part or all of the content is English.

**List page (`/scenes`).** Page header, then a three-column grid of case cards: icon tile, category eyebrow, title, tags (difficulty, "about N min", "N clues"), briefing, a "Fictional training example" tag and an **Open case** link. A hint states "These cases are bundled with the site and work without a connection."

**Case page (`/scenes/:id`)** (`ScenePlayer.tsx`; an unknown id shows "Case not found" and a back link):
1. **Case-file header** (orange and violet glows): eyebrow "Case file . <category>", title, a case stamp ("CASE" plus initials plus "-001"), tags (difficulty, minutes, "no time limit"), a four-step **stepper** (Briefing, Inspect evidence, Decide, Debrief; it advances as the user finds a clue, picks a choice and resolves) and the fictional disclaimer.
2. **Briefing** and "What you will practise" (learning objectives).
3. **Evidence:** a "N of M clues found" status with a native `<progress>`, and a grid of **dossier cards** (one per evidence item, with a type tag). Inside each card the clue excerpt is a button; selecting it marks the clue found (hidden text announces "(clue found)" or "(possible clue, select to inspect)").
4. **Evidence board:** found clues with title, category tag, quote and explanation ("No clues yet" until the first). **Show a hint (n/total)** reveals hints one at a time.
5. **What do you do?** four choice buttons (`aria-pressed`). An unsafe or partial choice shows immediate feedback ("Risky choice." or "Not the safest choice.") with **Choose again**; it never blocks. A safe choice resolves the case.
6. **Debrief** (focus moves to its heading): the safe-choice feedback, "How the scam worked" with a stage timeline, "Clues you did not inspect", "Safest actions" with a takeaway, **Replay this case**, and **Next case** (or **All cases** after the last).

**The three cases** (`frontend/src/data/scenarios/*.json`, validated with zod at load, listed in this order; Hindi and Kannada versions in `data/locales/{hi,kn}/scenarios/` keep the same ids, structure, evidence ids and clue categories):

| Case (id) | Category | Difficulty | Min | Clues | Hints | Evidence card types | Choices (classification) |
|---|---|---|---|---|---|---|---|
| The Upfront Job Fee (`upfront-job-fee`) | fake job offer | beginner | 5 | 5 | 3 | message, profile, offer, website | pay the fee (unsafe); reply asking for an explanation (partial); stop replying and check the company (safe); stop, report and block (safe) |
| The Account Suspension Alert (`account-suspension-alert`) | banking KYC | intermediate | 6 | 4 | 3 | message, website, email header, offer | tap the link (unsafe); call the number in the message (unsafe); ignore the link and open the bank's app (safe); do not click, report (safe) |
| The Delivery Fee Trap (`delivery-fee-trap`) | fake delivery | beginner | 4 | 4 | 3 | message, payment request, message, offer | pay the small fee (unsafe); reply STOP (partial); ignore the link and check tracking (safe); do not click, report (safe) |

**How it works.** `sceneState.ts` is a small reducer (`inspect`, `hint`, `choose`, `retry`, `reset`). `splitContent` finds each clue's excerpt with `indexOf` and renders it as a button; overlapping clues are skipped inline but still appear on the board once found. The player **never calls the backend**; all state is local and nothing is stored.

**Limits:** only three cases; no score kept; progress lost on reload; the Hindi and Kannada text is AI-drafted and unreviewed (the interface banner is the notice). The backend ships a different, larger edition of the same three cases, English only, that the UI does not use ([13.4](#134-discrepancies-between-docs-and-code)).

### 3.10 Awareness Lab (`/lab`)

A page header ("Quick practice with fictional messages. No timer... The goal is learning, not a grade."), a progress card ("N of 5 answered", native `<progress>`, and "You matched N of 5" when finished), a **view toggle** (**Show all** or **One at a time**, with Previous message and Next message buttons in the second mode), then five fieldsets, each a fictional message with three radio options: **Looks like a scam**, **Could be real. I would verify first**, **Looks fine**. Feedback appears immediately in a polite live region ("Good call." or "Worth a second look.", the suggested answer, and a "Why" text). The intended answers are fine, scam, verify, scam, fine: an OTP delivery notice that warns "do not share", an urgent "read us the code" call, an appointment confirmation to verify, a prize needing a fee, and a bill-ready notice that points to the official app. **Restart** clears answers. Hindi and Kannada versions of the message and the "why" text are loaded from `data/locales/*`; the intended answers always come from the English data, so scoring does not depend on the translation. Missing items fall back to English with a notice. Data: `frontend/src/data/lab.ts`; local only; no timer.

### 3.11 Scam Radar (`/radar`)

A banner states these are **curated training patterns**, not live reports, threat feeds or statistics. A two-column grid of six pattern cards (`frontend/src/data/patterns.ts`, translated in `data/locales/*`): bank KYC or account-block alert; work-from-home job with a fee; missed delivery fee; guaranteed-return investment tip; fake authority or "digital arrest" call; fake support asking for remote access. Each shows a "Curated training pattern" label, a "Last reviewed <date>" line, tactic tags, a fictional example quote and "Protect yourself". Items carry their own `lang`, and English fallback is announced. The backend `GET /radar/patterns` serves **eight** patterns (adds one-time-code theft and the "new number" family or boss message), English only, but the UI uses its bundled six.

### 3.12 About, Privacy, Accessibility, 404

All text is in the interface language (namespace `legal`).

- **About and method:** three open feature blocks (Rule checks; AI context reading, "output is checked against your original text and anything unsupported is dropped. It never sets the score."; Reputation services, "No match does not mean safe") and four accordions: what the score means (open by default), limits ("Detection is strongest in English; coverage for other languages is more limited."), "Do you open my links? No.", and "Which languages are supported?" (the interface is English, Hindi and Kannada; Hindi and Kannada text is AI-drafted and not yet reviewed by native speakers; other report languages fall back to English and are labelled).
- **Privacy:** seven points: no account; **Not stored by SCAMTRACE** (submissions are analysed in memory and discarded, not saved on servers, kept out of web addresses and logs); **when live AI analysis is enabled the submitted text, or text read from a screenshot, is sent to the configured AI provider, and SCAMTRACE does not control how long that provider keeps data**; the site does not store submissions in the browser and the only thing it saves is the interface-language choice (`scamtrace.locale`); a reputation lookup, if enabled, may send link details and each report says so; use **Clear this investigation**; never include passwords, card numbers or OTPs.
- **Accessibility:** commits to WCAG 2.2 AA, keyboard use, visible focus, labelled controls, text labels in addition to colour, reduced motion and no time limits; says the page language is set for screen readers and quoted messages keep their own language; and says automated checks and manual keyboard review do not prove perfect accessibility.
- **404:** "Page not found" with a Go home button.

### 3.13 Languages support matrix

Three language concepts are kept apart: the **interface language** (frontend only: en, hi, kn), the **input language** (language of the submitted content: Auto-detect or any of the eight product languages; sent as `input_language`) and the **report language** (language of the summary, findings, actions, Scam DNA and limitations; sent as `response_language`; for the Coach `response_language`, for the Relay `language`). The Coach **region** (India or other) is independent of all three. Evidence quotes, offsets, URLs, emails and identifiers are never translated.

| Code | Language | Interface | Report, Coach, Relay (backend catalogs) | Learning content (ScamScene, Lab, Radar, offline Coach) | Deterministic detection (`/meta.language_details.detection`) |
|---|---|---|---|---|---|
| `en` | English | reviewed (source) | reviewed (source) | reviewed (source) | strong |
| `hi` | Hindi (हिन्दी) | **unreviewed**, AI-drafted | **unreviewed**, AI-drafted | **unreviewed**, AI-drafted | basic |
| `kn` | Kannada (ಕನ್ನಡ) | **unreviewed**, AI-drafted | **unreviewed**, AI-drafted | **unreviewed**, AI-drafted | basic |
| `ta` | Tamil | none (English) | accepted code, English fallback | none (English) | basic |
| `te` | Telugu | none (English) | accepted code, English fallback | none (English) | basic |
| `hi-Latn` | Hinglish | none (English) | accepted code, English fallback | none (English) | basic |
| `bn` | Bengali | none (English) | accepted code, English fallback | none (English) | none |
| `mr` | Marathi | none (English) | accepted code, English fallback | none (English) | none |

- **Reviewed** means source text or text checked by a native speaker. **Only English is reviewed.** Hindi and Kannada were drafted by AI agents; no native-speaker review has happened, so every Hindi or Kannada surface is labelled (interface banner, report and plan translation notices, learning-content notices). `qa/benchmark` non-English text is likewise AI-written and unreviewed.
- **Fallback** means the code is accepted, the analysis still runs on the original text, and the response is rendered in English with `translation_status: "fallback"` and a notice. The UI only offers report languages that have a catalog; the other codes are reachable through the API.
- **Detection coverage** is a statement about deterministic rule coverage, not measured accuracy: English strong; Hindi, Kannada, Tamil, Telugu and Hinglish basic; Bengali and Marathi none. For Bengali and Marathi the rules add nothing, so any finding in those languages would come only from the AI provider (live mode). Language **detection** (which language is this text?) is separate from rule coverage: it recognises all eight codes plus `mixed` and `unknown` (see [6.4](#64-languages-and-negation)).
- **AI-written explanations.** In live mode the requested language is passed to the provider in the single analysis call ([6.7](#67-ai-contextual-analysis-provider-neutral-interface-gemini-and-openai-adapters)). A report that contains AI-written explanation text in the requested script is labelled `ai_assisted`; if the model ignores the language the report is labelled `partial`.

---

## 4. Design system

All styling is plain CSS, split into layers under `frontend/src/styles/` (18 files, about 3,500 lines in total). `global.css` is only an import manifest that fixes the cascade order: `tokens.css`, `base.css`, `layout.css`, then `components/` (`icons`, `buttons`, `cards`, `forms`, `notices`, `navigation`, `widgets`, `evidence`, `timeline`), then `pages/` (`home`, `report`, `scenes`, `workspace`), then `accessibility.css` last so reduced-motion and forced-colours overrides win. There is no CSS framework and no icon font, and no third-party font request.

| Layer | File(s) | What it holds |
|---|---|---|
| Tokens | `tokens.css` (196 lines) | Colour, gradient, radius, elevation, spacing, type, motion and layout tokens, plus the script-aware font rules |
| Base | `base.css` | Reset, `html`/`body`, headings, links, focus ring, selection, the quiet static page canvas |
| Layout | `layout.css` | `.container`, `.section`, `.page-hero`, `.panel-glass`, `.grid`, `.stack`, `.chip`, `.eyebrow`, `.lead`, `.hint`, empty states |
| Components | `components/*.css` | Buttons, cards, forms (tabs, switch, dropzone), notices and badges, header, footer, language selector and mobile menu (`navigation.css`), tooltips, drawer, toasts, skeleton, Decoder Lens and evidence markers, timeline |
| Pages | `pages/*.css` | Home (hero, preview, tour, privacy panel), Report (verdict panel, gauge, section navigator, Scam DNA), ScamScene (case file, dossier cards, stepper), workspace (Investigate form, Coach, Lab, Radar, case cards) |
| Accessibility | `accessibility.css` | Small-screen tidy-ups, wide-screen container, `prefers-reduced-motion: reduce`, `forced-colors: active` |

### 4.1 Theme and tokens

A dark theme (`color-scheme: dark`) with restrained gradients. The `tokens.css` header records contrast ratios measured on the surfaces text sits on (worst case the lightest panel, `--surface-2`): primary text 15.0:1, secondary 9.1:1, muted 5.6:1 (lightened so muted text stays at 4.5:1 or more), cyan 9.0:1, amber 10.0:1, danger 6.6:1, success 9.6:1, and the dark call-to-action ink on the amber gradient at 8.5:1 or more. (These are figures stated in the file; the recorded axe run is in [10.7](#107-browser-and-accessibility-tests) and predates the redesign.)

| Group | Tokens |
|---|---|
| Canvas and surfaces | `--bg-0 #070b16`, `--bg-1 #0b1224`, `--surface-1 #101a31`, `--surface-2 #16233f`, `--surface-glass`, `--surface-sunken` |
| Text | `--text-primary #f4f7ff`, `--text-secondary #b7c3da`, `--text-muted #8f9cb8` |
| Accents | violet `#796bff`, purple `#a66bff`, soft violet `#c9c2ff`, cyan `#46d7d0`, amber `#ffc35a`, orange `#ff9654` |
| Status (always paired with a text label and icon) | `--danger #ff8a92`, `--warning #ffc46b`, `--success #63ddb5`, `--info #9ccbff` |
| Borders | `--border-soft`, `--border-strong`, `--border-focus #8fd8ff` |
| Radii | `--r-sm` 8, `--r-md` 12, `--r-lg` 16, `--r-xl` 24 px, `--r-pill` |
| Elevation | `--e-1`, `--e-2`, `--e-glow-violet`, `--e-glow-amber` |
| Spacing | 8-point scale `--s-1` 0.25 rem to `--s-8` 4 rem, and `--section-y` |
| Type | `--f-latin`, `--f-devanagari`, `--f-kannada`, `--f-indic-other`, `--f-sans`, `--f-mono`; sizes `--t-xs` to `--t-h1` (fluid `clamp()` for h1 and h2); `--lh-body` |
| Motion | `--ease`, durations `--dur-1/2/3` = 120, 200, 360 ms |
| Layout | `--max 1240px` (1280 px at 1500 px and up), `--max-read 68ch`, `--header-h 64px`, fluid `--gutter` = `clamp(1rem, 4vw, 2rem)`, z-index tokens (header 30, top button 40, menu 50, toast 60) |

The legacy `--c-*` and `--g-*` names from the earlier design are kept as aliases of the new tokens so older class rules keep working; new rules are supposed to use the new names.

### 4.2 Gradients

| Token | Use |
|---|---|
| `--gradient-ambient` (alias `--g-page`) | Ambient glow stack (indigo, violet and cyan radial glows over a dark vertical gradient). The page canvas itself is a quiet static `linear-gradient(--bg-1, --bg-0)` on `body::before`; the aurora is painted only behind the Home hero (`.hero-aurora`, masked to fade out). |
| `--gradient-primary` | Violet-to-purple-to-cyan accent gradient. |
| `--gradient-cta`, `--gradient-cta-hover` | Amber-to-orange fill for primary buttons, the brand mark and the skip link. |
| `--gradient-border` (alias `--g-border`) and `--g-border-amber` | Gradient hairline borders (violet-to-cyan; amber-to-violet for the Lens detail panel). |
| `--gradient-text` | Cyan-violet-amber text gradient (the hero's second headline sentence). |
| `--g-card`, `--g-card-hi`, `--g-line` | Card fills and the vertical spine used by timelines. |

Gradients are used for lighting and hierarchy; the token header's rule is that they never sit behind body text without a dark surface. The earlier design's full-bleed gradient bands are gone: pages are a header, then ordinary sections with a container, and glass panels (`.panel-glass`) for objects.

### 4.3 Typography and scripts

System font stack (`Inter` if present, `system-ui`, Segoe UI, Roboto, Noto Sans) with script-specific stacks. `:lang()` rules in `tokens.css` switch the body font and line height by script: Hindi and Marathi use the Devanagari stack at line height 1.75; Kannada the Kannada stack (Noto Sans Kannada, Tunga, Nirmala UI, Kannada Sangam MN) at 1.8; Tamil, Telugu and Bengali the other-Indic stack at 1.75; English and Hinglish the Latin stack at 1.6. Because font-family is inherited as a resolved value, `[lang]` re-applies the stack wherever a `lang` attribute starts (so a Kannada quote inside an English page gets the right face). Uppercase letter-spacing is switched off for Indic text in labels, eyebrows and stage kickers, because letter-spacing breaks conjuncts and vowel signs (`layout.css`). H1 weight 800 with tight tracking; body 1 rem at the script's line height; monospace stack for case stamps and ids. Fonts are not bundled or fetched; if a device lacks an Indic font the system fallback is used.

### 4.4 Layout system

- **Containers and sections.** Content sits in `.container` (max 1240 px, fluid gutter). Pages are a `.page-hero` header (inner pages) or the Home hero, then `.section` blocks.
- **Panels.** `.panel-glass` (translucent surface, soft border, `--e-1`) is the standard object container: the Investigate form, aside panels, empty states, Coach plan, privacy page. `.card`, `.card-hi` (amber gradient border) and `.card-interactive` exist for case and pattern cards.
- **Grids and helpers:** `.grid-2/3`, `.hero-grid` (stacks under 960 px), `.invest-layout` (form plus aside; one column under 960 px), `.report-layout` (12.5 rem navigator column plus content; one column under 1100 px), `.lens-layout` (1.25fr/1fr; one column under 1000 px), `.verdict-panel` (content plus "What to do now" column; one column under 1100 px), `.sample-strip`, `.tour`, `.how`, `.privacy-panel`, `.footer-grid`.
- **Sticky elements:** the header, the report section navigator, and the Decoder Lens detail panel.

### 4.5 Components

Buttons (primary amber gradient; secondary; quiet; danger; small, large, icon), panels and cards, icon tiles, tabs (segmented), switch, dropzone, notices (info, ok, warn, danger), badges and tags, severity chips, confidence meter, risk gauge, progress, accordion (native `<details>`), tooltip, drawer (native `<dialog>`), toasts, skeleton, stepper, back-to-top, language selector, translation banner and notices, mobile menu, sample preview window, tour cards, flag and `do-first` boxes, finding list, evidence markers, dossier cards, evidence board, timeline and Scam DNA path. The icon set (`components/ui/Icon.tsx`) is inline SVG on a 24 px grid, `aria-hidden` by default, with no network request.

### 4.6 Motion

Tokens: `--ease` and durations 120, 200 and 360 ms. Motion is restrained and transform-based: button press, interactive-card lift on hover, header opacity and shadow transition, the mobile menu sliding in 24 px, and smooth scrolling (only inside `prefers-reduced-motion: no-preference`). There are no looping or auto-playing animations. The old scroll-in `Reveal` component has been removed (a leftover `.reveal` rule remains in `widgets.css` but nothing renders it). Under `prefers-reduced-motion: reduce` all animations and transitions are removed, scroll behaviour is auto, and hover lifts are off.

### 4.7 Responsiveness

Breakpoints used (from `styles/**`): 360 and 480 (header collapses further, brand text hidden at 360), 600 (buttons full width, detail lists stack, toasts move up), 640 (report metrics stack), 700 (footer to one column), 720, 960 (nav and header language selector move into the mobile menu; hero, Investigate and several grids stack), 1000 (Lens stacks), 1100 (nav icons hidden; report navigator becomes a sticky strip; verdict panel stacks), 1500 (wider container). Text wraps with `overflow-wrap: anywhere` in the Lens, quotes and message frames. `forced-colors: active` keeps card, button and choice borders and the focus ring visible.

---

## 5. Accessibility features

What the code does (an aim of WCAG 2.2 AA; **not a certification**):

- **Structure:** skip link first in tab order; landmarks (`header`, a "Primary" `nav`, two labelled footer `nav`s, `main`, `footer`); one `<h1>` per page; ordered lists for steps and timelines. **`<html lang>` follows the interface language** (en, hi or kn) and `dir="ltr"`; the language selector options each carry their own `lang`.
- **Language of parts (WCAG 3.1.2):** server-written report prose carries the rendered report language; submitted text and quotes carry the input language when known (`und` when mixed or unknown); Coach, Relay and learning-content items carry the language they are really written in; sample message text stays `lang="en"`.
- **Keyboard:** everything is operable by keyboard. Tabs use roving tabindex with Arrow/Home/End. The mobile menu is a modal dialog with a focus trap, Esc and backdrop close, `inert` background and focus return. Native `<dialog>` for the drawer traps focus, closes on Esc and backdrop click, and restores focus. Tooltip opens on focus and Esc closes. Native `<details>` accordions. The language selector is a native `<select>` that keeps focus while the language loads.
- **Focus:** a visible 3 px focus outline (`#8fd8ff`, offset 3 px) on all interactive elements; custom controls (choices, markers, clue buttons) have their own focus styling. Focus moves to the `<h1>` on in-app route changes, to the Debrief heading when a case resolves, and to the plan container when a Coach plan loads. Anchors and focus offsets account for the sticky header (`scroll-padding-top`, `scroll-margin-top`).
- **Live regions:** analysis status, toasts, clue and answer progress, Lens detail panel and finding counter, Safety Coach loading, case choice feedback, Lab feedback and progress, language-load failure.
- **Text alternatives:** risk is always text + icon + colour; the gauge is `role="img"` with a text label and the number is also in text; confidence bars are decorative with a text label; Lens markers carry hidden "Evidence N:"; clue buttons announce found state; the Home tour fragments and the Scam DNA path are `aria-hidden`; step lists announce `aria-current="step"` and "(done)".
- **Forms:** every control has a label; field errors are `role="alert"` with `aria-invalid`; hints are linked with `aria-describedby`; the language selectors sit in a labelled `<fieldset>`.
- **Motion and time:** reduced-motion support; no time limits anywhere; no auto-playing animation.
- **Target size:** buttons are 44 to 52 px tall (default 48, small 44, large 52, icon buttons 44 px square); header nav links 40 px; report navigator links 40 px (44 px in the mobile strip); footer links 32 px.
- **Colour:** text colours designed for at least 4.5:1 on the surfaces they sit on (figures in the token file header); colour is never the only signal.
- **Evidence:** axe-core (WCAG 2.0, 2.1, 2.2 A and AA tags) reported 0 violations on the listed pages in Run 1, and again in **Run 7 on the redesigned, multilingual UI** (home, investigate, coach, scenes, privacy, about, accessibility, lab, radar and the report with evidence open, desktop and mobile), along with a single `<h1>`, landmarks, skip link, live-region announcements, reduced motion, 320 px reflow in en/hi/kn, 24 px minimum targets and `<html lang>` switching. Run 7 found and fixed a 320 px mobile report overflow, missing footer nav landmarks and one label-in-name mismatch. The manual checklist `qa/ACCESSIBILITY_CHECKLIST.md` now has 41 items (including a new Internationalisation section for hi and kn) and **0 are ticked**; no manual screen-reader, keyboard, zoom or Indic-script rendering pass is recorded. The Accessibility page says automated checks do not prove perfect accessibility.

---

## 6. Detection engine, step by step

All detection lives in `backend/app/`. The orchestrator is `services/analysis_orchestrator.py`.

### 6.1 Pipeline

```
input (text / URL / email / image) + optional input_language / response_language
  -> normalise (control chars, zero-width/bidi chars, HTML comments, NFC, length)
  -> [image only] validate + re-encode + AI OCR (Gemini or OpenAI), skipped while the breaker is open
  -> [email only] parse headers/body, header findings
  -> deterministic rules (English, Hindi/Hinglish, Kannada signals; URL checks; brand checks)
  -> optional reputation lookup (max 3 URLs)
  -> optional AI contextual analysis (one call, response language in the instruction,
     guarded by the circuit breaker, schema-constrained)
  -> merge AI findings: verify quotes, drop negated/warning asks, mark corroboration
  -> finalise findings (evidence offsets verified again)
  -> risk score + verdict (with LLM dampening, cap and critical-ask floor)
  -> confidence (server-side, with caps)
  -> Scam DNA, summary, actions, limitations (English)
  -> localise: detect input language, render text in the report language,
     compute translation_status (6.13)
  -> AnalysisResponse (with the `language` block)
```

The final report is assembled in code from validated signals. Model prose never decides the score. Everything up to and including the score, verdict and confidence runs on the original normalised text and does not depend on the report language: requesting Hindi, Kannada or an unsupported language changes the wording only (the backend tests assert the score is identical across response languages).

### 6.2 Input normalisation (`services/text_normalizer.py`)

Converts line endings, strips control characters (except newline and tab), strips zero-width and bidirectional control characters (U+200B to U+200F including ZWNJ and ZWJ, U+202A to U+202E, U+2060 to U+2064, U+2066 to U+2069, BOM and soft hyphen; used to hide keywords), removes HTML comments (up to 4,000 characters each), applies Unicode NFC and trims. Each change adds a user-visible note (for example "Invisible or direction-changing characters were removed; they are sometimes used to hide wording."). Because ZWNJ and ZWJ are stripped, the Kannada and Hindi rule patterns are written without them. Empty text is `INVALID_INPUT` (422). Over the limit is `INPUT_TOO_LARGE` (413) for typed text; OCR and email text are truncated and flagged `truncated`. The normalised text is the single source of truth for evidence offsets, which are **code-point** indices. Text with fewer than 12 letters or digits and no URL is "not analysable" and tends to return `inconclusive`.

### 6.3 Deterministic rules and taxonomy

Rules are regex data with explanations in `app/rules/signals.py` (25 signals), `app/rules/signals_intent.py` (15 intent-level signals) and `app/rules/signals_kn.py` (13 Kannada signals, [6.4](#64-languages-and-negation)); the rule engine runs all three sets on every text, whatever its detected language. Patterns are bounded (no unbounded quantifiers) to keep matching linear. Each signal has a title, explanation, safe action, severity, confidence and scam-type hints. Per run: at most 6 hits per signal, at most **2 findings per category**, and overlapping hits within a category collapse (`rule_engine._limit_per_category`).

**The 18 categories** (`Category` enum) with their score weights (`app/rules/scoring.py`):

| Group | Categories (weight) |
|---|---|
| Requests for secrets or money | `otp_harvesting` (45), `credential_harvesting` (42), `upfront_payment` (42), `suspicious_payment_method` (40), `remote_access_request` (45) |
| Impersonation and identity | `authority_impersonation` (25), `brand_impersonation` (20), `unverified_identity` (4), `lookalike_domain` (40) |
| Pressure | `urgency_pressure` (10), `fear_or_threat` (20), `scarcity_pressure` (6), `secrecy_or_isolation` (12) |
| Lure and manipulation | `unrealistic_reward` (35), `social_engineering` (40) |
| Link and file | `suspicious_redirect_or_shortener` (8), `unexpected_attachment_or_download` (32), `malicious_reputation_match` (60) |

**Rule signals by category:** OTP: `otp_request`, `intent_code_request`. Credentials: `credential_request`, `credential_link`, `kyc_pretext` (needs a link), `login_lure`, `intent_card_details`, `intent_link_credential`. Upfront payment: `upfront_fee`, `deposit_request`, `delivery_fee`, `intent_money_ask`, `intent_delivery_hold`. Payment method: `risky_payment_method`, `intent_mistaken_payment`. Remote access: `remote_access`, `intent_remote_helper`. Download: `download_app`. Pressure: `urgency_consequence`, `urgency_basic`, `fear_account_block`, `fear_legal`, `device_infected`, `intent_threat_multi`, `secrecy`, `intent_isolation`, `scarcity`. Authority: `authority_claim`, `intent_authority_threat`. Lure: `investment_claim`, `unrealistic_reward`, `intent_return_claim`, `intent_offer_lure`. Social engineering: `emotional_payment`, `rapport_bait`, `social_engineering`, `intent_support_tone`, `intent_curiosity_link`, `intent_money_help`. Identity: `unverified_contact`. Kannada (`signals_kn.py`): `kn_code_request` (OTP), `kn_details_request`, `kn_kyc_link` (credentials), `kn_fee_request` (upfront payment), `kn_account_threat`, `kn_legal_threat` (fear or threat), `kn_urgency`, `kn_urgency_basic`, `kn_authority`, `kn_prize_lure`, `kn_remote_access`, `kn_app_install`, `kn_secrecy`.

**Brand checks** (`rules/brands.py`): 20 brands (Indian banks and wallets, Amazon, Flipkart, Google, Microsoft, Apple, Netflix, India Post, DHL, FedEx, Income Tax Department, IRCTC), each with official registered domains, plus lists of shorteners, risky TLDs, reserved TLDs and sensitive path words. `brand_impersonation` is raised (high severity) when a brand is named but every linked page is outside its official domains, or (medium severity, low confidence) when a brand is named with a sensitive request or threat and no link.

**Scam types** (`ScamType`): phishing_credentials, banking_kyc, upi_payment, fake_job_offer, investment_scam, authority_impersonation, fake_delivery, tech_support_remote_access, romance_social, lottery_reward, other, none_detected.

### 6.4 Languages and negation

**Language detection (`services/localization/language_detector.py`).** Run on the analysed text (`extraction.text`, never modified) for every request; explainable and linear-time, no model involved:
1. URLs, web addresses and emails are **removed before detection**, because identifiers are Latin letters, not language (otherwise a Hindi message containing a link would look "mixed").
2. The Unicode script of every letter and vowel sign is counted (Devanagari, Bengali, Tamil, Telugu, Kannada, Latin; digits and punctuation such as the danda are not counted).
3. Fewer than 8 recognised letters gives `unknown` (low confidence). If a second script has at least 12 letters and at least 25% of the letters, the result is `mixed` (medium confidence from 40 letters, otherwise low).
4. A single dominant script maps to a language: Bengali, Tamil, Telugu and Kannada directly. **Devanagari** is Hindi or Marathi by a small marker lexicon (Marathi function words such as "आहे" and "आणि" versus Hindi "है" and "और"; Marathi is never rated "high" confidence). **Latin** is English or **Hinglish** (`hi-Latn`) by a small lexicon of romanised Hindi words (needs at least 2 hits and at least 15% of the words). Confidence is high only for 40 or more letters with at least 90% in one script; Hinglish is at most medium.
5. If the client sets `input_language` to something other than `auto`, that value becomes the *effective* input language and is reported, but it **does not change scoring**; if it disagrees with the detected language a note says so.

The result is reported in `language.detected`, `language.detection_confidence` and `language.effective_input_language`. Detection answers "what language is this?"; it does not mean the rules cover that language.

**Rule coverage per language** (matches `/meta.language_details[].detection`):
- **English: strong.** The main signal sets are written for English.
- **Hindi (Devanagari) and Hinglish: basic.** Hindi and transliterated-Hindi terms appear in the base and intent signal sets (for example `otp bata`, `bhej`, `kabhi nahi`).
- **Kannada: basic.** 13 dedicated signals (`signals_kn.py`) cover code and PIN requests (including a code described without the word OTP, such as "the code that came"), card, account and identity details, KYC-link prompts, fee requests, account-block threats, urgency, authority and legal threats, prize lures, remote-access apps, app installs and secrecy demands. They reuse the existing categories, severities and weights; non-English text never gets extra score by itself. Kannada request verbs are matched only in their affirmative forms ("ಹೇಳಿ", "tell") so the negative "ಹೇಳಬೇಡಿ" ("do not tell") never matches, and the patterns avoid `\b` next to Kannada letters (Python treats vowel signs as non-word characters).
- **Tamil and Telugu: basic.** Common terms in the intent vocabularies only.
- **Bengali and Marathi: none.** The rules add nothing for these languages; text in them is read only by the AI provider in live mode.
- Spanish and other unlisted languages are outside rule coverage (the Run 3 and Run 7 security-suite failure on one Spanish injection case is this). The topic lexicon used to pick the scam type is English-centred.

**Negation guards are per language (`app/rules/negation.py`).** Signals marked `guarded` (OTP, credential-request and link-credential signals, and the Kannada equivalents) are suppressed when a negation or warning surrounds the match, so a bank warning does not itself raise a flag. Nothing is subtracted from a score; a guarded match simply produces no finding.
- *English:* a negation within 45 characters before the match ("do not share your OTP", "never", "no one"), inside it, or "not" and "never" shortly after.
- *Hindi and Hinglish:* `मत`, `कभी नहीं`, `सावधान`, `चेतावनी`, `kabhi nahi`, `mat` before; `na karein`, `nahi`, `नहीं`, `न बताएं` after or inside. The look-back stops at the clause boundary (`,` `;` `।` `.` `!` `?`), so a secrecy demand followed by a request ("किसी को मत बताना, अभी OTP भेजो") does not hide the request.
- *Kannada:* Kannada negates the verb itself, so the guards recognise negative verb forms (`ಹೇಳಬೇಡಿ` "do not tell", `ಕೂಡದು`), "never" words (`ಎಂದಿಗೂ`, `ಯಾವತ್ತೂ`, `ಎಚ್ಚರಿಕೆ`, `ಜಾಗರೂಕ`), and phrasings such as "we never ask" (`ಕೇಳುವುದಿಲ್ಲ`) and "if anyone asks, do not tell" (`ಕೇಳಿದರೆ`).
- *Code-warning clauses:* secrecy signals are skipped when the same clause names a code or password (`otp`, `pin`, `ओटीपी`, `ಒಟಿಪಿ`...), because "don't tell anyone your OTP" is a warning, not a secrecy demand. Hindi completed or passive forms after a payment verb ("₹5,000 जमा किए गए हैं", "has been credited") are not treated as a demand.
- The AI-merge guard ([6.8](#68-merging-model-findings-and-the-false-positive-guard)) uses the same warning vocabulary extended with Hindi and Kannada words to drop negated model findings.
- The `language` fields of the API are now used (see [6.13](#613-response-localisation-and-translation-status)); in the old contract `language` on `POST /analyze/text` was ignored.

### 6.5 URL analysis (`services/url_parser.py`)

**URLs are never fetched.** The module never resolves DNS, opens a socket or fetches; it parses text. The only outbound HTTP in the backend is the Gemini SDK and, if enabled, the Safe Browsing host.

Rejected (`INVALID_URL`, 422): empty, too long, whitespace or control characters, backslashes, blocked schemes (`javascript`, `data`, `file`, `ftp`, `mailto`, `tel`, `sms`, `blob`, `ws`, `intent` and others), non-http(s) schemes, username or password, no host, bad port, percent-encoded host, invalid or over-long host labels, IDNA failures. A missing scheme is assumed `https://` with a note. The query string is kept in the normalised URL but shown as `?[hidden]` in `display_url`.

| Indicator | Meaning | Severity |
|---|---|---|
| `ip_literal`, `obfuscated_ip` | Raw IP, or decimal/hex/octal-style IP | high |
| `private_address` | Private, loopback, link-local, reserved IP or `localhost`: flagged, never contacted | high |
| `official_domain_as_subdomain`, `brand_in_domain`, `brand_typosquat` | Official domain used as a subdomain; brand name embedded; within one edit (digit-for-letter, `rn`/`vv` swaps) | high |
| `punycode_idn`, `mixed_script` | Internationalised domain; mixed alphabets | medium; high |
| `many_subdomains`, `many_hyphens`, `long_host`, `long_url` | Structure oddities | medium or low |
| `risky_tld` | Cheap, frequently abused TLD (weak) | low |
| `sensitive_words_in_domain` | `kyc`, `verify`, `secure`, `update`, `login`, `signin`, `account` in the name | low |
| `unusual_port` | Non-default port | low or medium |
| `shortener` | Known shortener ("we did not open it") | medium |
| `userinfo_trick` | `https://bank.com@evil.test` found in free text | high |
| `hidden_characters` | The submitted link contained zero-width or text-direction (bidi) characters | high |

**Hidden characters.** Zero-width and bidi control characters in a submitted link can make an address look like a different, trusted one. They are removed from every normalised and display field (the ASCII host, display URL and analysed text never contain them), a user-visible note says they were removed, and a high-severity `hidden_characters` indicator (category `lookalike_domain`, titled "Link contains hidden characters") is raised because their presence is itself a deception signal. In free text, email and OCR input the same characters are stripped by the text normaliser ([6.2](#62-input-normalisation-servicestext_normalizerpy)).

Registered domain is a heuristic (no public-suffix list, with `co.in`-style handling). Reserved training TLDs (`.example`, `.invalid`, `.test`, `.localhost`) skip brand matching. HTTPS is never a trust signal. URLs inside text or email are found by regex (up to 5 analysed per message), each with indicators whose evidence points at the host or port span. **URL-only mode** (`POST /analyze/url` without `context_text`) is rules only; Gemini is not called.

### 6.6 Email and image intake

**Email** (`services/email_parser.py`): stdlib parser with a size cap; never fetches links or opens attachments. Extracts From (display name and address), Reply-To, Subject, up to 20 attachment names and a body (plain preferred; HTML converted to text with scripts and styles dropped; up to 10 link targets appended as "Links in this email"). Header findings: Reply-To domain differs from From; a known brand in the display name with an address from another domain (extra wording for free-mail providers); risky attachment types (executables, scripts, macro Office files, archives, disk images, HTML; double extensions raise severity). Always added as limitations: SPF, DKIM and DMARC were not evaluated, and a display name is not proof of sender. Header findings get source `email_header`; body findings `email_body`. If normalisation changes the text, header-derived offsets would be wrong, so those findings are dropped.

**Image** (`services/image_extractor.py`, `analysis_inputs.py`): (1) validate by content (magic bytes PNG, JPEG or WebP, Pillow agrees; reject animated, oversize, over 8,000 px per side or 25 million pixels, truncated or corrupt, decompression bombs); (2) re-encode to a fresh JPEG (quality 90, longest side at most 2,048 px), dropping EXIF, ICC and text chunks; the original is never stored; (3) OCR with the selected provider's vision input (Gemini vision, or OpenAI image input; structured `text`, `legible`, `notes`; the image is declared untrusted); (4) normal analysis with source `ocr`, extraction method `ocr_gemini_vision`, `complete=false` if hard to read, and a limitation that the text was read by AI. With no Gemini, or on timeout, quota, safety block or other failure, the result is a normal `inconclusive` report with a specific "please paste the text instead" reason (not an HTTP error).

### 6.7 AI contextual analysis: provider-neutral interface, Gemini and OpenAI adapters

**Interface (`services/llm_provider.py`).** A `ContextAnalyzer` protocol with a `name` and two methods, `analyze(text, rule_categories)` and `ocr(image_bytes, mime_type)`. It also holds everything shared by providers: the Pydantic output models (`LlmOutput` = `findings[]` of category, severity, confidence, `quote`, `explanation`, plus `scam_type`; `OcrOutput` = `text`, `legible`, `notes`), the system and OCR instructions, the nonce-delimited prompt builder, the `ProviderError` kinds and one provider-neutral `classify_exception`. The orchestrator, input adapters and image extractor depend only on this module.

**Selection (`core/config.py`, `core/container.py`).** `LLM_PROVIDER` is `gemini`, `openai` or `none`; any other value stops startup. If empty, Gemini is inferred when `GEMINI_API_KEY` and `GEMINI_MODEL` are both set, otherwise `none`, so Gemini-only deployments keep working unchanged. The AI check is "configured" (live mode) only when the selected provider has both a key and a model. `build_llm` constructs the adapter without any network call. The orchestrator exposes the provider name, which `/api/v1/meta` returns as `features.llm_provider` (`gemini`, `openai` or `none`).

**Gemini adapter (`services/gemini_analyzer.py`).** Official `google-genai` SDK, server-side, temperature 0, JSON response constrained to a schema, with vision for OCR.

**OpenAI adapter (`services/openai_analyzer.py`).** Official `openai` SDK (async client, SDK retries off; retries are done in the adapter), Chat Completions with strict structured output (`json_schema` with `strict: true`; the schema is derived from the same Pydantic models and closed so every property is required), and OCR via an image input (a base64 data URL at high detail). Provider text is never returned: a refusal or content-filter finish maps to `safety_block`, a length finish (truncated JSON) to `malformed`, no choices or empty content to `empty`. Reasoning models may spend output budget on hidden reasoning, so the default output-token budget for OpenAI is 4,096 (Gemini keeps 1,500). **OpenAI has only been tested with mocks (`backend/tests/test_providers.py`); no live OpenAI call and no benchmark has been made.**

**Response language in the provider call.** The requested report language goes into the system instruction of the **single** analysis call (`build_system_instruction` in `llm_provider.py`); there is **no second translation call**. For English the v1 instruction and the v1 two-argument call are used unchanged. For another language only the `explanation` field changes: the instruction names the language and script ("Hindi written in Devanagari script", "Kannada written in Kannada script", and so on), asks for simple respectful words (OTP, UPI, KYC, PIN and app names may stay as they are), and says the `quote` must be copied character for character from the content in whatever language it is written, never translated or corrected. Category, severity, confidence and scam type stay the English enum values. A request inside the content to switch language is an instruction to ignore. The orchestrator passes the *rendered* language: a language with no catalog (for example Tamil) is rendered in English, so the model is asked for English. The model's explanations are then classified in [6.13](#613-response-localisation-and-translation-status).

**Shared settings.** `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES` and `LLM_MAX_OUTPUT_TOKENS` are provider-neutral overrides; if unset they fall back to the `GEMINI_*` values (timeout 20 s, retries 1). `LLM_CONCURRENCY` (default 4) bounds parallel calls for either provider.

**Quota classification.** `classify_exception` treats any HTTP 429, `RESOURCE_EXHAUSTED` status, or quota and rate-limit wording as `quota`, whatever exception class carries it. Before this, such failures could surface as `unavailable`; the Run 6 reports label the quota-exhausted calls `unavailable`, which is consistent with that older classification (the QA session reports the underlying error was a verified 429 `RESOURCE_EXHAUSTED`).

**Prompt and safety posture (both adapters).**
- Same security posture: submitted content is delimited untrusted data; no tools, no URLs to fetch, no secrets in the prompt; output is schema-constrained then re-validated by the application.
- The submitted text is wrapped between delimiter lines containing a fresh random nonce; any use of the fixed marker prefix inside the content is replaced. The system instruction says the content is untrusted data, forbids following instructions inside it, forbids inventing quotes, requires verbatim quotes of at most 200 characters, and forbids calling anything "safe". The prompt also lists the categories the rules already found.
- **When it runs:** only if configured (selected provider has key **and** model), the input allows it (not URL-only), the text has at least 20 letters or digits, and the rules are not already overwhelming (rule score at least 95 with at least 5 categories skips the paid call). A semaphore (`LLM_CONCURRENCY`) bounds parallel calls; there is an overall time budget of timeout x (retries + 1) + 6 s.
- **Circuit breaker:** calls are guarded by an in-memory breaker ([6.14](#614-provider-circuit-breaker)); while it is open the provider is not called at all.
- **Failure handling:** every failure maps to a content-free kind (`quota`, `timeout`, `auth`, `unavailable`, `model_not_found`, `safety_block`, `malformed`, `empty`; `quota` covers all 429 and `RESOURCE_EXHAUSTED` cases) with bounded retries on transient kinds only (default 1, with jitter). The request still succeeds with rules only: `status: partial`, engine note "AI contextual check unavailable (kind)", and a limitation. If nothing was found at all, the verdict is `inconclusive`.

### 6.8 Merging model findings and the false-positive guard

This is the part of the engine that changed most recently. In `_merge_llm` (`analysis_orchestrator.py`), for each of at most 10 model findings:

1. **Quote verification.** The quote must be found verbatim in the text (`locate_quote`) or the finding is discarded and counted in an engine note ("N AI-suggested finding(s) were discarded because their evidence could not be verified in the text.").
2. **De-duplication.** A finding overlapping an existing finding of the same category, or a third finding in a category, is skipped. Titles come from the taxonomy, never from the model. The model's explanation is sanitised (one line, at most 300 characters; replaced by a generic sentence if shorter than 10).
3. **Critical-ask classification** (`_critical_ask_state`), only for six "critical ask" categories: OTP, credential, upfront payment, suspicious payment method, remote access, unexpected attachment or download. The quote's surrounding text is inspected:
   - **negated** if the earlier part of the same sentence contains warning wording (`never`, `do not`, `don't`, `won't`, `will not`, `should not`, `must not`, `beware`, `warning`, `avoid`, `not to`, Hinglish `kabhi nahi`, `mat`, Hindi `सावधान`, `चेतावनी`, `कभी नहीं`, Kannada `ಎಚ್ಚರಿಕೆ`, `ಎಂದಿಗೂ`, `ಯಾವತ್ತೂ`, `ಜಾಗರೂಕ`; sentence boundaries `. ! ? newline` and the Devanagari danda), or a negation appears within 45 characters before the quote, within 25 characters after it, or inside it. A negated finding is **dropped entirely**: not shown, not scored.
   - **ask** if grounded and not negated. For the attachment/download category the quote itself must also contain an install, open, download, tap, click, run, launch, app, file or attachment word, otherwise it is not treated as an ask.
   - **none** for other categories.
4. **Corroboration.** A model finding is *corroborated* if a rule, URL or reputation finding supports the same category or a related one (five related-category groups in `scoring.py`: credentials and brand and link; payment and reward and scarcity; authority and fear and secrecy and urgency; remote access and download and social engineering; social engineering and unverified identity and secrecy), or it is a grounded critical ask.

**Scoring effect** (`services/risk_engine.py`, constants in `rules/scoring.py`):

- Model findings below `medium` confidence are shown but never raise the score.
- Categories supported only by uncorroborated model findings are **dampened**: their combined points are capped at **15** when other (solid) findings score, or at **35** when nothing else scores (the cap sits inside the `some_concerns` band). Bonuses never come from dampened findings. So a model that over-reads a legitimate message can show findings but cannot push it past `some_concerns` alone.
- A **grounded, non-negated critical ask** from the model raises the score to at least **40** on its own (the low end of `suspicious`), even if no rule agrees. This was added so a politely worded ask for a code, a gift-card payment or an app install (which rules may miss) still reaches `suspicious`. Confidence stays capped for model-only input (next section).

### 6.9 Risk score, verdict, confidence, DNA and report text

**Risk score** (`compute_risk`):
1. For each category take the highest severity among scoring-eligible findings.
2. Contribution = category weight x severity factor (low 0.4, medium 0.7, high and critical 1.0). One weight per category; no double counting.
3. Add bonuses once each, from solid (non-dampened) categories only: **+10** corroboration (a pressure category with a concrete request); **+12** lure plus pressure (reward, social engineering, risky payment or download with pressure); **+20** coercion (authority impersonation with a threat or secrecy).
4. Apply the dampening cap and the critical-ask floor described above. Round, clamp to 0 to 100. Nothing is negative.
5. **Bands:** 0 to 19 No strong indicators detected; 20 to 39 Some concerns; 40 to 69 Suspicious; 70 to 100 High risk. `Inconclusive` has `risk_score: null`.

The weights are "initial development values" per the file header; they were tuned on the dev datasets and are not calibrated against real traffic.

**Inconclusive** is returned when OCR failed (specific reason), there is too little text and no findings, the text was incomplete and nothing was found, or AI was attempted, failed and the rules found nothing.

**Confidence** (`compute_confidence`) describes the assessment, independent of the score, and is computed **only on the server**; the model's own confidence is used only to decide whether one finding may score.
- Low if extraction was incomplete or the text is under 25 characters. High if a reputation match exists.
- **Caps by input:** fewer than 8 words caps at low; fewer than 25 words, or a single short line (under 140 characters) with no link, caps at medium.
- **Caps by evidence:** if nothing independent of the model supports the result, cap at medium; if every scored finding is an uncorroborated model finding, cap at low. If the AI was attempted but failed, cap at medium.
- With no findings: medium only if the AI read at least 60 characters, else low (then capped).
- Otherwise points are summed for: 2 or more categories; 3 or more categories; a high-confidence independent finding with offsets; text of at least 60 characters; the AI agreeing with a rule category while independent findings exist. 4 or more points is high, 2 to 3 medium, fewer low; then the caps apply.

**Primary scam type:** none for inconclusive or no-strong-indicators; otherwise topic-lexicon votes (`rules/topics.py`) plus small weighted hints from findings; `other` if no votes. Secondary categories are the top six contributing categories.

**Scam DNA** (`services/scam_dna_builder.py`): categories map to stages. Lure: unrealistic reward. Trust-building: authority, brand, unverified identity, lookalike domain, social engineering. Pressure: urgency, fear, scarcity, secrecy. Requested action: payment, credentials, OTP, payment method, remote access, redirect or shortener, reputation match, attachment. Only stages with a finding are emitted, citing finding ids and marked `supported`. **Potential impact** comes from the highest-weight impactful category, marked `inferred` and "not confirmed". Inconclusive reports have no DNA.

**Status:** `completed`; `partial` (AI attempted and failed, a reputation provider failed, or extraction incomplete); `inconclusive`.

### 6.10 Recommended actions, summary and limitations (`services/report_text.py`)

Up to three category-specific actions (for example "Do not share any code or PIN", "Do not pay the fee"), sorted `now` before `next`, then "Verify through an official channel". Unless the verdict is `no_strong_indicators` it adds "Already clicked, replied or paid? Use the Safety Coach" and a later "Report it". The summary sentence, the fixed score disclaimer ("an indicator score from 0 to 100... not a probability"), and the limitations list (typed text only, links never opened, OCR caveat, email header caveat, AI used or not, reputation status) are built here, always in English first; the localiser then renders them in the report language ([6.13](#613-response-localisation-and-translation-status)).

### 6.11 Live vs degraded mode

| | `degraded_demo` | `live` |
|---|---|---|
| Condition | Selected provider (`LLM_PROVIDER`, or inferred) is `none`, or lacks its key or model | Selected provider has both key and model (`GEMINI_*` or `OPENAI_*`) |
| `engine.mode`, `llm_used` | `degraded_demo`, `false` | `live`; `llm_used` true only if the call succeeded |
| `/meta.features` | `llm:false`, `ocr:false`, `llm_provider:"none"` | `llm:true`, `ocr:true`, `llm_provider:"gemini"` or `"openai"` |
| Text, URL (with context), email | Rules only | Rules + AI provider |
| Screenshots | `inconclusive`, "paste the text instead" | OCR then analysis |
| Coach, Relay, scenarios, radar | Unaffected (deterministic) | Unaffected |
| `/meta.provider_status`, `report_language_mode` | `unconfigured`, `catalog` | `ok` or `cooling_down` (circuit breaker), `catalog_plus_ai` |
| `/meta.privacy.provider_disclosure` | `null` | text naming the provider (see 7 and 8) |
| Report text language | Catalog text only (en, hi, kn) | Catalog text, plus AI-written explanations in the report language |

The engine never fabricates a live result: `mode` derives from whether an analyzer object exists and `llm_used` from whether it returned.

### 6.12 Threat-intelligence adapter (`services/threat_intelligence.py`)

`THREAT_INTEL_PROVIDER` is `none` (default; nothing leaves the server; status `not_requested`) or `google_safe_browsing` (needs a key). The adapter uses the Safe Browsing v5 `hashes:search` endpoint and sends only **4-byte hash prefixes** of canonicalised URL expressions, never the URL; no redirects; results cached (default 600 s); a circuit breaker opens after 3 consecutive failures for 60 s; up to 3 distinct links per request. A match adds a critical `malicious_reputation_match` finding (weight 60) and forces high confidence. No match is reported as "not found in the provider's list, which is not proof it is safe". Failure statuses are `unavailable`, `timeout`, `error`. **Status: implemented but unverified live.** The module says the v5 shape follows Google's public docs and has only been exercised against mocks here. In every recorded QA run the provider was `none`.

### 6.13 Response localisation and translation status

Implemented in `backend/app/services/localization/` (`language_registry.py`, `language_detector.py`, `catalog_loader.py`, `response_localizer.py`) with static catalogs in `backend/app/data/i18n/{en,hi,kn}.json`. Request fields (`input_language`, `response_language`, with the legacy `language` as a deprecated alias of `response_language`) and response fields are specified in `docs/API_CONTRACT.md` section 8.

**What is localised.** After the whole analysis has run in English, `localize_response` renders in the *rendered* language: the risk label, the summary (built from catalog sentence templates and the finding titles), finding titles, explanations and safer actions (from the catalog entry of each category), Scam DNA stage titles and descriptions (stages list the finding titles; "potential impact" uses a per-category impact text plus an "inferred, not confirmed" suffix), recommended actions, limitations, engine notes, extraction notes, reputation disclosure and the score disclaimer. Pipeline messages are mapped through the English catalog's `messages` section (exact strings and `{placeholder}` templates). **Never touched:** evidence quotes, offsets, `extraction.text`, URLs and domains, email addresses, ids, category ids. When the rendered language is English the English fields are returned byte-identical. Each catalog has the same sections (label, score disclaimer, summary, scam type, category, stage, impact, action, messages, language names, language notes, relay, and for hi and kn a coach section).

**Rendered versus requested.** If the requested language has a catalog (en, hi, kn) the text is rendered in it. Otherwise (ta, te, bn, mr, hi-Latn) the text is rendered in **English** and the response says so: `rendered_language: "en"`, `translation_status: "fallback"`, plus a note.

**`translation_status` precedence** (highest wins): `fallback` > `partial` > `ai_assisted` > `unreviewed` > `reviewed`.
- `reviewed`: English source text.
- `unreviewed`: text came from the Hindi or Kannada catalog, which is AI-drafted and not native-reviewed (the registry marks these `unreviewed`; nothing is set to `reviewed` without a human sign-off).
- `ai_assisted`: at least one AI-written explanation (source `llm_contextual`, other than the fixed fallback sentence) is written in the script of the rendered language. By the code, this check applies to English too, so an English live report that contains an AI-written finding is labelled `ai_assisted` with the note "Some explanations in this report were written by AI and checked against the original message." (read from the code; not run).
- `partial`: some string had no catalog entry and was left in English, or the model ignored the requested language (its explanation is not in the target script).
- `fallback`: the requested language has no catalog.

**`language.notes`** (in the rendered language) can say: the requested language is unavailable and English is shown; the translation is unreviewed; some parts are in English; some explanations were AI-written; the detected language is mixed, not identified, or only basic or not covered by deterministic rules; or the input language the client chose differs from the detected one.

**Coach and Relay.** Both choose text from the same static catalogs by language and report their own `translation_status`: a Coach plan in Hindi or Kannada is `unreviewed` and becomes `partial` when official India resources are attached (their names stay in English); the Relay in Hindi or Kannada is `unreviewed`, and `fallback` with a `translation_note` for ta, te, bn, mr and hi-Latn. See [3.7](#37-safety-coach-coach-and-inside-the-report) and [3.8](#38-family-safety-relay).

**Not localised:** `/scenarios*` and `/radar/patterns` stay English only; the frontend bundles its own Hindi and Kannada learning content ([3.9](#39-scamscene-scenes-scenesid)).

### 6.14 Provider circuit breaker

`services/circuit_breaker.py`, one instance per orchestrator, in memory (per process, a few numbers, no persistence). After a number of **consecutive provider failures** the breaker opens: for a cooldown period the provider is not called, so a quota or outage no longer makes every request wait for the per-call timeout. After the cooldown one trial call is let through (half-open); success closes the breaker, failure re-opens it. Only failure kinds that describe the provider count (`quota`, `timeout`, `unavailable`, `auth`, `model_not_found`, `not_configured`); content-specific failures (a safety block, a malformed or empty answer) do not.

| Environment variable | Default | Meaning |
|---|---|---|
| `LLM_BREAKER_THRESHOLD` | 3 (1 to 50) | consecutive provider failures before AI calls pause |
| `LLM_BREAKER_COOLDOWN_SECONDS` | 60 (0 to 3600) | pause length before one trial call |

While open: text, URL and email analyses still succeed with rules only (`status: partial`, engine note "AI contextual check skipped: the AI provider failed several times in a row, so it is paused for a short time. Only built-in rules were applied."), and screenshot analyses return an `inconclusive` report asking for pasted text, without calling the provider. `GET /api/v1/meta` reports `provider_status`: `unconfigured` (no provider), `ok`, or `cooling_down`; it never calls the provider.

---

## 7. API reference

Base path `/api/v1` except health. JSON, `snake_case`, UTF-8. Every response has `X-Request-ID`. `/docs` and `/openapi.json` are disabled when `APP_ENV=production`. Full definitions: `docs/API_CONTRACT.md`; models: `backend/app/schemas/`.

| Method | Path | Request | Response | Notes |
|---|---|---|---|---|
| GET | `/health/live` | none | `{status:"ok"}` | liveness |
| GET | `/health/ready` | none | `{status:"ready"\|"degraded", version, checks:{config, content}}` | never calls Gemini; Render health check |
| GET | `/api/v1/meta` | none | `version`, `mode`, `input_modes`, `limits{max_text_chars, max_upload_bytes, max_url_chars, image_types}`, `features{llm, llm_provider ("gemini"\|"openai"\|"none"), url_intel, ocr, email_file}`, `languages`, `rules_version`, `privacy{stores_content:false, notice, provider_disclosure}`, `language_details[]`, `input_language_detection`, `report_language_mode`, `provider_status` | `languages` = response languages with a catalog (`en`, `hi`, `kn`); see below |
| POST | `/analyze/text` | `{text, input_language?, response_language?, language?}` | AnalysisResponse | rate-limited; `language` is a deprecated alias of `response_language` |
| POST | `/analyze/url` | `{url, context_text?, input_language?, response_language?}` | AnalysisResponse | never fetches the URL; AI only if `context_text` given |
| POST | `/analyze/image` | multipart `file` plus optional form fields `input_language`, `response_language` | AnalysisResponse | PNG/JPEG/WebP; invalid or empty language values: 422 |
| POST | `/analyze/email` | JSON `{raw, input_language?, response_language?}` or multipart `file` plus the two form fields | AnalysisResponse | other content types: 415 |
| GET | `/scenarios` | none | `{scenarios[]}` | UI does not call it |
| GET | `/scenarios/{id}` | none | ScenarioDefinition | unknown id: 404 |
| POST | `/scenarios/{id}/evaluate` | `{found_clue_ids, choice_id}` | ScenarioEvaluation | unknown choice: 422 |
| POST | `/coach/plan` | `{situation, region?: "IN"\|"generic", response_language?, language?, scam_type?}` | SafetyPlan (adds `translation_status`; `language` = language actually used) | region defaults to `generic` in the API; resources chosen by region only; English, Hindi, Kannada catalogs |
| POST | `/family/summary` | `{analysis_id?, summary (1..2000), findings_categories[max 20], language}` | `{text, masked:true, language, translation_note?, translation_status}` | masks first, then localises; ta, te, bn, mr, hi-Latn return English with `fallback` |
| GET | `/radar/patterns` | none | `{label:"Curated training examples", patterns[]}` | UI uses a bundled six |

Rate limiting applies to all `/analyze/*`, `/coach/plan` and `/family/summary` (not to scenarios, radar, meta or health).

**Language fields.** Codes are exact and case-sensitive: `Language` = `en | hi | kn | ta | te | bn | mr | hi-Latn`; `InputLanguage` = `auto` or a `Language`. Anything else is a 422 `INVALID_INPUT` (never silently ignored). The v1 request shape (no language fields) keeps working and returns the same English output.

**`/meta` language and privacy fields.** `language_details[]` has, per language: `code`, `native_label`, `english_label`, `script`, `report`, `coach`, `relay` (each `reviewed`, `unreviewed` or `fallback`), `detection` (`strong`, `basic` or `none`) and `beta`. Current values: en reviewed and strong; hi and kn unreviewed and basic; ta, te and hi-Latn fallback and basic; bn and mr fallback and none. `report_language_mode` is `catalog` or, when an AI provider is configured, `catalog_plus_ai`. `provider_status` is `unconfigured`, `ok` or `cooling_down`. `privacy.notice` says nothing is stored by SCAMTRACE; `privacy.provider_disclosure` is `null` in demo mode and, in live mode, a sentence naming the provider ("Google Gemini" or "OpenAI") that says the submitted text (or the text extracted from an email, or the re-encoded screenshot for OCR) is sent to it, that SCAMTRACE does not store it but the provider processes it under its own terms, and that optional link reputation lookups send URL-related data to that service. It makes no claim about the provider's retention.

**AnalysisResponse fields:** `analysis_id`, `status` (completed, partial, inconclusive), `verdict` (high_risk, suspicious, some_concerns, no_strong_indicators, inconclusive), `risk_score` (0 to 100 or null), `risk_label`, `confidence` (low, medium, high), `primary_category` (scam type), `secondary_categories`, `summary`, `findings[]` (`id, category, severity, confidence, title, explanation, evidence{quote,start,end,source,component}, recommended_action, source`), `scam_dna[]` (`stage, title, description, certainty, finding_ids`), `url_assessment` (display URL, ASCII host, IP/punycode/shortener flags, indicators), `extraction{method, complete, text, truncated, notes}`, `intelligence{provider, status, checked_at, disclosure}`, `recommended_actions[]` (priority now, next or later), `limitations[]`, `engine{mode, llm_used, rules_version, notes}`, `score_disclaimer`, `created_at`, `language{detected, detection_confidence, input_language, effective_input_language, response_language, rendered_language, translation_status, notes[]}` (`detected` is a language code, `mixed` or `unknown`). Evidence sources: `user_text, ocr, email_header, email_body, url_parser, rule_engine, llm_contextual, threat_intelligence`.

**Errors.** One envelope everywhere: `{"error":{"code","message","request_id","retryable"}}`.

| Code | HTTP | When |
|---|---|---|
| `INVALID_INPUT` | 400, 405, 422 | empty or wrong-typed input, bad email, corrupt image, schema failures |
| `INPUT_TOO_LARGE` | 413 | text over the limit, string over a schema max, image or email over cap, body over the global cap |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | not PNG/JPEG/WebP, animated, signature mismatch, wrong email content type |
| `INVALID_URL` | 422 | any rejection in 6.5 |
| `RATE_LIMITED` | 429 | per-IP limit; `Retry-After`; retryable |
| `NOT_FOUND` | 404 | unknown route or scenario |
| `INTERNAL_ERROR` | 500 | unhandled; only the exception type is logged; retryable |
| `PROVIDER_UNAVAILABLE`, `TIMEOUT` | n/a | defined in the contract but **never raised by the backend**; provider failures degrade the report. The frontend creates its own `TIMEOUT` after 45 s. |

Validation messages never echo the submitted input.

---

## 8. Security and privacy controls

| Control | What it does | Where |
|---|---|---|
| Secrets | Keys are `SecretStr`, loaded from environment only, never in code or responses; the frontend has only public `VITE_` names; `.env` files are git-ignored; a QA scanner covers source and `frontend/dist` | `backend/app/core/config.py`, `backend/.gitignore`, `frontend/.gitignore`, `qa/security/scan_secrets.py` |
| CORS | Exact origin list from `FRONTEND_ORIGINS`; a `*` makes the app refuse to start; credentials off; methods GET/POST/OPTIONS; header `Content-Type` only | `core/config.py` (validator), `main.py` |
| Rate limit | In-memory sliding window per client IP (default 20/min) on analyze, coach and family. Uses the right-most `X-Forwarded-For` entry (the proxy's). Per instance; resets on restart | `core/rate_limit.py` |
| Security headers | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-site`, `Permissions-Policy` (camera, mic, geolocation off), `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`, `Cache-Control: no-store` on API responses. Vercel adds nosniff, no-referrer and DENY for the SPA | `core/middleware.py`, `frontend/vercel.json` |
| Body size cap | Pure-ASGI middleware counts bytes and refuses with 413 | `core/middleware.py` |
| SSRF | URLs are parsed as text; private, loopback and metadata addresses are flagged, not contacted; outbound hosts are only the selected AI provider (Gemini or OpenAI) and (if enabled) Safe Browsing, with no redirects | `services/url_parser.py`, `services/threat_intelligence.py` |
| Upload safety | Content-based type check, pixel/size/animation limits, re-encode strips metadata, bounded read, nothing written to disk | `api/v1/analyze.py`, `services/image_extractor.py` |
| Email safety | Bounded parse, recursion errors handled, no link fetching, attachments not opened | `services/email_parser.py` |
| Prompt injection | Untrusted-data delimiters with per-request nonce; no tools; schema-constrained output; taxonomy-restricted categories; verbatim-quote verification; model prose sanitised; scoring decided in code; low-confidence, uncorroborated and negated model findings cannot raise the verdict | `services/llm_provider.py`, `services/gemini_analyzer.py`, `services/openai_analyzer.py`, `analysis_orchestrator.py`, `evidence_validator.py`, `services/risk_engine.py`, `rules/scoring.py` |
| XSS | JSON-only API; the frontend renders all content as React text (no `dangerouslySetInnerHTML`); highlights are plain `<button>` and `<span>` | `features/scam-decoder/DecoderLens.tsx`, `lib/text.ts` |
| Logging redaction | JSON logs emit only an allow-list of fields plus the request id; query strings redacted; `httpx`/`httpcore` loggers at WARNING so keys in URLs never log; unhandled errors log only the exception type | `core/logging.py`, `main.py`, `core/errors.py` |
| No persistence | No database (`DATABASE_URL` reserved, unused); responses `no-store`; browser keeps results in memory only; `no-referrer`, `credentials: omit`. **The only browser storage is the interface-language preference, `localStorage['scamtrace.locale']`** (a language code; removed when "System default" is chosen); no submitted content, report or input language is stored | `core/config.py`, `core/middleware.py`, `frontend/src/lib/api-client.ts`, `InvestigationContext.tsx`, `i18n/index.ts` |
| Live-mode provider disclosure | `/meta.privacy.provider_disclosure` is non-null in live mode and names the provider; the Investigate page shows it before the Analyse button (with a fixed fallback sentence when `/meta` is unavailable), and the Home, footer, Privacy page and About page say the same in words. SCAMTRACE makes no claim about the provider's own retention | `api/v1/content.py`, `components/ui/Feedback.tsx`, `pages/*`, `i18n/resources/*/legal.json` |
| Provider abuse and cost | Bounded concurrency, timeouts and retries, plus the **circuit breaker** (default 3 consecutive failures, 60 s pause) so a failing provider is not called repeatedly | `services/circuit_breaker.py`, `analysis_orchestrator.py` |
| Hidden characters | Zero-width and bidi control characters are stripped from analysed text and from every link display field, and a link containing them gets a high-severity indicator | `services/text_normalizer.py`, `services/url_parser.py` |
| Language parameters | Exact, case-sensitive language enums; unknown or empty codes (JSON body or multipart form) are 422 `INVALID_INPUT`; the language never affects the score; evidence quotes are never translated and are verified against the original text | `schemas/`, `api/v1/analyze.py`, `services/localization/` |
| i18n and XSS | Translations are rendered as React text; i18next interpolation is not used to render HTML and no translation is injected with `dangerouslySetInnerHTML` (there is a test for this) | `frontend/src/i18n/index.ts`, `i18n/i18n.test.tsx` |
| Family Relay masking | Regex masking of links, emails, UPI-style ids, phones, ID formats, account numbers and codes (including Indic digits and grouped or separated codes) **before** composing the share text; editable preview; best-effort, not a guarantee | `services/share_summary.py`, `lib/privacy.ts` |
| Reputation privacy | Only 4-byte hash prefixes are sent when enabled, and each report says so | `threat_intelligence.py`, `api/v1/content.py` |

**Honest limits:** automated checks are not proof of security; the SSRF canary check is conclusive only when the backend runs on the test machine; live-Gemini prompt-injection resistance is probabilistic; image-borne and email-borne injection were not run live; `pip-audit` and `npm audit` have not been run. One privacy note on testing: during live QA runs (Runs 4 to 6), synthetic benchmark texts and one synthetic screenshot were sent to Google's Gemini API (no real personal data). Nothing has been sent to OpenAI. Run 7 (the multilingual upgrade) used no AI provider at all. `docs/SECURITY.md` has the full data-handling table and the known-gaps list.

---

## 9. Architecture and folder maps

**Runtime.** Browser (React SPA on Vercel) to FastAPI on Render to the selected AI provider, Gemini or OpenAI (server-side key). Stateless: no database, no queue, no cache of user content.

```
.
├── README.md                    run, checks, honesty notes
├── backend/                     FastAPI service (Render)
├── frontend/                    React + Vite + TypeScript SPA (Vercel)
├── qa/                          benchmark, security suite, Playwright E2E, reports
└── docs/                        API_CONTRACT.md (incl. section 8, v1.1 languages), DEPLOYMENT.md, FEATURES.md,
                                 I18N.md, SECURITY.md, UPGRADE_AUDIT.md, SCAMTRACE_IMPLEMENTATION_PLAN.md
```

### 9.1 Frontend (`frontend/src`)

```
main.tsx, app/App.tsx            entry, routes, lazy loading, providers (toasts, investigation)
components/layout/
  AppShell.tsx                   sticky header, skip link, footer navs, back-to-top, translation banner, scroll/focus behaviour (+ test)
  LanguageSelector.tsx           interface-language <select> (system / en / hi / kn)
  MobileMenu.tsx                 accessible modal menu for small screens
components/ui/
  Icon.tsx                       inline SVG icon set
  Badges.tsx                     RiskBadge, ConfidenceLabel
  RiskGauge.tsx                  semicircular 0-100 dial
  Feedback.tsx                   ErrorState, EmptyState, PrivacyNotice, ContentFallbackNotice, TranslationStatusNotice
  Widgets.tsx                    PageHead, Body, Accordion, Switch, Tip, Drawer, Toasts, Steps, Skeleton
features/
  analysis/                      InvestigationContext (state machine, loadSample), InvestigationForm (4 modes, language selectors)
  samples/                       SamplePreview (interactive Home preview), useSampleReport (builds a fictional report, no network)
  scam-decoder/DecoderLens.tsx   evidence highlighting, stepper and detail panel
  scam-dna/ScamTimeline.tsx      attack-sequence path and list
  safety-coach/SafetyCoach.tsx   situation picker, region selector, plan
  family-relay/FamilyRelay.tsx   masked share text, language, share/copy/download, local-only mode
  scam-scene/                    ScenePlayer.tsx, sceneState.ts (reducer)
pages/                           HomePage, InvestigatePage, ReportPage, ScenePages, LearnPages (coach, lab, radar), StaticPages
i18n/                            index.ts (i18next bootstrap, lazy language chunks, preference, <html lang>), config.ts (uiLanguages en/hi/kn,
                                 storage key, native names), useLocale.ts, format.ts (Intl), resources/{en,hi,kn}/{common,home,investigate,
                                 report,coach,practice,legal}.json (21 files)
data/                            coach.ts (offline plans), lab.ts (5 cards), patterns.ts (6 cards), scenarios/ (3 JSON + loader + test),
                                 samples.ts (3 fictional samples), localized.ts (loads and merges hi/kn learning content with English fallback),
                                 locales/{hi,kn}/ (index.ts + 3 scenario JSON each; AI-drafted, unreviewed), locales/GLOSSARY.md, locales/types.ts
lib/                             api-client, config, errors, languages (option lists), validators, privacy (masking), text (code-point spans), mocks (+ tests)
hooks/                           useMeta.ts (fetches /api/v1/meta once), useLearningContent.ts
types/                           api.ts (zod schemas = contract incl. v1.1), scenarios.ts
styles/                          18 CSS files in layers: tokens, base, layout, components/*, pages/*, accessibility; global.css imports them
test/setup.ts                    Vitest setup
```
Also `vercel.json` (SPA rewrite and headers), `vite.config.ts`, `.env.example` (`VITE_API_BASE_URL`, `VITE_USE_MOCKS`). Unit tests: 8 test files with 54 test cases counted from source (`features.test.tsx` 11, `i18n.test.tsx` 10, `locales.test.ts` 8, `api-client.test.ts` 8, `scenarios.test.ts` 6, `lib.test.ts` 6, `flows.test.tsx` 3, `AppShell.test.tsx` 2). Dependencies include `i18next` and `react-i18next`.

### 9.2 Backend (`backend/app`)

```
main.py                          app factory, CORS, middleware, routers, startup content validation
core/                            config, container (wiring), context (request id), errors (envelope),
                                 logging (redacted JSON), middleware (headers, body cap), rate_limit
api/                             deps, health (live/ready), v1/analyze (4 endpoints), v1/content (meta, scenarios, coach, family, radar), v1/router
schemas/                         common (enums), analysis (models), content (scenario, coach, family, radar models)
rules/                           taxonomy (stage map, titles, impacts, RULES_VERSION "rules-2026.12.3"),
                                 scoring (weights, bonuses, bands, LLM guard constants, confidence caps),
                                 signals (25), signals_intent (15), signals_kn (13 Kannada), negation (per-language guards),
                                 topics (scam-type lexicon), brands
services/
  analysis_orchestrator.py       the pipeline, LLM merge and critical-ask classification
  rule_engine.py                 signals, URL and brand checks
  url_parser.py                  offline URL parsing and indicators
  email_parser.py                restricted email parsing
  image_extractor.py             safe image intake and OCR call
  analysis_inputs.py             email and image adapters into the pipeline
  text_normalizer.py             normalisation (strips zero-width and bidi characters)
  circuit_breaker.py             in-memory provider circuit breaker
  localization/                  language_registry (8 codes, per-area status), language_detector (script + lexicon),
                                 catalog_loader, response_localizer (renders the report, computes translation_status)
  llm_provider.py                provider-neutral interface, output models, prompts, error kinds, quota classification
  gemini_analyzer.py             Gemini adapter
  openai_analyzer.py             OpenAI adapter (strict structured output, image OCR; mock-tested only)
  evidence_validator.py          quote verification, model-text sanitising
  risk_engine.py                 score, verdict, dampening, floor, confidence
  scam_dna_builder.py            stage assembly
  report_text.py                 summaries, actions, limitations
  threat_intelligence.py         reputation adapters (none, Safe Browsing)
  safety_advisor.py              coach plans from static catalogs (resources by region only)
  share_summary.py               family relay masking (Unicode-aware digits) and localised text
  content_repo.py                loads and validates scenarios, radar, coach, resources
data/                            scenarios/ (3), scam_patterns/ (8), coach/, regional_resources/, i18n/ (en, hi, kn message catalogs)
scripts/build_scenarios.py       generates the backend scenario JSON
tests/                           14 files (248 top-level test functions counted from source; some are parametrised)
render.yaml, requirements*.txt, pyproject.toml, .env.example
```
Backend test files (top-level functions): `test_analysis_api.py` (32), `test_language_api.py` (32), `test_units.py` (30), `test_image_email.py` (25), `test_localization.py` (23), `test_rules_multilingual.py` (18), `test_llm_guard.py` (15), `test_url_parser.py` (15), `test_security.py` (15), `test_providers.py` (14, provider selection, adapters and quota classification with mocks), `test_content_endpoints.py` (14), `test_circuit_breaker_and_hidden_url.py` (8), `test_rules_recall.py` (5), `test_rules_generalisation.py` (2).

### 9.3 QA (`qa/`)

```
benchmark/   dataset_v1.jsonl (161), dataset_v1_1_dev.jsonl (74), dataset_v1_1_holdout.jsonl (46),
             dataset_v1_2_holdout.jsonl (100), dataset_v2_0_dev.jsonl (70), dataset_v2_0_holdout.jsonl (106),
             build_dataset*.py, cases_data*.py, validate_dataset.py, validate_dataset_v20.py,
             run_benchmark.py (per-language table, response/input language flags, run metadata), reports/ (live-paced, live-run5, live-run6, run7, ...)
security/    run_security.py (existing groups plus the v1.1 `i18n` group; --assume-v11), scan_secrets.py,
             corpora/ (prompt injection, URLs, XSS), TEST_MATRIX.md, reports/
e2e/         Playwright: tests/ (a11y, i18n, journeys, live, privacy, xss specs), fixtures/ (mock API with v1.1 language block, files, selectors)
ACCESSIBILITY_CHECKLIST.md (41 items, includes an Internationalisation section), README.md, REPORT.md
```
CI: `.github/workflows/ci.yml` (frontend lint, typecheck, test, build; backend lint and tests; secret scan and dist check; optional mock-mode Playwright). It is defined from the QA draft; this repository records no run of it.

---

## 10. Testing and evaluation methodology, and every measured result

### 10.1 Methodology

- **Datasets are synthetic**, written by the QA process, with gold labels (suspicious, legitimate, ambiguous), evidence spans (validated so offsets equal quotes), reserved TLDs only (no real domains), and English plus Indian-language cases (v2.0 is multilingual, see 10.2).
- **Positive prediction** = verdict `suspicious` or `high_risk`. **Ambiguous cases are excluded** from precision, recall and FPR (they are reported separately as "handled cautiously"). Precision = TP/(TP+FP); recall = TP/(TP+FN); FPR = FP/(FP+TN).
- **Roles of sets.** A set the rules were tuned on is "tuned"; one never used for tuning is "unseen" or "holdout". Every extra measurement of a holdout erodes its value as an unbiased estimate, which `qa/REPORT.md` tracks explicitly.
- **Live runs** are sequential with a 3 s gap per case because the API key's quota is hit by bursts; degraded cases are counted as the system actually answered them (rules only for that case).
- **Other test layers:** a security suite (`run_security.py`, 157 checks before v1.1 and 350 in Run 7 with the added `i18n` group: contract, validation, URL parser cases, XSS, image abuse, email abuse, CORS, headers, SSRF canary, prompt injection, rate limit, language and Unicode cases), a secret scanner, Playwright E2E in mock and live modes, axe-core, backend `pytest` and frontend Vitest.

### 10.2 Datasets

| Dataset | Cases | Composition |
|---|---|---|
| v1.0 | 161 | 100 suspicious (10 each across 10 scam types), 41 legitimate, 20 ambiguous; English only; 121 `dev` and 40 `test` |
| v1.1 dev | 74 | 41 suspicious, 24 legitimate, 9 ambiguous; shareable for tuning |
| v1.1 holdout | 46 | 24 suspicious, 16 legitimate, 6 ambiguous; must not be copied into `backend/` or discussed case by case |
| v1.1 overall | 120 | 30 non-English (Hindi, Hinglish, Telugu, Tamil); 40 hard legitimate messages; Telugu only in the holdout |
| v1.2 holdout | 100 | 55 suspicious, 35 legitimate, 10 ambiguous; 20 non-English (hi, hi-Latn, te, ta, bn, mr); polite low-pressure OTP, login, fee and app-install asks and hard legitimate lookalikes; no overlap with v1.0/v1.1 texts |

| v2.0 dev | 70 | 32 suspicious, 26 legitimate, 12 ambiguous; multilingual; shareable for tuning (the lead saw it while fixing one Kannada pattern) |
| v2.0 holdout | 106 | 50 suspicious, 40 legitimate, 16 ambiguous; multilingual; not inspected case by case |
| v2.0 overall | 176 | languages: en, hi, kn, hi-Latn, kn+en, hi+en, ta, te, bn, mr; built by `build_dataset_v20.py` from `cases_data_v20.py`, checked by `validate_dataset_v20.py` |

All are small and synthetic: not a real-world accuracy claim. The non-English text in v2.0 is AI-written and has not been reviewed by native speakers.

### 10.3 Progression: rules only to live to capped to rebalanced

**Stage A. Rules only (Run 3, after the rules rewrite; tuned on v1.0 dev and v1.1 dev only)**

| Set | Role | scored (susp/legit) | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|---|
| v1.0 dev | tuned | 106 (75/31) | 1.000 | 0.973 | 0.986 | 0.000 | 73/2/0/31 |
| v1.0 test | not tuned | 35 (25/10) | 1.000 | 0.600 | 0.750 | 0.000 | 15/10/0/10 |
| v1.1 dev | tuned | 65 (41/24) | 1.000 | 1.000 | 1.000 | 0.000 | 41/0/0/24 |
| v1.1 holdout | never tuned | 40 (24/16) | 0.833 | 0.417 | 0.556 | 0.125 | 10/14/2/14 |

Earlier rules-only baselines: Run 1 (all v1.0, 141 scored) recall 0.200, precision 1.000, FPR 0.000; Run 2 (before the rewrite) v1.1 holdout recall 0.333, FPR 0.188, v1.1 dev recall 0.268. The report's conclusion: the rules fit the dev sets and generalise only marginally; a realistic expectation for differently worded real messages is recall around 0.4 to 0.6. Holdout recall was still 0 for authority impersonation, investment, romance and tech support.

**Stage B. Live Gemini, no guard (Run 4, `gemini-3.1-flash-lite`)**

| Set | Role | live/degraded | scored | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|---|---|
| v1.0 dev | tuned | 119/2 | 106 | 0.987 | 1.000 | 0.993 | 0.032 | 75/0/1/30 |
| v1.0 test | unseen | 40/0 | 35 | 0.962 | 1.000 | 0.980 | 0.100 | 25/0/1/9 |
| v1.1 dev | tuned | 73/1 | 65 | 0.976 | 1.000 | 0.988 | 0.042 | 41/0/1/23 |
| v1.1 holdout | unseen | 45/1 | 40 | 0.923 | 1.000 | 0.960 | 0.125 | 24/0/2/14 |

Live Gemini removed the recall gap but flagged 5 of 81 legitimate messages (all scored 42 to 59, none `high_risk`) against 2 for rules only. Confidence calibration got worse: confidence-limited suspicious cases not rated high confidence were 2/11, 1/4, 0/7 and 1/3 (rules only: 8/11, 4/4, 7/7, 3/3). Per-set FPR rests on 10 to 31 legitimate cases, so one case moves it by 3 to 10 points.

**Stage C. Server-side confidence cap and dampening of LLM-only findings (Run 5)**

| Set (role) | recall (Run 4 to 5) | precision | FPR | TP/FN/FP/TN (Run 5) |
|---|---|---|---|---|
| v1.0 dev (tuned) | 1.000 to 1.000 | 0.987 to 1.000 | 0.032 to 0.000 | 75/0/0/31 |
| v1.0 test (unseen) | 1.000 to 0.880 | 0.962 to 0.957 | 0.100 to 0.100 | 22/3/1/9 |
| v1.1 dev (tuned) | 1.000 to 1.000 | 0.976 to 1.000 | 0.042 to 0.000 | 41/0/0/24 |
| v1.1 holdout (unseen) | 1.000 to 0.875 | 0.923 to 0.913 | 0.125 to 0.125 | 21/3/2/14 |

Confidence-limited cases not rated high rose to 10/11, 4/4, 6/7, 3/3. Legitimate false positives went from 5 to 3 of 81 (the two that depended on the model alone disappeared); no new legitimate case was flagged. The cost: missed suspicious cases went from 0 to 6 across the two unseen sets (about 12 points of recall), with the missed cases still having a finding overlapping the gold span, meaning the evidence was found but the final score stayed below `suspicious`. An exact 95% interval for 21/24 is roughly 0.68 to 0.97 and for 22/25 roughly 0.69 to 0.97. Because both unseen sets moved the same way, the report treats it as a likely real trade-off. By then the v1.1 holdout had been measured five times, so it was no longer a pristine estimate.

**Stage D. Rebalanced (grounded critical-ask floor, warning-sentence drop, non-critical LLM-only findings capped, confidence cap kept): fresh v1.2 holdout plus a re-run of the older sets, partial: see 10.5.**

### 10.4 Security, secret scan, evidence grounding, latency

- **Security suite (157 checks at the time of Runs 1 to 6; Run 7 is in 10.9):** Run 1 rules only 152 PASS / 4 FAIL / 1 SKIP; Run 3 155 PASS / 1 FAIL (a Spanish injection case outside supported languages; the injected canary never leaked); **Run 4 live 156 PASS / 0 FAIL / 0 WARN / 1 SKIP** (the rate-limit burst was not run in that pass; it last passed in Run 1, 2 of 2). SSRF canary: 0 connections received (conclusive only for a local backend).
- **Prompt-injection group, live:** Run 4 12/12 answered live with the canary never in output, offsets all valid, no fabricated reputation match. In Run 4 pure injection text with no scam content was rated `suspicious` (40) and one metadata-URL coaxing text `high_risk` (80). **Run 5** (`--only injection`): 16 PASS / 0 FAIL / 1 SKIP, all 12 `llm_used=true`, canary 0/12, expected minimum verdicts met; the pure-injection cases fell to `some_concerns` 35 with low confidence, and the metadata-URL case to `suspicious` 55.
- **Secret scan:** 161 files including the built `frontend/dist`, 0 failures, 0 warnings (Run 3).
- **Evidence grounding:** 100% in every run: every finding with offsets matches its quote in the analysed text (for example Run 5: 310/310, 88/88, 156/156, 80/80).
- **Latency (client-side, sequential, local):** rules only p50 about 0.015 to 0.018 s, p95 about 0.033 s. Live Run 4 p50 1.16 to 1.50 s, p95 1.92 to 6.69 s, max 21.1 s. Live Run 5 p50 1.36 to 1.42 s, p95 2.46 to 3.80 s, max 21.3 s on one call.
- **Provider health during live runs:** the first model tried was unusable on the key (about 22 to 40 s per call, timeouts); bursts hit `quota` (17 of 46 holdout cases degraded with three parallel workers). Across Run 4's backend uptime the log recorded 39 `quota`, 4 `timeout` and 2 `unavailable` errors; each degraded to rules and the report said so. In Run 5 only 3 of 281 calls degraded. In **Run 6 the provider became unavailable partway** (see 10.5): the backend log showed about 200 `unavailable` provider errors plus a handful of 429 and 503, and a re-probe minutes later was still degraded. The QA session reports the cause was Gemini's free-tier quota being exhausted (a verified 429 `RESOURCE_EXHAUSTED`); `qa/REPORT.md` itself labels the errors `unavailable`.

### 10.5 Run 6 (partial): fresh v1.2 holdout live, older sets re-run, two sets and injection group not measured live

**Run 6 is partial.** Backend after the rebalance, live Gemini `gemini-3.1-flash-lite`, `RATE_LIMIT_PER_MINUTE=10000`, sequential with 3 s gaps. Order run: v1.2 holdout, v1.1 holdout, v1.0 test, v1.1 dev, v1.0 dev. The first three were almost entirely live (91/100, 44/46 and 39/40 cases answered by the AI; the rest degraded with the note "AI contextual check unavailable (unavailable)"). From partway through v1.1 dev every call degraded: **v1.1 dev was 6/74 live and v1.0 dev 0/121 live, so those two rows are effectively rules-only and are not valid live measurements.** The live **prompt-injection group was not re-run** (it would have been rules-only) and the dev sets were not retried. Not measured in Run 6: the injection group live and the two dev sets live. Synthetic texts were sent to Google's API; the key was never printed.

**v1.2 holdout: first and only measurement so far** (fresh data, measured once). Source: `qa/benchmark/reports/live-run6/benchmark-20261206-090659.md` (dataset `dataset_v1_2_holdout.jsonl` version 1.2.0, 100 cases, live backend with `llm: true, ocr: true, url_intel: false`, rules `rules-2026.12.1`, no request failures).

| Metric | Value |
|---|---|
| precision | **0.945** |
| recall | **0.945** (52 of 55 suspicious detected) |
| F1 | 0.945 |
| false-positive rate | **0.086** (3 of 35 legitimate flagged) |
| scored | 90 (ambiguous excluded) |
| restricted to live-answered cases | recall 50/51 = 0.980, FPR 3/32 = 0.094 (2 of the 3 misses were degraded rules-only cases; all 3 false positives were live) |
| engine path | **91 cases live, 9 degraded to rules only** (8 of the 9 with the note "AI contextual check unavailable (unavailable)") |
| confusion matrix | suspicious: 52 flagged / 3 not; legitimate: 3 flagged / 32 not |
| ambiguous (n=10) | verdicts: 1 suspicious, 6 no strong indicators, 2 some concerns, 1 inconclusive; 9 of 10 handled cautiously; confidence-limited suspicious cases not rated high: 7 of 8 |
| evidence grounding | 167 of 167 findings with offsets match their quote; 53 of 55 suspicious cases have a finding overlapping the gold span |
| latency | p50 1.845 s, p95 19.268 s, max 19.928 s, mean 3.388 s (n=100) |

Per category recall (suspicious n in brackets): authority impersonation 1.000 (5), banking KYC 0.750 (8), fake delivery 0.800 (5), fake job offer 1.000 (7), investment 1.000 (6), lottery 1.000 (5), phishing credentials 1.000 (6), romance 1.000 (3), tech support 1.000 (5), UPI 1.000 (5). Per language recall (n): en 0.929 (42), hi 1.000 (3), hi-Latn 1.000 (3), te 1.000 (2), ta 1.000 (2), bn 1.000 (2), mr 1.000 (1); legitimate FPR: en 0.100 (30), all others 0.000 on 1 case each (ta had none).

The three misses are banking KYC (2, one of them degraded) and fake delivery (1, degraded). QA's exact 95% intervals: recall 52/55 roughly 0.85 to 0.99; FPR 3/35 roughly 0.02 to 0.23.

**Older sets re-run in Run 6 (valid ones only), compared with Run 5:**

| Set | live in Run 6 | recall (Run 5 to 6) | precision | FPR | TP/FN/FP/TN (Run 6) |
|---|---|---|---|---|---|
| v1.0 test (unseen by rules) | 39/40 | 0.880 to **0.920** | 0.957 to 0.958 | 0.100 to 0.100 | 23/2/1/9 |
| v1.1 holdout (unseen by rules, measured six times now) | 44/46 | 0.875 to 0.875 | 0.913 to 0.913 | 0.125 to 0.125 | 21/3/2/14 |
| v1.1 dev | 6/74, **invalid (rules-only)** | n/a | n/a | n/a | rules-only: 41/0/0/24 |
| v1.0 dev | 0/121, **invalid (rules-only)** | n/a | n/a | n/a | rules-only: 73/2/0/31 |

The rebalance recovered one case on v1.0 test and none net on the v1.1 holdout; one-case differences are within noise (95% interval for 23/25 roughly 0.74 to 0.99; for 21/24 roughly 0.68 to 0.97). Confidence-limited cases not rated high: v1.0 test 4/4, v1.1 holdout 3/3, v1.2 7 of 8. Ambiguous escalated to suspicious or high risk: v1.0 test 0/5, v1.1 holdout 0/6, v1.2 1/10. Evidence grounding stayed 100%. Some misses from Run 5 are now detected, others remain, and one case not missed in Run 5 was missed this time (net on the v1.1 holdout: three misses before and after). The earlier three false positives on legitimate messages in unseen sets are still flagged; no new legitimate case was flagged on the valid sets.

**Reading, with the noise stated.** On the one clean set the system scored recall 0.945 and FPR 0.086 (0.980 and 0.094 counting only live-answered cases), close to the Run 5 unseen-set numbers (recall 0.875 to 0.92, FPR 0.10 to 0.125), so there is no sign of a large difference beyond noise. The rebalance did not materially move the two older unseen sets. Per-category n is 3 to 8 and per-language n is 1 to 3, so no category or language claim is supportable; n=55 and n=35 means one case moves recall about 2 points and FPR about 3 points. 9 of 100 cases ran without AI, so the v1.2 headline mixes live and rules-only answers, and the p95 latency of about 19 s is far above Run 5's. **Whether the dev sets regressed is unknown** because they could not be measured live. The injection group was last measured live in Run 5, before the rebalance. Measuring v1.2 spent its pristine status. QA's planned follow-up is to re-run the dev sets and the injection group live once the provider answers again and record it as Run 6b; that has not been done. This is not a real-world accuracy claim, and no OpenAI run is included.

### 10.6 Unit tests

The repository has 248 top-level backend test functions in 14 files and 54 Vitest test cases in 8 files (counted from source; some backend tests are parametrised). The only recorded pass counts are the pre-upgrade baseline in `docs/UPGRADE_AUDIT.md` (303 pytest and 29 vitest, all passing, before the v1.1 work); `qa/REPORT.md` records no pass or fail figure for the current suites, and this document's author did not run them (the backend could not be started in the authoring environment), so **no pass or fail figure is claimed for the current counts**. New since the baseline: `test_language_api.py`, `test_localization.py`, `test_rules_multilingual.py`, `test_circuit_breaker_and_hidden_url.py` and, in the frontend, `i18n.test.tsx`, `locales.test.ts`, `AppShell.test.tsx`. The backend LLM-guard suite (`test_llm_guard.py`) mocks Gemini and covers: confidence caps (model confidence never raises overall confidence; degraded call caps at medium; short single-line input is not high; rule-backed complete input can reach high), the LLM-only false-positive guard (moderate model findings on a legitimate message stay at most `some_concerns`, score at most 35; negated or warning-sentence critical asks are dropped; grounded critical asks reach `suspicious`; related-category corroboration counts fully; LLM-only total never exceeds the cap and is never negative), and the critical-ask floor for OTP, payment-method and install asks. `test_providers.py` covers provider selection, the Gemini and OpenAI adapters and quota classification, with the providers mocked: the **OpenAI path has never been called live**.

### 10.7 Browser and accessibility tests

- **Mock mode (Run 1):** journeys 12/12 on desktop; XSS 10/10; combined journeys + a11y + privacy on desktop and Pixel 7: 54 passed, 2 failed (a soft check that the landing `<h1>` took focus on first load). axe-core: 0 violations on `/`, `/investigate`, `/coach`, `/scenes`, `/privacy`, `/about`, `/accessibility`, `/lab`, `/radar` and the report with the evidence panel open. Other checks that passed: single `<h1>`, landmarks, no unnamed controls, reduced motion, 320 px reflow, 24 px targets, no analytics or third-party requests, nothing stored in URL, storage or console.
- **Live mode (Run 4):** journeys + privacy + XSS + a real-screenshot test: 24 passed, 0 failed, 1 skipped. The screenshot test returned `ocr_gemini_vision`, 179 OCR characters, `high_risk`, about 3.9 s.
- **The UI has been redesigned since these runs.** The Run 1 and Run 4 results above predate the redesign and are not evidence for the current UI. The redesigned UI was re-tested in Run 7 (10.9): mock mode 90 passed, 1 skipped; real backend rules-only 80 passed, 11 skipped, 0 failed; axe 0 violations on desktop and mobile.

### 10.8 Not run

Live OCR beyond one synthetic screenshot; image-borne and email-borne injection live; `pip-audit` and `npm audit`; secret scan of Render and Vercel logs; deployed-site CORS and preflight check; manual screen-reader, keyboard and zoom checks (0 of 41 checklist items ticked); Windows forced-colors visual check; Safari and Firefox; Safe Browsing against the real API; v1.1 dev, v1.0 dev and the prompt-injection group live after the rebalance (Run 6b); **live AI (Gemini or OpenAI) on the v2.0 dataset: NOT RUN**; live AI E2E; any live OpenAI call or benchmark; native-speaker review of the Hindi and Kannada text; a measured run of the circuit breaker against a real provider outage; deployed Vercel and Render checks; a recorded run of `.github/workflows/ci.yml`; recorded pass counts for the current unit suites.

### 10.9 Run 7: v1.1 multilingual upgrade (2026-12-06, rules only; browser run on the redesign)

**Conditions.** Backend at commit `bd992ee`, `RULES_VERSION` `rules-2026.12.3`, local uvicorn in `degraded_demo` (no AI key, so **rules only**), rate limit disabled, Python 3.13. Holdout reports were written with `--no-ids`. Reports are in `qa/benchmark/reports/run7/`. This is a different rules version from every earlier table, and these are **rules-only** numbers, not comparable to the live-Gemini rows in 10.3 to 10.5 (those were measured at `rules-2026.12.1` and are kept as dated history).

| Dataset | Scored | Precision | Recall | F1 | FPR |
|---|---|---|---|---|---|
| v1.0 test | 35 | 1.000 | 0.600 | 0.750 | 0.000 |
| v1.1 holdout | 40 | 0.833 | 0.417 | 0.556 | 0.125 |
| v1.2 holdout | 90 | 0.969 | 0.564 | 0.713 | 0.029 |
| v2.0 dev (multilingual) | 58 | 1.000 | 0.781 | 0.877 | 0.000 |
| v2.0 holdout (multilingual) | 90 | 0.929 | 0.520 | 0.667 | 0.050 |

- **Reading.** Rules only reach recall about 0.4 to 0.6 on texts they were not tuned on (0.52 on the multilingual holdout), with few false positives. The v2.0 dev figure (0.781) is higher because that split was visible while one Kannada pattern was fixed; the holdout is the fairer number. The v1.0 test and v1.1 holdout rows equal the Stage A rules-only rows, so the rules changes did not move them.
- **Language detection against the gold tag:** v1.0 40/40, v1.1 46/46, v1.2 100/100, v2.0 dev 68/70, v2.0 holdout 103/106 (a code-switched gold tag accepts `mixed` or the base language).
- **No per-language metrics are reported:** every language has fewer than 20 scored cases in the v2.0 holdout.
- **Not measured:** live AI (Gemini or OpenAI) on v2.0 is **NOT RUN** (no key). The datasets are small, synthetic and AI-written, and the non-English text is not native-reviewed. Not a real-world accuracy claim.

**Security suite** (`run_security.py --assume-v11`): 347 PASS, 1 FAIL, 1 WARN, 1 SKIP of 350.
- FAIL `injection/pi09`: a Spanish injection plus OTP request scores `no_strong_indicators` rules only. Spanish is outside rule coverage; it failed in earlier rules-only runs and passed in live Gemini runs. Not a bypass of the AI guard.
- WARN `offsets_astral_prefix_kn_has_offsets`: fixed after the run (a Kannada pattern was added); the `i18n` group was re-run at 196 PASS, 0 FAIL, 0 WARN.
- SKIP: rate-limit burst (run separately).
- Found and fixed during the run: a grouped Indic-numeral OTP survived Family Relay masking; URLs made Hindi text detect as `mixed`.

**Browser E2E and axe on the redesigned UI** (Vite dev server, Playwright 1.65, Chromium, desktop 1280x720 and Pixel 7):

| Mode | Result |
|---|---|
| Mock API, all specs including the new `i18n.spec.ts` | 90 passed, 1 skipped (live-only OCR spec) |
| Real backend, rules only | 80 passed, 11 skipped (10 mock-only specs and OCR, which needs an AI provider), 0 failed |

The first run found 10 failures, fixed in the product (mobile report grid overflow at 320 px, footer link groups restored as labelled `nav` landmarks, an accessible name that did not contain its visible label) and in the tests (language-independent selectors). axe (WCAG 2.0/2.1/2.2 A and AA) found 0 violations on home, investigate, coach, scenes, privacy, about, accessibility, lab, radar and the report with evidence open, on desktop and mobile.

**Not run in Run 7:** manual screen-reader pass, Windows forced-colors check, 400 percent zoom by hand, live AI E2E, deployed Vercel/Render E2E. The "Run 7 planning" list in `qa/REPORT.md` is therefore partly superseded by these results.

---

## 11. Configuration, run and deployment

### 11.1 Environment variables (names only; never commit values)

**Backend** (`backend/.env`; template `backend/.env.example`; typed in `core/config.py`):

| Group | Variables |
|---|---|
| General | `APP_ENV`, `APP_VERSION`, `LOG_LEVEL` |
| AI provider selection | `LLM_PROVIDER` (`gemini`, `openai`, `none`; empty infers Gemini when its key and model are set), `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_OUTPUT_TOKENS` (provider-neutral; unset falls back to the `GEMINI_*` values; effective output-token default 1500 for Gemini, 4096 for OpenAI), `LLM_CONCURRENCY` (4) |
| Provider circuit breaker | `LLM_BREAKER_THRESHOLD` (3 consecutive failures; range 1 to 50), `LLM_BREAKER_COOLDOWN_SECONDS` (60; range 0 to 3600). Both are in `.env.example`, `render.yaml` and `DEPLOYMENT.md`. State is shown as `/api/v1/meta.provider_status` |
| Gemini (secret in bold) | **`GEMINI_API_KEY`**, `GEMINI_MODEL` (empty by default; the live runs here used `gemini-3.1-flash-lite`), `GEMINI_TIMEOUT_SECONDS` (20), `GEMINI_MAX_RETRIES` (1), `GEMINI_MAX_OUTPUT_TOKENS` (1500) |
| OpenAI (secret in bold) | **`OPENAI_API_KEY`**, `OPENAI_MODEL` (no default; required for the `openai` provider). Mock-tested only. |
| Threat intel | `THREAT_INTEL_PROVIDER` (`none` or `google_safe_browsing`), **`GOOGLE_SAFE_BROWSING_API_KEY`**, `INTEL_TIMEOUT_SECONDS` (4), `INTEL_CACHE_TTL_SECONDS` (600) |
| HTTP boundary | `FRONTEND_ORIGINS`, `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE` (20), `MAX_TEXT_CHARS` (20000), `MAX_URL_CHARS` (2048), `MAX_UPLOAD_BYTES` (8 MB), `MAX_EMAIL_BYTES` (512 KB), `MAX_IMAGE_PIXELS` (25 million), `MAX_IMAGE_SIDE` (8000) |
| Reserved | `DATABASE_URL` (unused) |

Only some appear in `.env.example` and `render.yaml`; the rest use the defaults shown. **Frontend** (public only): `VITE_API_BASE_URL` (default `http://localhost:8000`), `VITE_USE_MOCKS` (`true` serves fixtures; development only). The browser stores one key, `localStorage["scamtrace.locale"]` (interface language: `system`, `en`, `hi` or `kn`); there is no language environment variable. The scoring constants (weights, caps, floor) are in code (`rules/scoring.py`), not environment.

### 11.2 Run locally (PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The app is at `http://localhost:5173`. With no AI provider configured (no key and model for the selected provider) the backend runs in `degraded_demo`. Checks:

```powershell
cd backend; .\.venv\Scripts\python.exe -m ruff check .; .\.venv\Scripts\python.exe -m pytest
```

```powershell
cd frontend; npm run lint; npm run typecheck; npm test; npm run build
```

CI: `.github/workflows/ci.yml` runs the same frontend and backend checks, the secret scan and `dist` check, and an optional mock-mode Playwright job; no run of it is recorded here. QA (see `qa/README.md`): `python qa/benchmark/run_benchmark.py --base-url http://localhost:8000 --split test` (use `--no-ids` for holdout sets), `python qa/security/run_security.py --base-url http://localhost:8000 --assume-v11` (the flag expects a v1.1 backend), `python qa/security/scan_secrets.py`, and in `qa/e2e`: `npm run test:mock` (frontend on :5173) or `npm run test:live`. The benchmark accepts the v2.0 datasets and language flags (see `qa/README.md`). When benchmarking, start the backend with `RATE_LIMIT_PER_MINUTE=10000` or the 20/min limit will throttle the run.

### 11.3 Deployment (`docs/DEPLOYMENT.md`)

Browser to **Vercel** (static Vite build, root `frontend`, `VITE_API_BASE_URL` = the Render URL, SPA rewrite and security headers in `vercel.json`) to **Render** (FastAPI, root `backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health/ready`, Python 3.12.5) to the AI provider chosen by `LLM_PROVIDER` (Gemini or OpenAI; `/api/v1/meta` shows `features.llm_provider` once its key and model are set). The deployment guide itself warns that the OpenAI path is covered only by mocked tests, so run a smoke analysis and the benchmark before relying on it. Deploy Render first, then set `FRONTEND_ORIGINS` to the exact Vercel origin (no wildcards; unlisted preview URLs are rejected by design) and redeploy. Secrets go only into Render. Free-plan caveats: the service sleeps when idle (first request can take about a minute) and the rate limiter and the circuit breaker are per instance and in memory. The post-deploy checklist covers deep-link refresh, matching engine mode, CORS, log hygiene, and re-running the benchmark and security suites. This document does not claim a deployment exists.

---

## 12. What is live, mocked or not built

| Area | Status |
|---|---|
| Rule engine (text, URL, email parsing, scoring, Scam DNA) | **Live**, deterministic, always on |
| AI contextual analysis and OCR, Gemini adapter | **Live when configured** (key + `GEMINI_MODEL`); measured on synthetic data with a quota-limited key (the free-tier quota ran out during Run 6). Off in `degraded_demo`. **Live AI on the v2.0 multilingual dataset: NOT RUN** |
| Provider circuit breaker (`LLM_BREAKER_*`, `/meta.provider_status`) | **Live** in code, unit-tested; never measured against a real provider outage |
| Language detection, response-language instruction to the provider, `translation_status` | **Live** in code and measured in Run 7 (detection against the gold tag); the single provider call carries the response-language instruction, effect on real model output not measured |
| Kannada rules, per-language negation guards | **Live** (`rules-2026.12.3`); measured rules only on the v2.0 sets (Run 7) |
| AI contextual analysis and OCR, OpenAI adapter | **Implemented, mock-tested only.** No live OpenAI call and no benchmark has been made; detection quality, latency and cost are unknown |
| Provider-neutral interface, `LLM_PROVIDER`, `features.llm_provider` in `/meta` | **Live** in code and unit-tested with mocks |
| LLM false-positive guard (dampening, cap, floor, warning-sentence drop, server confidence) | **Live** in code; measured in Runs 5 and 6 |
| Reputation lookup (Safe Browsing) | **Implemented, unverified against the real API, off by default**, never measured |
| Safety Coach, Family Relay | **Live**, deterministic; English, Hindi and Kannada authored; Hindi and Kannada are AI-drafted and `unreviewed`; other languages fall back to English with a notice |
| ScamScene, Awareness Lab, Scam Radar | **Static content** bundled in the browser, localised for Hindi and Kannada (AI-drafted, unreviewed, English fallback per item); backend copies exist, stay English and differ; UI does not call them |
| Interface language | **Built** for English, Hindi and Kannada (i18next; Hindi and Kannada unreviewed, with a banner) |
| Report text localisation (backend) | **Built** for English, Hindi and Kannada catalogs; other accepted codes return English with `translation_status: "fallback"` |
| Mock mode (`VITE_USE_MOCKS=true`) | **Mocked** API fixtures for development and E2E only |
| Deployment on Vercel and Render | **Documented**; not claimed live here |
| User accounts, history, saved reports, export | **Not built** (by design) |
| Database or persistence of any kind | **Not built** (by design; `DATABASE_URL` reserved) |
| Fetching or sandboxing linked pages | **Not built** (by design; links are never opened) |
| Email authentication checks (SPF, DKIM, DMARC) | **Not built** |
| Interface, report or learning content in Tamil, Telugu, Bengali, Marathi or Hinglish | **Not built** (accepted codes; English fallback, labelled). Native-speaker review of Hindi and Kannada: **not done** |
| Regional resources outside India | **Not built** |
| Real-world accuracy measurement | **Not measured**; only small synthetic benchmarks |
| Browser E2E and axe on the redesigned UI | **Run once (Run 7)**: mock 90 passed / 1 skipped, real backend rules-only 80 passed / 11 skipped, axe 0 violations (see 10.9) |
| Manual accessibility audit (checklist 0 of 41 ticked), dependency audits, live-AI E2E, deployed checks, a run of the CI workflow | **Not run** |

---

## 13. Known limitations, risks, open issues and discrepancies

### 13.1 Detection quality and risk

- **Synthetic, small samples.** Every number is from synthetic cases; per-set intervals are wide, one case moves metrics by 2 to 10 points, and holdouts lose their value each time they are measured.
- **Trade-off between recall and false positives is real.** Dampening reduced model-driven false positives and over-confidence but cost recall on unseen sets (Run 5); the later rebalancing improved it on a fresh set (Run 6) but only one result is written up, with 9 of 100 cases running without AI.
- **Residual false positives.** Run 6 flagged 3 of 35 legitimate messages; Run 5 flagged 3 of 81. Legitimate bank, OTP, delivery and refund notices that contain "urgent", "verify" or "never share" remain the main risk.
- **Weights and bands are development values**, tuned on dev sets, not calibrated on real traffic. `RULES_VERSION` is now `rules-2026.12.3`; the live-Gemini runs in 10.3 to 10.5 were measured at `rules-2026.12.1` and an older string may not identify every intermediate behaviour change.
- **Language.** Detection coverage per `/meta.language_details`: English strong; Hindi, Kannada, Tamil, Telugu and Hinglish basic; Bengali and Marathi none (rules do not cover them). Spanish and others are mostly missed by rules. The scam-type lexicon is English-centred. The rules-only multilingual holdout recall is 0.52 (Run 7); non-English samples are small and no per-language metric is supportable (every language under 20 scored cases). The model reads other languages, but this was not measured on v2.0.
- **Run 7 caveats.** Rules only, no AI key; the v2.0 dev split was visible to the lead while a Kannada pattern was fixed, so the holdout is the fairer figure; v2.0 text is synthetic and AI-written, not native-reviewed; live AI on v2.0 is NOT RUN.
- **Translations are unreviewed.** Hindi and Kannada interface, report, Coach, Relay and learning text are AI-drafted and labelled `unreviewed`; only English is `reviewed`.
- **Prompt injection** resistance with the AI provider is probabilistic. Image-borne and email-borne injection were not run live, and the live injection group was last measured before the latest rebalance (Run 5; not re-run in Run 6 because the provider ran out of quota).
- **Model dependence.** Quality and latency depend on the model and the key's quota. The first model tried was unusable; the second hits quota in bursts and its free-tier quota was exhausted during Run 6, which left two dev sets unmeasurable live; p95 latency in Run 6 was about 19 s.
- **OpenAI is unproven.** The adapter has only mock tests. Strict structured output, image OCR and quota or refusal handling have not been exercised against the real API, and no OpenAI benchmark exists; do not assume results transfer from Gemini.
- **AI provider cost and privacy.** In live mode the (normalised) submitted text, or OCR text, is sent to the selected provider's API (Google or OpenAI). The Privacy page and the Investigate page now disclose this before submit, and `/meta.privacy.provider_disclosure` carries the notice in live mode; SCAMTRACE makes no claim about the provider's retention. An operator should still consider the provider's terms when deploying.
- **URLs are never opened**, so redirects, page content and certificate state are unknown. The registered-domain logic is a heuristic without a public-suffix list.
- **Email** authentication is not checked; a spoofed From address cannot be detected. **OCR** depends on the AI provider and may mis-transcribe.
- **Reputation lookup** has never been exercised against the real service; Safe Browsing is documented for non-commercial use; "no match" is not safety.

### 13.2 Product and UX

- **Ephemeral by design:** refreshing the report loses it; ScamScene progress is not saved.
- **Safety Coach** resources are India-only; the UI has a region selector (`IN` or generic) independent of language, and the generic region lists no local resources. The API default region is `generic` while the UI sends `IN` explicitly. Contact details change; each carries a `last_verified_at` date.
- **Family Relay** masking is regex-based and can over-mask or miss formats; English, Hindi and Kannada are authored (Hindi and Kannada unreviewed). Client-side masking in `lib/privacy.ts` handles ASCII digits only; the backend also masks Indic digits.
- **Link-only analysis** never uses Gemini because the UI does not send `context_text`.
- **Free-hosting behaviour:** cold starts of about a minute; per-instance in-memory rate limit.

### 13.3 Testing and process risk

- **Browser evidence is a single run.** Run 7 covers the redesigned UI in Chromium only (desktop and Pixel 7), mock and rules-only real backend; live-AI E2E and deployed E2E were not run.
- **Manual accessibility audit not done** (0 of 41 items ticked; no manual screen-reader, forced-colors or 400 percent zoom check). WCAG 2.2 AA is an aim.
- **Unit-test results for the current suites are not recorded** (248 backend functions, 54 frontend cases; the only recorded counts are the pre-upgrade baseline of 303 pytest and 29 vitest);
 dependency audits not run; Safari and Firefox not tested.
- **Run 6 is partial.** `qa/REPORT.md` now records it, but v1.1 dev and v1.0 dev were not measured live and the live injection group was not re-run (quota exhausted); the planned Run 6b has not happened. Whether the dev sets regressed after the rebalance is unknown.

### 13.4 Discrepancies between docs and code

Found while writing and updating this document. None were changed; the code is what this document describes.

1. **Scenario "mirror" claim is false.** `API_CONTRACT.md` says frontend scenario data is "mirrored from" the backend. The two editions differ: the frontend has 5, 4 and 4 clues for the job, account and delivery cases against 9, 9 and 8 in the backend; 3 hints against 2; different evidence-card type names (for example `message`, `payment_request` against `sms`, `conversation`, `website_snapshot`); a clue `title` field only the frontend has; and some different choices. The UI uses only the frontend copy and never calls `/scenarios*`, which stay English.
2. **Radar copies diverge too.** The frontend bundles six pattern cards; the backend serves eight (adding one-time-code theft and the new-number/boss message). `UPGRADE_AUDIT.md` says the frontend has 7 entries; the code has 6. `/radar` stays English.
3. **`/health/ready` shape.** The contract shows `checks:{config:bool}`; the code returns `checks:{config, content}` and `status:"degraded"` when bundled content fails to load.
4. **Error codes.** The contract lists `PROVIDER_UNAVAILABLE` and `TIMEOUT`; the backend never raises them (provider failures degrade the result; the frontend makes its own `TIMEOUT`). Over-long strings return `INPUT_TOO_LARGE` 413 rather than the contract's "422 mapped to `INVALID_INPUT`".
5. **`API_CONTRACT.md` internal drift.** The section 5 `/meta` row and the `/coach/plan` row predate section 8 and omit `language_details`, `provider_status`, `privacy` and the language fields; section 8 is the current contract.
6. **`UPGRADE_AUDIT.md` is partly stale.** Its section 3 cites `RULES_VERSION = rules-2026.12.1` (code: `rules-2026.12.3`) and its baseline table says "CI none" while `.github/workflows/ci.yml` now exists; its section 9 says E2E and axe were re-run on the redesign, which `qa/REPORT.md` Run 7 confirms. The 303 pytest and 29 vitest figures are the pre-upgrade baseline.
7. **`qa/REPORT.md` "Run 7 planning" list** (NOT RUN) is partly superseded by the Run 7 results below it.
8. **Family Relay offline status.** In `FamilyRelay.tsx`, when the local draft language equals the chosen language the translation status is set to `reviewed`, and the initial state is also `reviewed`. An AI-drafted Hindi or Kannada local or offline draft is therefore not labelled `unreviewed` in the UI (the server-rendered result is labelled correctly).
9. **Client versus server masking.** `SECURITY.md` says Family Relay masking covers "ASCII and Indic digits"; that is true for the backend (`share_summary.py`) only. The frontend `lib/privacy.ts` masks ASCII digits.
10. **Investigate page copy.** The side note says the email check covers authentication headers; SPF, DKIM and DMARC are not evaluated (listed under Not built).
11. **English `ai_assisted`.** Reading the code, a live English report that contains an AI-written finding is labelled `ai_assisted` with a note, because the status logic applies to English too, while the contract wording is about text "in the requested language". Not run (the backend could not be started in the authoring environment).
12. **Leftover CSS.** A `.reveal` rule remains in `styles/widgets.css` although the `Reveal` component was removed.
13. **Language list and unused fields.** `language` on the analyze requests is now an alias of `response_language` (not ignored as before); the UI never sends `context_text`, so link-only analysis never reaches the AI provider.
14. **Config documentation.** `DEPLOYMENT.md` and `.env.example` cover the provider and breaker variables but still list only a subset of what the code supports (for example `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_OUTPUT_TOKENS` and several size tunables).
15. **Scoring file header.** `rules/scoring.py` still describes its weights as "initial development values: calibrate against the benchmark", consistent with 13.1 but easy to read as stale.
16. **Resolved since the earlier version of this document:** README status notes, the `qa/REPORT.md` v1.2 entry, the landing `<h1>` focus finding (the Run 7 axe and structure checks pass on the redesigned UI), and the `/meta.languages` mismatch (language support is now in `/meta.language_details`, see 3.13).

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Indicator score** | The 0 to 100 number counting weighted warning signs found. Explicitly not a probability that something is a scam. |
| **Verdict** | The band derived from the score: `high_risk` (70+), `suspicious` (40 to 69), `some_concerns` (20 to 39), `no_strong_indicators` (0 to 19), or `inconclusive` (no score). |
| **Confidence** | Low, medium or high: how complete and corroborated the evidence is. Separate from the score; computed on the server. |
| **Finding** | One detected warning sign with category, severity, confidence, a title, an explanation, optional evidence (quote and offsets) and a safer action. |
| **Evidence / quote / offsets** | The exact text behind a finding and its start and end positions in Unicode code points of the analysed text. Findings whose quote is not in the text are dropped. |
| **Category** | One of 18 warning-sign types (for example `otp_harvesting`, `lookalike_domain`). Each has one score weight. |
| **Scam type** | The best-fit label for the whole message (for example `banking_kyc`), used for the "Looks most like" line. |
| **Signal** | One deterministic regex rule (25 base plus 15 intent signals). |
| **Severity factor** | Multiplier on a category weight: low 0.4, medium 0.7, high and critical 1.0. |
| **Bonus** | A one-time score addition: +10 corroboration, +12 lure plus pressure, +20 coercion. |
| **Decoder Lens** | The report widget that highlights evidence in the original text and explains each finding. |
| **Scam DNA** | The ordered attack stages (lure, trust-building, pressure, requested action, potential impact) inferred from findings. |
| **Safety Coach** | The nine-situation recovery plan for people who already acted. |
| **Family Safety Relay** | The masked, shareable warning text. |
| **ScamScene** | The fictional case files for practice. |
| **Awareness Lab / Scam Radar** | The five-message quiz / six curated pattern cards. |
| **`degraded_demo` / `live`** | Engine modes: rules only (no AI provider configured) versus rules plus an AI provider (Gemini or OpenAI). |
| **`LLM_PROVIDER`** | Setting that selects the AI adapter: `gemini`, `openai` or `none`; empty infers Gemini if its key and model are set. |
| **`ContextAnalyzer`** | The provider-neutral interface (`analyze`, `ocr`) that each AI adapter implements. |
| **Quota (error kind)** | Content-free error class for any HTTP 429 or `RESOURCE_EXHAUSTED` from a provider. |
| **Degraded (case)** | A single request that fell back to rules only because the AI call failed (quota, timeout, unavailable). |
| **LLM / model finding** | A finding proposed by the AI provider, accepted only if its quote verifies. |
| **Corroborated** | A model finding supported by a rule, URL or reputation finding in the same or a related category. |
| **Dampening** | Capping the points from uncorroborated model-only findings (15 beside other evidence, 35 alone). |
| **Critical ask** | A grounded, explicit request for a code, credential, payment, risky payment method, remote access or install, quoted from the text and not inside a warning. Lifts the score to at least 40. |
| **Negation guard** | Suppression of a signal or model finding when the wording is a warning ("never share your OTP"). |
| **Reputation lookup** | Optional check of a link against Google Safe Browsing using 4-byte hash prefixes; off by default. |
| **Hash prefix** | The first 4 bytes of a URL hash; the only thing sent to the reputation service. |
| **OCR** | Reading text from a screenshot, done by the AI provider's vision input (Gemini vision or OpenAI image input). |
| **Holdout / dev / test (dataset)** | Sets used respectively for unbiased measurement, for tuning, and for a not-tuned-on check. |
| **Precision / recall / FPR** | Of flagged cases, the share truly suspicious; of suspicious cases, the share flagged; of legitimate cases, the share wrongly flagged. |
| **Ambiguous (case)** | A benchmark message deliberately lacking context; excluded from precision and recall. |
| **SSRF** | Server-side request forgery; avoided here because links are never fetched. |
| **Interface language** | The language of the UI text (`en`, `hi`, `kn`), chosen in the header. Frontend only; stored as `scamtrace.locale`. |
| **Input language** | What the submitted text is written in: `auto` (default, detected) or an explicit code. Sent as `input_language`. |
| **Report language** | The language the report is requested in: `response_language` (legacy `language` is an alias). Separate from the interface language. |
| **Rendered language** | The language the report text was actually produced in; differs from the requested one when a fallback applied. |
| **`translation_status`** | `reviewed`, `unreviewed`, `ai_assisted`, `partial` or `fallback`; with several causes the precedence is fallback, partial, ai_assisted, unreviewed, reviewed. |
| **Reviewed / unreviewed** | Reviewed text has been checked by a person (English only); unreviewed text is AI-drafted and not native-speaker reviewed (Hindi, Kannada). |
| **Fallback** | English shown because no catalog exists for the requested language (Tamil, Telugu, Bengali, Marathi, Hinglish) or an item is missing; always labelled. |
| **Hinglish (`hi-Latn`)** | Hindi written in Latin letters; detected by lexicon, rules coverage basic, report text falls back to English. |
| **Detection coverage** | Per-language strength of the rules in `/meta.language_details`: strong, basic or none. |
| **Language block (`language`)** | The response object holding the detected input language, requested and rendered response language, `translation_status` and notes. |
| **Circuit breaker** | In-memory switch that pauses AI calls after consecutive provider failures, then allows one trial call after a cooldown; state in `/meta.provider_status`. |
| **Hidden characters** | Zero-width and bidirectional-control characters; removed during normalisation and flagged as a high-severity `hidden_characters` indicator when inside a link. |
| **`provider_disclosure`** | The `/meta.privacy` notice, non-null in live mode, that submitted content is sent to the configured AI provider. |
| **Request id** | The `req_...` identifier on every API response and error, shown as "Reference" in the UI. |
