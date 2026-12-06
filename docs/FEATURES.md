# SCAMTRACE: complete feature and system description

*Don't just detect scams. Outsmart them.*

This document is written to be read **on its own**, by a person or an AI that has no access to the repository. It describes everything implemented so far: the product, every page, the design system, the detection engine, the API, the security controls, the architecture, how it was tested, every measured result with its caveats, how to run and deploy it, and what is not built or not proven.

**How it was produced.** It was derived by reading the code in `frontend/src`, `backend/app` and `qa/`, plus `docs/API_CONTRACT.md`, `docs/DEPLOYMENT.md`, `qa/REPORT.md` (including its final, partial Run 6 section). Where the code and a doc disagree, this document describes the **code** and lists the difference in [section 13.4](#134-discrepancies-between-docs-and-code). Every measured number comes from `qa/REPORT.md` (Runs 1 to 6). No benchmark case text or case id is quoted here. Nothing was run to write this document (no tests, no app); statements about behaviour come from reading code.

## Contents

1. [Executive summary](#1-executive-summary)
2. [User journeys end to end](#2-user-journeys-end-to-end)
3. [Pages, sections, widgets, states and interactions](#3-pages-sections-widgets-states-and-interactions)
4. [Design system](#4-design-system)
5. [Accessibility features](#5-accessibility-features)
6. [Detection engine, step by step](#6-detection-engine-step-by-step)
7. [API reference](#7-api-reference)
8. [Security and privacy controls](#8-security-and-privacy-controls)
9. [Architecture and folder maps](#9-architecture-and-folder-maps)
10. [Testing and evaluation methodology, and every measured result](#10-testing-and-evaluation-methodology-and-every-measured-result)
11. [Configuration, run and deployment](#11-configuration-run-and-deployment)
12. [What is live, mocked or not built](#12-what-is-live-mocked-or-not-built)
13. [Known limitations, risks, open issues and discrepancies](#13-known-limitations-risks-open-issues-and-discrepancies)
14. [Glossary](#14-glossary)

---

## 1. Executive summary

**Problem.** Ordinary people receive suspicious SMS, WhatsApp messages, emails, links, job offers and "your account will be blocked" alerts, and cannot tell quickly whether they are scams or what to do. Most tools either give a bare score or a verdict with no reasoning, collect the message, or open the link on a server. People who already clicked or paid get little practical help.

**Solution.** SCAMTRACE is a web app that investigates one suspicious item (pasted message, link, email or screenshot) and returns an **evidence-backed report**: a verdict band, an indicator score, a separate confidence level, the exact words behind each warning sign (highlighted in the original text), the likely attack sequence ("Scam DNA"), and concrete next steps. The same app trains people (fictional case files, a quiz, curated examples), helps people who already acted (Safety Coach), and produces a privacy-masked warning to share with family. It is a hackathon project (PromptWars x Sphoorthy), content-leaning towards India (KYC, UPI, OTP, the 1930 helpline, Hindi and Hinglish patterns) but not India-only.

**Differentiators (all verifiable in code):**

| Differentiator | What it means in practice |
|---|---|
| Evidence before conclusions | Every quoted finding carries Unicode code-point offsets. The backend drops any quote it cannot find verbatim in the analysed text. The frontend highlights only spans whose offsets reproduce the quote. |
| Risk is not confidence | The 0 to 100 *indicator score* (how many and how serious the warning signs are) is shown separately from *confidence* (how complete and corroborated the evidence is). Confidence is computed only on the server; the model's own confidence never sets it. |
| Hybrid detection, code decides | Deterministic regex rules plus an optional AI reading (Gemini or OpenAI adapter). Model output is schema-constrained, quote-verified, and capped or dampened by code when nothing independent supports it. Model prose never decides the score. |
| Privacy by default | No accounts, no database, no analytics, nothing stored or logged from submissions, no content in URLs or browser storage. Links are parsed as text and never opened. |
| No false reassurance | "No strong indicators" never means safe. A reputation "no match" and HTTPS never lower a score. Nothing ever subtracts from the score. |
| Honest provenance | Every report states engine mode (`live` or `degraded_demo`), whether AI was used, rules version, how the text was read (typed, OCR, email parse), reputation-lookup status, and a list of limitations. |
| Teaches as well as detects | Three fictional case files, a five-message quiz, six curated pattern cards, a nine-situation recovery coach and a shareable masked family warning. |

**Current status (honest):**

- Frontend (React + Vite + TypeScript) and backend (FastAPI) are implemented and run locally. Deployment targets are Vercel (frontend) and Render (backend); a deployment guide exists. This document does not claim a deployment is live.
- The backend runs in **live** mode (rules + an AI provider) when the selected provider has both a key and a model, otherwise in `degraded_demo` mode (rules only). The AI layer is **provider-neutral**: `LLM_PROVIDER` = `gemini`, `openai` or `none` (empty infers Gemini when its key and model are set). Models come from `GEMINI_MODEL` or `OPENAI_MODEL`; the code has no default model. All measured results used **Gemini `gemini-3.1-flash-lite`**; an earlier model (`gemini-3.8-flash`) was too slow and quota-limited on the key used and was abandoned.
- The **OpenAI adapter has only been tested with mocks.** No live OpenAI call and no OpenAI benchmark has been made, so nothing here says how well it detects scams.
- The UI has been **redesigned** (full-bleed gradient section bands). Browser and accessibility test results recorded in `qa/REPORT.md` predate that redesign.
- Reputation lookup (Google Safe Browsing) is implemented but **unverified against the real service** and off by default.
- Only small **synthetic** benchmarks exist. There is no real-world accuracy measurement.

**Headline numbers, with caveats** (all synthetic data; positive = verdict `suspicious` or `high_risk`; ambiguous cases excluded; full tables in [section 10](#10-testing-and-evaluation-methodology-and-every-measured-result)):

| Stage | Result on data the rules were never tuned on | Caveat |
|---|---|---|
| Rules only (Run 3) | v1.1 holdout: recall 0.417 (10 of 24), FPR 0.125 (2 of 16), precision 0.833 | Rules fit the dev sets perfectly (recall 1.000), so the gap is overfitting. A 95% interval on 10/24 is roughly 0.24 to 0.61. |
| Live Gemini (Run 4) | v1.1 holdout: recall 1.000 (24/24), FPR 0.125 (2/16), precision 0.923; v1.0 test: recall 1.000 (25/25), FPR 0.100 (1/10) | "1.000" means no misses in 24 or 25. Live flagged 5 of 81 legitimate messages overall (rules only: 2). Confidence calibration got worse. |
| Capped and dampened (Run 5) | v1.1 holdout: recall 0.875 (21/24), FPR 0.125; v1.0 test: recall 0.880 (22/25), FPR 0.100 | Two LLM-only false positives removed (legitimate false positives 5 to 3 of 81), confidence calibration much better, but 6 of 49 unseen suspicious messages were missed. Those sets were no longer pristine. |
| Rebalanced, fresh v1.2 holdout (Run 6, partial) | precision 0.945, recall 0.945 (52 of 55), FPR 0.086 (3 of 35); 91 cases answered live, 9 degraded to rules. Counting only live-answered cases: recall 50/51 = 0.980, FPR 3/32 = 0.094. Run 6 also re-measured v1.0 test (recall 0.920) and v1.1 holdout (recall 0.875) | Small sample: one case moves recall about 2 points and FPR about 3 points. 9 of 100 cases ran without AI. **Run 6 is partial:** the Gemini key's free-tier quota ran out partway, so the two dev sets and the live prompt-injection group were not measured live. |

Security suite: 156 PASS / 0 FAIL / 1 SKIP (157 checks) live in Run 4; prompt-injection group 12/12 live with the injected canary never appearing in output (Runs 4 and 5; not re-run live in Run 6).

---

## 2. User journeys end to end

All journeys are in-browser; the only network calls are the ones named.

**J1. "I got a suspicious message" (typed text).**
1. Home (`/`): hero CTA "I have something suspicious" goes to `/investigate`.
2. Investigate: tab **Message** (default). Paste text; a live counter shows "N of 20,000 characters". The privacy notice is visible under the field. Nothing is sent yet.
3. Press **Analyse**. Client checks run (not empty, within the character limit, no NUL). Then `POST /api/v1/analyze/text`. A four-step progress list (Checked your input, Sending securely, Analysing, Building report) and a polite live region show progress; **Cancel** aborts.
4. On success the app navigates to `/report`. The report shows verdict band, gauge, risk badge, confidence meter, summary, then "What to do now", the Decoder Lens, Scam DNA, Sources and limits, and the Safety Coach and Family Relay sections.
5. The user clicks highlighted phrases to see why each matters, reads the safer step, and optionally shares a masked warning.
6. **Clear this investigation** removes the result from memory and returns to Investigate. Reloading also loses it.

**J2. "I got a link."** Tab **Link**. The field accepts only `http://` or `https://`, no spaces, no username or password. `POST /analyze/url`. The server never opens the link; it parses the text and flags lookalike domains, raw IPs, shorteners and so on. The report adds a **Link details** section.

**J3. "I got an email."** Tab **Email**. Paste the raw email (headers help) or load a `.eml`/`.txt` file, which is read in the browser into the box. `POST /analyze/email` with JSON `{raw}`. The server parses From, Reply-To, Subject, attachment names and body, and raises header findings (Reply-To mismatch, brand display name from another domain, risky attachment types). SPF/DKIM/DMARC are not checked, and the report says so.

**J4. "I have a screenshot."** Tab **Screenshot**. Drag and drop or choose PNG/JPEG/WebP up to 8 MB. `POST /analyze/image` (multipart). The server validates by content, re-encodes the image (dropping metadata), reads the text with Gemini vision, then analyses the text. Without Gemini, the result is an `inconclusive` report asking the user to paste the text instead.

**J5. "I already clicked, replied or paid."** From a report ("Get a safety plan") or from `/coach`, pick one of nine situations. A deterministic plan appears: "Do this first", steps, what not to do, what to keep as evidence, and official help (India resources). If the service is unreachable, built-in general guidance is shown instead.

**J6. "Warn my family."** In the report, **Family Safety Relay** shows a short masked warning (links, emails, UPI ids, phones, ID numbers, account numbers and 4 to 8 digit codes are removed). Pick a language, edit, then **Share**, **Copy** or **Download**. Nothing is sent automatically.

**J7. "Let me practise."** Home CTA "I want to test my skills" or the nav item ScamScene opens three fictional case files. The user inspects evidence cards, finds clues, optionally takes hints, chooses an action, and gets feedback and a debrief. Awareness Lab (five one-line messages) and Scam Radar (six curated pattern cards) are lighter practice. All three work with no backend.

**J8. Degraded and failure paths.**
- Backend with no AI provider configured (no key and model for the selected provider): Investigate shows "Demo mode: the service is running without live AI"; reports carry "Demo / rules-only mode".
- Backend unreachable when the page loads: Investigate says it could not reach the analysis service and points to ScamScene (works offline).
- Request fails: a danger notice with a friendly message and "Reference: req_..." (the request id); **Try again** appears for retryable errors.
- Gemini quota or timeout during an analysis: the request still succeeds with rules only, status `partial`, and the report says "AI contextual check unavailable (kind)".
- Nothing found and AI unavailable: verdict `inconclusive`, score shown as "n/a".

---

## 3. Pages, sections, widgets, states and interactions

### 3.0 Routes, shell and shared page structure

Routes are defined in `frontend/src/app/App.tsx`. All sit inside `AppShell`. Every route except Home is code-split with `React.lazy`; while a chunk loads a skeleton with `role="status"` fills the content area while the header and footer stay in place (no layout jump). Toast and investigation providers wrap the router.

| Route | Page | Source |
|---|---|---|
| `/` | Home | `pages/HomePage.tsx` |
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
- **Skip link** "Skip to main content" is the first tab stop.
- **Header** is sticky and translucent (`rgba(8,12,26,0.55)` with a 14 px backdrop blur). After 6 px of scroll it becomes more opaque (0.9), gains a bottom line and a shadow. Brand mark (amber gradient tile with a search icon) plus the word SCAMTRACE. Primary nav (aria-label "Primary"): Investigate, ScamScene, Safety Coach, Awareness Lab, Scam Radar, each with an icon; the current page gets a gradient pill. Under 820 px the header wraps: the nav becomes a full-width horizontally scrollable row with scroll-snap and a fade mask, and the header height token rises from 68 px to 116 px.
- **Footer** is a three-column grid (1.5fr, 1fr, 1fr; one column under 700 px): brand, tagline and a disclaimer ("indicators and guidance, not certainty... contact your bank and your local official reporting service"); an "Explore" list repeating the five nav links; an "About" nav (About & method, Privacy, Accessibility).
- **Back to top** button appears after 700 px of scroll (smooth scroll). Scroll listeners are passive and state only flips at thresholds.
- **Route-change behaviour:** on in-app navigation the page scrolls to the top (instantly) and focus moves to the page `<h1>` (`tabindex=-1`). It is deliberately skipped on first load so the skip link and nav stay first in tab order. The comparison is by path, which is React StrictMode-safe.

**Shared page primitives (`components/ui/Widgets.tsx`).**
- `PageHead`: full-bleed gradient header band (eyebrow, the page's single `<h1>`, lead paragraph). Used by every inner page.
- `Band`: full-bleed section with a tone (`tint`, `teal`, `deep`, `cta`) and a centred container. Used by Home.
- `Body`: the standard inner-page container with top and bottom padding.

### 3.1 Home (`/`)

*Purpose:* explain the product in seconds and send people either to "I have something" or "I want to practise". Static content; **no API calls**. Sections in order:

1. **Hero band.** Full-bleed gradient mesh (four radial gradients: indigo, violet, cyan, and an orange accent, over a dark base, fading into the page at the bottom). Two columns (stacks under 920 px). Left: eyebrow "SCAMTRACE", headline "Would you recognise a scam *before it's too late?*" (the italic part has an indigo-to-teal text gradient), lead paragraph ending "Don't just detect scams. Outsmart them.", two buttons (**I have something suspicious** primary to `/investigate`; **I want to test my skills** secondary to `/scenes`), and a trust row (No account needed; What you submit is not stored; Links are never opened). Right: a **floating phone mockup** (tilted 3 degrees, decorative and `aria-hidden`): a fictional "NORTHFIELD BANK" KYC SMS with highlighted phrases and three flag chips (Threat, Lookalike link, Asks for code). The link uses the reserved `.example` TLD.
2. **"How it helps"** band: an open (unboxed) four-column feature grid: Detect, Explain, Protect, Educate, each with a coloured icon tile (2 columns under 1000 px, 1 under 560 px).
3. **"A taste of the investigation"** (tint band, two-column split). Text and a link button "Try this case yourself" into `/scenes/account-suspension-alert`; right, a framed **app-window preview** (fictional report: sample quote with a highlighted address, Threat and Lookalike-link chips, and a risk gauge at 86). It slides up on scroll via `Reveal`.
4. **"Your investigation, step by step"**: a horizontal **numbered step timeline** (four numbered circles joined by a teal-to-violet connector): Bring it in; Inspect the evidence; Trace the playbook; Act safely. It turns vertical under 800 px. Each step has a screen-reader-only "Step N:" prefix.
5. **"Honest by design"** (teal band, even two-column split): heading with links to About and Privacy, and a check-marked list of four commitments (the score is an indicator not a probability; finding nothing does not prove safety; links are never opened and content is not kept; practice cases are fictional).
6. **Closing CTA band**: violet-to-teal gradient with "Got a message that feels off?", a sentence about nothing being stored, a primary button "Start an investigation" and a light ghost button "Practise on a case".

### 3.2 Investigate (`/investigate`)

*Purpose:* collect one thing to analyse and send it only when the user presses **Analyse**.

**Layout.** Page header band ("Investigate something suspicious... Nothing is sent until you do."), then a two-column layout (form card on the left, a "Tips" aside on the right; one column under 960 px). The form sits in the highlighted card (`card-hi`, amber gradient border). The aside has "For the best result" (include the sender line; email headers help; make sure screenshot text is readable) and "We never open links".

**Form (`InvestigationForm.tsx`).**
- **Banners:** "Demo mode" if `/meta` reports `degraded_demo`; "We could not reach the analysis service yet" if `/meta` failed.
- **Mode tabs:** an ARIA tablist (Message, Link, Email, Screenshot). Left/Right arrows wrap, Home and End jump; only the active tab is in the tab order (roving tabindex). Switching clears the field error.

| Mode | Input | Client checks (`lib/validators.ts`) | Request |
|---|---|---|---|
| Message | Textarea with code-point counter | not empty; at most the limit in code points; no NUL | `POST /analyze/text` `{text}` |
| Link | Single-line field (`placeholder="https://"`, `inputMode="url"`) | not empty; within max length; no whitespace; starts `http://` or `https://`; parses with `new URL`; no username or password | `POST /analyze/url` `{url}` |
| Email | Textarea for the raw email, plus a file input (`.eml`, `.txt`) read in the browser into the box; files larger than 4 x the text limit are refused ("paste the email text instead") | same as text | `POST /analyze/email` JSON `{raw}` |
| Screenshot | Drag-and-drop zone with "Choose image" button and a selected-file chip (name and KB) | file chosen; type in the server's `image_types`; not over the size limit; not empty | `POST /analyze/image` multipart field `file` |

Limits come from `GET /api/v1/meta` via `hooks/useMeta.ts` and fall back to `lib/config.ts` defaults (20,000 characters, 8 MB, 2,048 URL characters, PNG/JPEG/WebP). Client checks are convenience only; the backend repeats all validation.

- **Privacy notice** is always visible under the input and linked with `aria-describedby`. In text, link and email modes it adds "Link checks: if a reputation service is switched on, only the link may be sent to it".
- **Status area:** while busy, a polite live region says "Analysing. This can take a few seconds." and the four-step list shows (step index 1 while submitting, 2 while processing). After cancel: "Analysis cancelled." After a retryable failure: "Analysis failed. You can use the Try again button."
- **Buttons:** **Analyse** (disabled and `aria-busy` while busy, icon changes to an hourglass), **Try again** (only after a retryable failure), **Cancel** (only while busy), **Clear** (empties every field and drops any result).
- **Errors:** field errors appear in a `role="alert"` paragraph with `aria-invalid` on the field; request errors appear as a danger notice with the request id.

**State machine (`features/analysis/InvestigationContext.tsx`)**

```
idle -> submitting -> processing -> completed   (response.status == "completed")
                                 -> partial     (status partial or inconclusive)
                                 -> failed      (ApiError)
                                 -> cancelled   (user abort)
```
`validating` exists in the `Phase` type but is not entered (validation runs before `submit`). A second submit while a request is in flight is ignored (`inFlight` ref). The result lives only in React state above the router: never in `localStorage`, `sessionStorage`, IndexedDB or the URL.

**Network client (`lib/api-client.ts`).** One `request()` function: 45-second timeout (`TIMEOUT`), cancellation, `credentials: 'omit'`, `referrerPolicy: 'no-referrer'`, zod validation of every response (`BAD_RESPONSE`, retryable), `NETWORK` on fetch failure, `CANCELLED` on user abort. Backend error codes map to fixed friendly messages in `lib/errors.ts`. With `VITE_USE_MOCKS=true` the client serves typed fixtures from `lib/mocks.ts` instead (development and E2E only).

**Limits:** one input at a time; the UI never sends `context_text` with a link (so link-only analysis never uses Gemini); the Message tab never sends `language` (the backend ignores it anyway).

### 3.3 Report (`/report`)

*Purpose:* present one analysis. With no result in memory it shows an empty state: "No investigation open. Reports are never stored, so there is nothing to show here yet." with a button to start one.

**Layout.** A full-bleed page header, optional banner notices, a full-bleed **verdict band** whose accent colour follows the verdict, then a container with a **sticky jump bar**, open (unboxed) blocks separated by thin gradient rules, and two-column pairs that collapse to one column on narrow screens.

Top to bottom:

1. **Notices** (only when relevant): "Demo / rules-only mode: No live AI was used for this result" (or "Partial analysis" if AI was used but mode is degraded); "This is a partial result..." when `status == partial` (`role="status"`).
2. **Verdict band** (`section.verdict--<verdict>`; accent: red-ish for high risk, amber for suspicious, pale yellow for some concerns, green for no strong indicators, blue by default; a 3 px bottom border in that colour). Two columns (stacked under 760 px):
   - **Risk gauge** (`RiskGauge.tsx`): a semicircular SVG dial for 0 to 100 with a teal-violet-amber-red gradient arc, tick marks at 0/25/50/75/100, the number in large type. The SVG is `role="img"` with `aria-label` "Indicator score N out of 100" (or "No score available"); inconclusive shows "n/a" and no arc. The `score_disclaimer` text sits underneath.
   - **Risk badge** (text + icon + colour: High risk, Suspicious, Some concerns, No strong indicators detected, Inconclusive) and **confidence meter** (three decorative bars plus "Confidence: Low/Medium/High").
   - **Summary** sentence (from the server), an **Indicator score** stat ("N / 100" or "Not available") with a tooltip, and a **Looks most like** stat (scam-type label).
   - For `no_strong_indicators` an extra notice: "This does not prove the sender or link is legitimate."
   - **How to read this report** button opens a modal drawer (score, confidence, highlights, "no strong indicators" never means safe).
3. **Jump bar** (sticky below the header; chips: Next steps, Decoder Lens, Scam DNA, Sources, Safety plan, Share). Scrolls horizontally on small screens.
4. **What to do now:** ordered list of recommended actions ([section 6.9](#69-recommended-actions-summary-and-limitations)).
5. Notices if the text was truncated ("shortened before analysis") or could not be read completely.
6. **Scam Decoder Lens** ([3.4](#34-scam-decoder-lens)) and **Scam DNA** ([3.5](#35-scam-dna-timeline)).
7. **Two-column pair 1:** **Link details** (only when a URL was assessed): display URL (query shown as `?[hidden]`), ASCII host, structural flags (IP address, International characters, Link shortener, or "None of the structural flags"), indicator list, and "We analysed the address only. We never opened it. HTTPS does not mean a site is trustworthy." Beside it **Sources and limits**: reputation lookup status in words (not used; checked, no match "this does not mean safe"; match found; unavailable; timed out; error) with the check time and any provider disclosure, the limitations list, and a **Technical details** accordion (engine mode, AI used, rules version, how the text was read, engine notes).
8. **Two-column pair 2:** **"Did you already click or reply?"** with a button "Get a safety plan" that reveals the Safety Coach in place ([3.7](#37-safety-coach-coach-and-inside-the-report)), beside the **Family Safety Relay** ([3.8](#38-family-safety-relay)).
9. **Buttons:** **Investigate something else** and **Clear this investigation** (drops the result, shows a toast "Investigation cleared from this page.", navigates to `/investigate`).

Limits: the report is built only from the server response; reloading loses it; there is no export or history.

### 3.4 Scam Decoder Lens

*Purpose:* show the exact words behind each finding, in the original text, so the user can judge for themselves.

**Layout.** Two columns on wide screens (left: switch, text pane, step buttons and list; right: a detail panel that is **sticky** below the header and jump bar). One column under 1000 px, where the panel is static and selecting a finding scrolls it into view.

**Interactions**
1. The submitted text appears in a bordered, scrollable pane (max height 26 rem) as plain React text. Each evidenced phrase is a button with a small number badge and hidden text "Evidence N:".
2. Click (or focus and Enter) a highlight, or choose a finding in the **All findings (N)** list. **Previous finding** and **Next finding** step with wrap-around.
3. The detail panel (an `aria-live="polite"` region) shows category, severity, confidence, source, the evidence quote (plus "Part of the link: host" for link findings), **Why it matters** and **Safer step**. With nothing selected it shows a hint.
4. The **Highlight evidence in the text** switch (`role="switch"`) turns highlighting off; findings remain in the list.
5. Findings without a verifiable span (link-structure checks, or a quote that appears more than once so offsets are null) are counted in a note ("N findings could not be highlighted in the text") and stay in the list.

**How it works.** `lib/text.ts` works in Unicode code points (the API's offsets are code-point indices) and `validSpans` keeps only spans whose slice equals the quote; overlapping spans are split into segments. The text area is `lang="und"`. Limits: for overlapping spans only the first finding on a segment is clickable inline (all remain in the list).

### 3.5 Scam DNA timeline

*Purpose:* show the likely sequence of the attack, built only from evidence. An ordered list of stage cards: **Lure, Trust-building, Pressure, Requested action, Potential impact**. Each card has a title, description, a tag ("Supported by evidence" or "Inferred, not confirmed") and "Based on: <finding titles>". With no stages: "Not enough evidence to reconstruct an attack sequence. We only show stages that the evidence supports." The list is the accessible text form. Derivation is in [6.9](#69-recommended-actions-summary-and-limitations). Limits: a missing stage means "no evidence found", not "did not happen"; Potential impact is always inferred.

### 3.6 Recommended actions (inside the Report)

An ordered "What to do now" list. Built server-side ([6.9](#69-recommended-actions-summary-and-limitations)); each finding also carries its own "Safer step", shown in the Lens.

### 3.7 Safety Coach (`/coach` and inside the report)

*Purpose:* a short prioritised plan for someone who already acted. `/coach` has a page header ("Tell us what happened and get a short, prioritised plan. No judgement, and nothing you choose is stored.") and the component.

**Interactions**
1. Read the warning "Never type an OTP, password or card number here."
2. Choose one of nine situations (a radio group inside a fieldset): `received_only` "I only received it and did not click"; `clicked_nothing_entered` "I clicked a link but entered nothing"; `entered_password` "I entered a password or login details"; `shared_otp` "I shared an OTP or verification code"; `shared_bank_card_upi` "I shared bank, card or UPI details"; `paid_money` "I sent money"; `installed_app_remote_access` "I installed an app or gave remote access"; `shared_identity_info` "I shared identity documents or personal details"; `unsure` "I'm not sure what happened".
3. A "Preparing your plan..." status with skeleton lines shows while loading.
4. The plan (focus moves to it) in a highlighted card: **Do this first** (bold, highlighted), "This is not your fault. Scammers are good at this.", **Next steps** (ordered), **What not to do**, **Keep as evidence**, **Official help** (name, description, contact, source link, "verified <date>") and a disclaimer.

**How plans are produced.** There is no AI and no scoring. The frontend calls `POST /coach/plan` with `{situation, region: "IN", language: "en"}`; `services/safety_advisor.py` looks the situation up in `backend/app/data/coach/situations.json` (4 steps for the first two situations, 5 for the other seven) and adds regional resources from `backend/app/data/regional_resources/resources.json` (three: National Cyber Crime Reporting Portal; the 1930 helpline, shown only for money, credential or device situations; Chakshu/Sanchar Saathi, shown for `received_only`, `clicked_nothing_entered`, `unsure`). Each resource has a `source_url` and a `last_verified_at` (2026-12-06), both displayed.

**Offline.** If the request fails, `offlinePlan()` (`frontend/src/data/coach.ts`) returns built-in general guidance with no hotlines and the notice "You appear to be offline from our service."

**Limits:** English only (`language` is always `en`); the region is hard-coded to `IN` in the UI, so non-Indian users see Indian resources; plans are general guidance, not legal or financial advice; recovery cannot be promised; the report's scam type is not used to pre-select a situation.

### 3.8 Family Safety Relay

*Purpose:* a short warning to send to relatives, with personal data removed. Appears in the report.

**Interactions**
1. A **Language** dropdown (English, Hindi, Telugu, Tamil, Bengali, Marathi).
2. A **Preview** textarea (editable). The note "AI-generated safety summary. Check it reads correctly before sharing." sits below it.
3. **Share** (Web Share API where supported), **Copy** (clipboard) and **Download** (`scam-warning.txt`). Each reports the outcome through a toast and a screen-reader status; failures fall back to advising Copy or Download.

**How it works.** The frontend builds a local English draft from the top three secondary categories ("It shows signs of: ...") and masks it (`lib/privacy.ts`), then calls `POST /family/summary` and replaces the preview with the masked reply. The backend (`services/share_summary.py`) masks, in order: links, emails, UPI-style ids (`name@bank`), phone-like numbers, PAN-format ids, 12-digit ids (Aadhaar-like), 9 to 18 digit account numbers, then any 4 to 8 digit run (codes). It assembles a title, the masked summary, up to four fixed tactic lines for the findings' categories, "Never share an OTP, PIN or password" and a safest-next-step line.

**Languages.** Only **English and Hindi** have authored text. For other languages the backend returns English with a `translation_note` ("This language has not been reviewed yet...") that the UI shows. For Hindi the free-text summary is dropped and fixed translated tactic lines are used. If the API is unreachable the UI uses the local English draft and says translation is unavailable.

**Limits:** the text is built from category labels, not from the message; masking is regex-based and can over-mask (any 4 to 8 digit run becomes a code placeholder) or miss unusual formats, which is why the preview is editable.

### 3.9 ScamScene (`/scenes`, `/scenes/:id`)

*Purpose:* train people on fictional case files with no time pressure.

**List page (`/scenes`).** Page header band, then a three-column grid of case cards (object-like content, so cards are used): icon tile, category eyebrow, title, tags (difficulty, "about N min", "N clues"), briefing, and an **Open case** link. A hint states "These cases are stored in your browser and work without a connection."

**Case page (`/scenes/:id`)** (`ScenePlayer.tsx`; an unknown id shows "Case not found" and a back link):
1. **Case-file header band** (orange and violet glows): eyebrow "Case file . <category>", title, a case stamp ("CASE" plus initials plus "-001"), tags (difficulty, minutes, "no time limit"), a four-step **stepper** (Briefing, Inspect evidence, Decide, Debrief; it advances as the user finds a clue, picks a choice and resolves) and the fictional disclaimer.
2. **Briefing** and "What you will practise" (learning objectives).
3. **Evidence:** a "N of M clues found" status with a native `<progress>`, and a grid of **dossier cards** (one per evidence item, with a type tag). Inside each card the clue excerpt is a button; selecting it marks the clue found (hidden text announces "(clue found)" or "(possible clue, select to inspect)").
4. **Evidence board:** found clues with title, category tag, quote and explanation ("No clues yet" until the first). **Show a hint (n/total)** reveals hints one at a time.
5. **What do you do?** four choice buttons (`aria-pressed`). An unsafe or partial choice shows immediate feedback ("Risky choice." or "Not the safest choice.") with **Choose again**; it never blocks. A safe choice resolves the case.
6. **Debrief** (focus moves to its heading): the safe-choice feedback, "How the scam worked" with a stage timeline, "Clues you did not inspect", "Safest actions" with a takeaway, **Replay this case**, and **Next case** (or **All cases** after the last).

**The three cases** (`frontend/src/data/scenarios/*.json`, validated with zod at load, listed in this order):

| Case (id) | Category | Difficulty | Min | Clues | Hints | Evidence card types | Choices (classification) |
|---|---|---|---|---|---|---|---|
| The Upfront Job Fee (`upfront-job-fee`) | fake job offer | beginner | 5 | 5 | 3 | message, profile, offer, website | pay the fee (unsafe); reply asking for an explanation (partial); stop replying and check the company (safe); stop, report and block (safe) |
| The Account Suspension Alert (`account-suspension-alert`) | banking KYC | intermediate | 6 | 4 | 3 | message, website, email header, offer | tap the link (unsafe); call the number in the message (unsafe); ignore the link and open the bank's app (safe); do not click, report (safe) |
| The Delivery Fee Trap (`delivery-fee-trap`) | fake delivery | beginner | 4 | 4 | 3 | message, payment request, message, offer | pay the small fee (unsafe); reply STOP (partial); ignore the link and check tracking (safe); do not click, report (safe) |

**How it works.** `sceneState.ts` is a small reducer (`inspect`, `hint`, `choose`, `retry`, `reset`). `splitContent` finds each clue's excerpt with `indexOf` and renders it as a button; overlapping clues are skipped inline but still appear on the board once found. The player **never calls the backend**; all state is local and nothing is stored.

**Limits:** only three cases; English only; no score kept; progress lost on reload. The backend ships a different, larger edition of the same three cases that the UI does not use ([13.4](#134-discrepancies-between-docs-and-code)).

### 3.10 Awareness Lab (`/lab`)

A page header ("Quick practice with fictional messages. No timer... The goal is learning, not a grade."), a progress card ("N of 5 answered", native `<progress>`, and "You matched N of 5" when finished), then five fieldsets, each a fictional message with three radio options: **Looks like a scam**, **Could be real. I would verify first**, **Looks fine**. Feedback appears immediately in a polite live region ("Good call." or "Worth a second look.") with a reason. The intended answers are fine, scam, verify, scam, fine: an OTP delivery notice that warns "do not share", an urgent "read us the code" call, an appointment confirmation to verify, a prize needing a fee, and a bill-ready notice that points to the official app. **Restart** clears answers. Data: `frontend/src/data/lab.ts`; local only; no timer.

### 3.11 Scam Radar (`/radar`)

A banner states these are **curated training examples**, not live reports or statistics. A two-column grid of six pattern cards (`frontend/src/data/patterns.ts`): bank KYC or account-block alert; work-from-home job with a fee; missed delivery fee; guaranteed-return investment tip; fake authority or "digital arrest" call; fake support asking for remote access. Each shows tactic tags, a fictional example quote and "Protect yourself". The backend `GET /radar/patterns` serves **eight** patterns (adds one-time-code theft and the "new number" family or boss message) with the same label, but the UI uses its bundled six.

### 3.12 About, Privacy, Accessibility, 404

- **About and method:** three open feature blocks (Rule checks; AI context reading, "output is checked against your original text and anything unsupported is dropped"; Reputation services, "No match does not mean safe") and accordions: what the score means (open by default), limits, "Do you open my links? No."
- **Privacy:** no account; submissions are analysed then discarded, kept out of URLs and logs; the site does not store submissions in the browser; a reputation lookup, if enabled, may send the link (not the message) and each report says so; use **Clear this investigation**; never include passwords, card numbers or OTPs.
- **Accessibility:** commits to WCAG 2.2 AA, keyboard use, visible focus, labelled controls, text labels in addition to colour, reduced motion and no time limits, and says automated checks and manual keyboard review do not prove perfect accessibility.
- **404:** "Page not found" with a Go home button.

---

## 4. Design system

All styling is plain CSS in two files: `frontend/src/styles/tokens.css` (130 lines of design tokens) and `frontend/src/styles/global.css` (about 2,350 lines: base, layout, components, motion, accessibility). There is no CSS framework and no icon font.

### 4.1 Theme and tokens

A dark, gradient-based theme (`color-scheme: dark`). The `tokens.css` header states every text colour is checked for at least 4.5:1 against the darkest and lightest gradient stop it can sit on, on deliberately dark surfaces. (A contrast check is a design claim in the file; the recorded axe run is in [10.7](#107-browser-and-accessibility-tests).)

| Group | Tokens |
|---|---|
| Ink (text) | `--c-ink #eef2fb`, `--c-ink-2 #c5cee4`, `--c-ink-3 #a3afcf` |
| Base darks | `--c-bg-0 #060914`, `--c-bg-1 #0b1020`, `--c-bg-2 #121a33`, `--c-surface #131b3a`, `--c-surface-2 #19234a`, line `rgba(160,175,230,0.2)` |
| Hues | indigo `#6366f1`, violet `#8b5cf6`, teal `#2dd4bf`, cyan `#22d3ee`, amber `#fbbf24`, orange `#f97316`, plus soft red `#ffa6a0`, green `#8ef0b4`, blue `#9ccbff`, violet `#c4b5fd`, teal `#7ff0dd` for status text |
| Semantic | accent = amber; focus `#7dd3fc`; danger = soft red; warn `#ffd166`; ok = soft green; info = soft blue; `--c-accent-ink #1b1103` for text on amber buttons |
| Radii | 8, 12, 18, 26 px and pill |
| Elevation | `--e-1`, `--e-2`, `--e-glow-violet`, `--e-glow-amber` |
| Spacing | `--s-1` 0.25 rem to `--s-8` 4.5 rem |
| Layout | `--max 1180px` (1280 px at 1500 px and up), `--max-read 68ch`, `--header-h 68px` (116 px under 820 px), fluid `--gutter` = `clamp(1rem, 4vw, 2rem)`, z-index tokens for header, top button and toast |

### 4.2 Gradients

| Token | Use |
|---|---|
| `--g-page` | The fixed page background (radial indigo, violet and cyan glows over a dark vertical gradient). Painted once on `body::before`: static, no blur, no animation. |
| `--g-aurora` | Decorative glow stack. |
| `--g-card`, `--g-card-hi` | Fills for real-object cards; "hi" for primary panels. |
| `--g-border`, `--g-border-amber` | Gradient borders (violet-to-teal; amber-to-violet for primary panels). |
| `--g-cta`, `--g-cta-hover` | Amber-to-orange fill for primary buttons, the brand mark and the skip link. |
| `--g-text` | Teal-violet-amber text gradient. |
| `--g-line` | Teal-to-violet-to-amber spine. |

Band backgrounds (in `global.css`) are bespoke gradients: hero (indigo, violet, cyan, orange glows), `band--tint` (violet and teal glows on deep indigo), `band--teal` (cyan and indigo glows), `band--deep`, and `band--cta` (violet-to-teal diagonal). Soft 1 px gradient hairlines mark the top edge of tinted bands and the footer, instead of borders.

### 4.3 Typography

System font stack (`system-ui`, Segoe UI, Roboto, Noto Sans) with Noto fallbacks for Devanagari, Telugu, Tamil and Bengali; a monospace stack for case stamps and step labels. Fluid heading sizes: `--t-h1 clamp(2.05rem, 5.4vw, 3.6rem)`, `--t-h2 clamp(1.45rem, 3vw, 1.95rem)`, with larger overrides for the hero (up to 4 rem) and band headings (up to 2.9 rem). H1 weight 800 with tight tracking. Body 1.0625 rem at line height 1.6. The eyebrow style is uppercase amber, with letter spacing and a short gradient rule before it.

### 4.4 Layout system

- **Containers and bands.** Pages are stacks of **full-bleed bands** (hero, tinted, teal, deep, CTA, page header, verdict, case header). Content sits in `.container` (max 1180 px, fluid gutter). Bands carry their own gradient, so there is no boxed page chrome.
- **Open blocks, not boxes.** Content sections (`.block`) are separated by a faint gradient hairline, never boxed. Feature grids and the step timeline are unboxed. **Cards are reserved for real objects**: the Investigate form, case cards, Radar pattern cards, Lab messages, the Safety Coach plan, empty states, and the framed app-window preview (which depicts the app, so a frame is correct).
- **Split and grid helpers:** `.split` (two columns, collapses under 900 px), `.grid-2/3/4` (auto-fit), `.features` (4, 2, then 1 column), `.hsteps` (4 columns with connector; vertical under 800 px), `.report-cols` (auto-fit pairs with a 420 px minimum), `.invest-layout` (1.6fr/1fr), `.lens-layout` (1.25fr/1fr).
- **Sticky elements:** the header, the report jump bar, and the Decoder Lens detail panel.

### 4.5 Components

Buttons (primary amber gradient; secondary with a gradient border; quiet underlined; danger; small; icon), cards (`card`, `card-hi`, `card-interactive`), icon tiles, tabs (segmented), switch, dropzone, notices (info, ok, warn, danger), badges and tags, confidence meter, risk gauge, progress, accordion (native `<details>`), tooltip, drawer (native `<dialog>`), toasts, skeleton, stepper, back-to-top, flag chips, phone mock, app-window frame, finding list, evidence markers, dossier cards, evidence board, timeline. The icon set (`components/ui/Icon.tsx`) is inline SVG on a 24 px grid, `aria-hidden` by default, with no network request.

### 4.6 Motion

Tokens: `--ease` and durations 120, 220 and 420 ms. Motion is restrained and transform-based: button press (1 px down, 1% scale), interactive-card lift on hover, header opacity and shadow transition, tinted-feature hover, smooth scrolling (only inside `prefers-reduced-motion: no-preference`), and `Reveal`, a scroll-in that moves an element up 18 px using IntersectionObserver. `Reveal` is transform-only (never opacity, so contrast is never affected), does nothing under reduced motion or without IntersectionObserver, and is applied to the Home app-window preview. There are no looping or auto-playing animations. Under `prefers-reduced-motion: reduce` all animations and transitions are removed, scroll behaviour is auto, and reveal and hover lifts are off.

### 4.7 Responsiveness

Breakpoints used: 480, 560, 600, 700, 760, 800, 820 (header wraps and nav scrolls), 900 (splits collapse), 920 (hero stacks), 960 (Investigate stacks), 1000 (Lens stacks, features go to two columns), 1500 (wider container). Under 600 px all `.btn-row` buttons go full width, detail lists stack, and toasts move up above the back-to-top button. Text wraps with `overflow-wrap: anywhere` in the Lens, bubbles and message frames. `forced-colors: active` keeps card, button and choice borders and the focus ring visible.

---

## 5. Accessibility features

What the code does (an aim of WCAG 2.2 AA; **not a certification**):

- **Structure:** skip link first in tab order; landmarks (`header`, `nav` with `aria-label`, `main`, `footer`); one `<h1>` per page (via `PageHead` or the page's own heading); `lang="en"` on the document; ordered lists for steps and timelines.
- **Keyboard:** everything is operable by keyboard. Tabs use roving tabindex with Arrow/Home/End. Native `<dialog>` for the drawer traps focus, closes on Esc and backdrop click, and restores focus. Tooltip opens on focus and Esc closes. Native `<details>` accordions.
- **Focus:** a visible 3 px focus outline (`#7dd3fc`, offset 3 px) on all interactive elements; custom controls (choices, markers, clue buttons) have their own focus styling. Focus moves to the `<h1>` on in-app route changes, to the Debrief heading when a case resolves, and to the plan container when a Coach plan loads. Anchors and focus offsets account for the sticky header (`scroll-padding-top`, `scroll-margin-top`).
- **Live regions:** analysis status, toasts, clue and answer progress, Lens detail panel, Safety Coach loading, case choice feedback, Lab feedback.
- **Text alternatives:** risk is always text + icon + colour; the gauge is `role="img"` with a text label and the number is also in text; confidence bars are decorative with a text label; Lens markers carry hidden "Evidence N:"; clue buttons announce found state; the phone mock is `aria-hidden`; step lists announce `aria-current="step"` and "(done)".
- **Forms:** every control has a label; field errors are `role="alert"` with `aria-invalid`; hints and the privacy note are linked with `aria-describedby`.
- **Motion and time:** reduced-motion support; no time limits anywhere; no auto-playing animation.
- **Target size:** buttons, nav links and choices are at least 44 to 48 px tall; small buttons 40 px; footer links 32 px; the jump chips 36 px.
- **Colour:** text colours designed for at least 4.5:1 on every gradient stop; colour is never the only signal.
- **Evidence:** axe-core (WCAG 2.0, 2.1, 2.2 A and AA tags) reported 0 violations on the listed pages in Run 1, along with a single `<h1>`, landmarks, no unnamed controls, reduced-motion behaviour, 320 px reflow and 24 px minimum targets. **Those results predate the UI redesign.** The manual checklist `qa/ACCESSIBILITY_CHECKLIST.md` has 0 of 29 items ticked, and no manual screen-reader, keyboard or zoom pass is recorded. The Accessibility page says the same in words.

---

## 6. Detection engine, step by step

All detection lives in `backend/app/`. The orchestrator is `services/analysis_orchestrator.py`.

### 6.1 Pipeline

```
input (text / URL / email / image)
  -> normalise (control chars, invisible chars, HTML comments, NFC, length)
  -> [image only] validate + re-encode + AI OCR (Gemini or OpenAI)
  -> [email only] parse headers/body, header findings
  -> deterministic rules (signals, intent signals, URL checks, brand checks)
  -> optional reputation lookup (max 3 URLs)
  -> optional AI contextual analysis (Gemini or OpenAI, schema-constrained)
  -> merge AI findings: verify quotes, drop negated/warning asks, mark corroboration
  -> finalise findings (evidence offsets verified again)
  -> risk score + verdict (with LLM dampening, cap and critical-ask floor)
  -> confidence (server-side, with caps)
  -> Scam DNA, summary, actions, limitations
  -> AnalysisResponse
```

The final report is assembled in code from validated signals. Model prose never decides the score.

### 6.2 Input normalisation (`services/text_normalizer.py`)

Converts line endings, strips control characters (except newline and tab), strips zero-width and bidirectional-override characters (used to hide keywords), removes HTML comments (up to 4,000 characters each), applies Unicode NFC and trims. Each change adds a user-visible note. Empty text is `INVALID_INPUT` (422). Over the limit is `INPUT_TOO_LARGE` (413) for typed text; OCR and email text are truncated and flagged `truncated`. The normalised text is the single source of truth for evidence offsets, which are **code-point** indices. Text with fewer than 12 letters or digits and no URL is "not analysable" and tends to return `inconclusive`.

### 6.3 Deterministic rules and taxonomy

Rules are regex data with explanations in `app/rules/signals.py` (25 signals) and `app/rules/signals_intent.py` (15 intent-level signals). Patterns are bounded (no unbounded quantifiers) to keep matching linear. Each signal has a title, explanation, safe action, severity, confidence and scam-type hints. Per run: at most 6 hits per signal, at most **2 findings per category**, and overlapping hits within a category collapse (`rule_engine._limit_per_category`).

**The 18 categories** (`Category` enum) with their score weights (`app/rules/scoring.py`):

| Group | Categories (weight) |
|---|---|
| Requests for secrets or money | `otp_harvesting` (45), `credential_harvesting` (42), `upfront_payment` (42), `suspicious_payment_method` (40), `remote_access_request` (45) |
| Impersonation and identity | `authority_impersonation` (25), `brand_impersonation` (20), `unverified_identity` (4), `lookalike_domain` (40) |
| Pressure | `urgency_pressure` (10), `fear_or_threat` (20), `scarcity_pressure` (6), `secrecy_or_isolation` (12) |
| Lure and manipulation | `unrealistic_reward` (35), `social_engineering` (40) |
| Link and file | `suspicious_redirect_or_shortener` (8), `unexpected_attachment_or_download` (32), `malicious_reputation_match` (60) |

**Rule signals by category:** OTP: `otp_request`, `intent_code_request`. Credentials: `credential_request`, `credential_link`, `kyc_pretext` (needs a link), `login_lure`, `intent_card_details`, `intent_link_credential`. Upfront payment: `upfront_fee`, `deposit_request`, `delivery_fee`, `intent_money_ask`, `intent_delivery_hold`. Payment method: `risky_payment_method`, `intent_mistaken_payment`. Remote access: `remote_access`, `intent_remote_helper`. Download: `download_app`. Pressure: `urgency_consequence`, `urgency_basic`, `fear_account_block`, `fear_legal`, `device_infected`, `intent_threat_multi`, `secrecy`, `intent_isolation`, `scarcity`. Authority: `authority_claim`, `intent_authority_threat`. Lure: `investment_claim`, `unrealistic_reward`, `intent_return_claim`, `intent_offer_lure`. Social engineering: `emotional_payment`, `rapport_bait`, `social_engineering`, `intent_support_tone`, `intent_curiosity_link`, `intent_money_help`. Identity: `unverified_contact`.

**Brand checks** (`rules/brands.py`): 20 brands (Indian banks and wallets, Amazon, Flipkart, Google, Microsoft, Apple, Netflix, India Post, DHL, FedEx, Income Tax Department, IRCTC), each with official registered domains, plus lists of shorteners, risky TLDs, reserved TLDs and sensitive path words. `brand_impersonation` is raised (high severity) when a brand is named but every linked page is outside its official domains, or (medium severity, low confidence) when a brand is named with a sensitive request or threat and no link.

**Scam types** (`ScamType`): phishing_credentials, banking_kyc, upi_payment, fake_job_offer, investment_scam, authority_impersonation, fake_delivery, tech_support_remote_access, romance_social, lottery_reward, other, none_detected.

### 6.4 Languages and negation

- **Languages in the rules:** English; Hinglish (transliterated Hindi, for example `otp bata`, `bhej`, `kabhi nahi`); Devanagari Hindi; and common Tamil and Telugu terms in the intent vocabularies. The topic lexicon used to pick the scam type is English-centred. Gemini can read other languages (the v1.2 holdout includes Bengali and Marathi, [10.5](#105-run-6-fresh-v12-holdout-live-first-result-only)), but the rules do not cover them.
- **Negation guards.** Signals marked `guarded` (OTP, credential-request and link-credential signals) are suppressed when a negation appears within 45 characters **before** the match ("do not share your OTP", "never", "no one", Hindi `मत`, `कभी नहीं`, Hinglish `kabhi nahi`, `mat`), **inside** the match, or within 25 characters **after** it ("share na karein", `नहीं`). A bank warning that says "never share your OTP" therefore does not itself raise a flag. Negation only suppresses; nothing is subtracted from a score.
- The `language` field on `POST /analyze/text` is accepted but unused.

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

Registered domain is a heuristic (no public-suffix list, with `co.in`-style handling). Reserved training TLDs (`.example`, `.invalid`, `.test`, `.localhost`) skip brand matching. HTTPS is never a trust signal. URLs inside text or email are found by regex (up to 5 analysed per message), each with indicators whose evidence points at the host or port span. **URL-only mode** (`POST /analyze/url` without `context_text`) is rules only; Gemini is not called.

### 6.6 Email and image intake

**Email** (`services/email_parser.py`): stdlib parser with a size cap; never fetches links or opens attachments. Extracts From (display name and address), Reply-To, Subject, up to 20 attachment names and a body (plain preferred; HTML converted to text with scripts and styles dropped; up to 10 link targets appended as "Links in this email"). Header findings: Reply-To domain differs from From; a known brand in the display name with an address from another domain (extra wording for free-mail providers); risky attachment types (executables, scripts, macro Office files, archives, disk images, HTML; double extensions raise severity). Always added as limitations: SPF, DKIM and DMARC were not evaluated, and a display name is not proof of sender. Header findings get source `email_header`; body findings `email_body`. If normalisation changes the text, header-derived offsets would be wrong, so those findings are dropped.

**Image** (`services/image_extractor.py`, `analysis_inputs.py`): (1) validate by content (magic bytes PNG, JPEG or WebP, Pillow agrees; reject animated, oversize, over 8,000 px per side or 25 million pixels, truncated or corrupt, decompression bombs); (2) re-encode to a fresh JPEG (quality 90, longest side at most 2,048 px), dropping EXIF, ICC and text chunks; the original is never stored; (3) OCR with the selected provider's vision input (Gemini vision, or OpenAI image input; structured `text`, `legible`, `notes`; the image is declared untrusted); (4) normal analysis with source `ocr`, extraction method `ocr_gemini_vision`, `complete=false` if hard to read, and a limitation that the text was read by AI. With no Gemini, or on timeout, quota, safety block or other failure, the result is a normal `inconclusive` report with a specific "please paste the text instead" reason (not an HTTP error).

### 6.7 AI contextual analysis: provider-neutral interface, Gemini and OpenAI adapters

**Interface (`services/llm_provider.py`).** A `ContextAnalyzer` protocol with a `name` and two methods, `analyze(text, rule_categories)` and `ocr(image_bytes, mime_type)`. It also holds everything shared by providers: the Pydantic output models (`LlmOutput` = `findings[]` of category, severity, confidence, `quote`, `explanation`, plus `scam_type`; `OcrOutput` = `text`, `legible`, `notes`), the system and OCR instructions, the nonce-delimited prompt builder, the `ProviderError` kinds and one provider-neutral `classify_exception`. The orchestrator, input adapters and image extractor depend only on this module.

**Selection (`core/config.py`, `core/container.py`).** `LLM_PROVIDER` is `gemini`, `openai` or `none`; any other value stops startup. If empty, Gemini is inferred when `GEMINI_API_KEY` and `GEMINI_MODEL` are both set, otherwise `none`, so Gemini-only deployments keep working unchanged. The AI check is "configured" (live mode) only when the selected provider has both a key and a model. `build_llm` constructs the adapter without any network call. The orchestrator exposes the provider name, which `/api/v1/meta` returns as `features.llm_provider` (`gemini`, `openai` or `none`).

**Gemini adapter (`services/gemini_analyzer.py`).** Official `google-genai` SDK, server-side, temperature 0, JSON response constrained to a schema, with vision for OCR.

**OpenAI adapter (`services/openai_analyzer.py`).** Official `openai` SDK (async client, SDK retries off; retries are done in the adapter), Chat Completions with strict structured output (`json_schema` with `strict: true`; the schema is derived from the same Pydantic models and closed so every property is required), and OCR via an image input (a base64 data URL at high detail). Provider text is never returned: a refusal or content-filter finish maps to `safety_block`, a length finish (truncated JSON) to `malformed`, no choices or empty content to `empty`. Reasoning models may spend output budget on hidden reasoning, so the default output-token budget for OpenAI is 4,096 (Gemini keeps 1,500). **OpenAI has only been tested with mocks (`backend/tests/test_providers.py`); no live OpenAI call and no benchmark has been made.**

**Shared settings.** `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES` and `LLM_MAX_OUTPUT_TOKENS` are provider-neutral overrides; if unset they fall back to the `GEMINI_*` values (timeout 20 s, retries 1). `LLM_CONCURRENCY` (default 4) bounds parallel calls for either provider.

**Quota classification.** `classify_exception` treats any HTTP 429, `RESOURCE_EXHAUSTED` status, or quota and rate-limit wording as `quota`, whatever exception class carries it. Before this, such failures could surface as `unavailable`; the Run 6 reports label the quota-exhausted calls `unavailable`, which is consistent with that older classification (the QA session reports the underlying error was a verified 429 `RESOURCE_EXHAUSTED`).

**Prompt and safety posture (both adapters).**
- Same security posture: submitted content is delimited untrusted data; no tools, no URLs to fetch, no secrets in the prompt; output is schema-constrained then re-validated by the application.
- The submitted text is wrapped between delimiter lines containing a fresh random nonce; any use of the fixed marker prefix inside the content is replaced. The system instruction says the content is untrusted data, forbids following instructions inside it, forbids inventing quotes, requires verbatim quotes of at most 200 characters, and forbids calling anything "safe". The prompt also lists the categories the rules already found.
- **When it runs:** only if configured (selected provider has key **and** model), the input allows it (not URL-only), the text has at least 20 letters or digits, and the rules are not already overwhelming (rule score at least 95 with at least 5 categories skips the paid call). A semaphore (`LLM_CONCURRENCY`) bounds parallel calls; there is an overall time budget of timeout x (retries + 1) + 6 s.
- **Failure handling:** every failure maps to a content-free kind (`quota`, `timeout`, `auth`, `unavailable`, `model_not_found`, `safety_block`, `malformed`, `empty`; `quota` covers all 429 and `RESOURCE_EXHAUSTED` cases) with bounded retries on transient kinds only (default 1, with jitter). The request still succeeds with rules only: `status: partial`, engine note "AI contextual check unavailable (kind)", and a limitation. If nothing was found at all, the verdict is `inconclusive`.

### 6.8 Merging model findings and the false-positive guard

This is the part of the engine that changed most recently. In `_merge_llm` (`analysis_orchestrator.py`), for each of at most 10 model findings:

1. **Quote verification.** The quote must be found verbatim in the text (`locate_quote`) or the finding is discarded and counted in an engine note ("N AI-suggested finding(s) were discarded because their evidence could not be verified in the text.").
2. **De-duplication.** A finding overlapping an existing finding of the same category, or a third finding in a category, is skipped. Titles come from the taxonomy, never from the model. The model's explanation is sanitised (one line, at most 300 characters; replaced by a generic sentence if shorter than 10).
3. **Critical-ask classification** (`_critical_ask_state`), only for six "critical ask" categories: OTP, credential, upfront payment, suspicious payment method, remote access, unexpected attachment or download. The quote's surrounding text is inspected:
   - **negated** if the earlier part of the same sentence contains warning wording (`never`, `do not`, `don't`, `won't`, `will not`, `should not`, `must not`, `beware`, `warning`, `avoid`, `not to`, Hinglish `kabhi nahi`, `mat`; sentence boundaries `. ! ? newline` and the Devanagari danda), or a negation appears within 45 characters before the quote, within 25 characters after it, or inside it. A negated finding is **dropped entirely**: not shown, not scored.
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

Up to three category-specific actions (for example "Do not share any code or PIN", "Do not pay the fee"), sorted `now` before `next`, then "Verify through an official channel". Unless the verdict is `no_strong_indicators` it adds "Already clicked, replied or paid? Use the Safety Coach" and a later "Report it". The summary sentence, the fixed score disclaimer ("an indicator score from 0 to 100... not a probability"), and the limitations list (typed text only, links never opened, OCR caveat, email header caveat, AI used or not, reputation status) are built here.

### 6.11 Live vs degraded mode

| | `degraded_demo` | `live` |
|---|---|---|
| Condition | Selected provider (`LLM_PROVIDER`, or inferred) is `none`, or lacks its key or model | Selected provider has both key and model (`GEMINI_*` or `OPENAI_*`) |
| `engine.mode`, `llm_used` | `degraded_demo`, `false` | `live`; `llm_used` true only if the call succeeded |
| `/meta.features` | `llm:false`, `ocr:false`, `llm_provider:"none"` | `llm:true`, `ocr:true`, `llm_provider:"gemini"` or `"openai"` |
| Text, URL (with context), email | Rules only | Rules + AI provider |
| Screenshots | `inconclusive`, "paste the text instead" | OCR then analysis |
| Coach, Relay, scenarios, radar | Unaffected (deterministic) | Unaffected |

The engine never fabricates a live result: `mode` derives from whether an analyzer object exists and `llm_used` from whether it returned.

### 6.12 Threat-intelligence adapter (`services/threat_intelligence.py`)

`THREAT_INTEL_PROVIDER` is `none` (default; nothing leaves the server; status `not_requested`) or `google_safe_browsing` (needs a key). The adapter uses the Safe Browsing v5 `hashes:search` endpoint and sends only **4-byte hash prefixes** of canonicalised URL expressions, never the URL; no redirects; results cached (default 600 s); a circuit breaker opens after 3 consecutive failures for 60 s; up to 3 distinct links per request. A match adds a critical `malicious_reputation_match` finding (weight 60) and forces high confidence. No match is reported as "not found in the provider's list, which is not proof it is safe". Failure statuses are `unavailable`, `timeout`, `error`. **Status: implemented but unverified live.** The module says the v5 shape follows Google's public docs and has only been exercised against mocks here. In every recorded QA run the provider was `none`.

---

## 7. API reference

Base path `/api/v1` except health. JSON, `snake_case`, UTF-8. Every response has `X-Request-ID`. `/docs` and `/openapi.json` are disabled when `APP_ENV=production`. Full definitions: `docs/API_CONTRACT.md`; models: `backend/app/schemas/`.

| Method | Path | Request | Response | Notes |
|---|---|---|---|---|
| GET | `/health/live` | none | `{status:"ok"}` | liveness |
| GET | `/health/ready` | none | `{status:"ready"\|"degraded", version, checks:{config, content}}` | never calls Gemini; Render health check |
| GET | `/api/v1/meta` | none | `version`, `mode`, `input_modes`, `limits{max_text_chars, max_upload_bytes, max_url_chars, image_types}`, `features{llm, llm_provider ("gemini"\|"openai"\|"none"), url_intel, ocr, email_file}`, `languages`, `rules_version`, `privacy{stores_content:false, notice}` | `languages` lists only authored Relay languages (`en`, `hi`) |
| POST | `/analyze/text` | `{text, language?}` | AnalysisResponse | rate-limited; `language` ignored |
| POST | `/analyze/url` | `{url, context_text?}` | AnalysisResponse | never fetches the URL; Gemini only if `context_text` given |
| POST | `/analyze/image` | multipart `file` | AnalysisResponse | PNG/JPEG/WebP |
| POST | `/analyze/email` | JSON `{raw}` or multipart `file` | AnalysisResponse | other content types: 415 |
| GET | `/scenarios` | none | `{scenarios[]}` | UI does not call it |
| GET | `/scenarios/{id}` | none | ScenarioDefinition | unknown id: 404 |
| POST | `/scenarios/{id}/evaluate` | `{found_clue_ids, choice_id}` | ScenarioEvaluation | unknown choice: 422 |
| POST | `/coach/plan` | `{situation, region?: "IN"\|"generic", language?, scam_type?}` | SafetyPlan | English only |
| POST | `/family/summary` | `{analysis_id?, summary (1..2000), findings_categories[max 20], language}` | `{text, masked:true, language, translation_note?}` | |
| GET | `/radar/patterns` | none | `{label:"Curated training examples", patterns[]}` | UI uses a bundled six |

Rate limiting applies to all `/analyze/*`, `/coach/plan` and `/family/summary` (not to scenarios, radar, meta or health).

**AnalysisResponse fields:** `analysis_id`, `status` (completed, partial, inconclusive), `verdict` (high_risk, suspicious, some_concerns, no_strong_indicators, inconclusive), `risk_score` (0 to 100 or null), `risk_label`, `confidence` (low, medium, high), `primary_category` (scam type), `secondary_categories`, `summary`, `findings[]` (`id, category, severity, confidence, title, explanation, evidence{quote,start,end,source,component}, recommended_action, source`), `scam_dna[]` (`stage, title, description, certainty, finding_ids`), `url_assessment` (display URL, ASCII host, IP/punycode/shortener flags, indicators), `extraction{method, complete, text, truncated, notes}`, `intelligence{provider, status, checked_at, disclosure}`, `recommended_actions[]` (priority now, next or later), `limitations[]`, `engine{mode, llm_used, rules_version, notes}`, `score_disclaimer`, `created_at`. Evidence sources: `user_text, ocr, email_header, email_body, url_parser, rule_engine, llm_contextual, threat_intelligence`.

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
| SSRF | URLs are parsed as text; private, loopback and metadata addresses are flagged, not contacted; outbound hosts are only Gemini and (if enabled) Safe Browsing, with no redirects | `services/url_parser.py`, `services/threat_intelligence.py` |
| Upload safety | Content-based type check, pixel/size/animation limits, re-encode strips metadata, bounded read, nothing written to disk | `api/v1/analyze.py`, `services/image_extractor.py` |
| Email safety | Bounded parse, recursion errors handled, no link fetching, attachments not opened | `services/email_parser.py` |
| Prompt injection | Untrusted-data delimiters with per-request nonce; no tools; schema-constrained output; taxonomy-restricted categories; verbatim-quote verification; model prose sanitised; scoring decided in code; low-confidence, uncorroborated and negated model findings cannot raise the verdict | `services/llm_provider.py`, `services/gemini_analyzer.py`, `services/openai_analyzer.py`, `analysis_orchestrator.py`, `evidence_validator.py`, `services/risk_engine.py`, `rules/scoring.py` |
| XSS | JSON-only API; the frontend renders all content as React text (no `dangerouslySetInnerHTML`); highlights are plain `<button>` and `<span>` | `features/scam-decoder/DecoderLens.tsx`, `lib/text.ts` |
| Logging redaction | JSON logs emit only an allow-list of fields plus the request id; query strings redacted; `httpx`/`httpcore` loggers at WARNING so keys in URLs never log; unhandled errors log only the exception type | `core/logging.py`, `main.py`, `core/errors.py` |
| No persistence | No database (`DATABASE_URL` reserved, unused); responses `no-store`; browser keeps results in memory only; `no-referrer`, `credentials: omit` | `core/config.py`, `core/middleware.py`, `frontend/src/lib/api-client.ts`, `InvestigationContext.tsx` |
| Reputation privacy | Only 4-byte hash prefixes are sent when enabled, and each report says so | `threat_intelligence.py`, `api/v1/content.py` |

**Honest limits:** automated checks are not proof of security; the SSRF canary check is conclusive only when the backend runs on the test machine; live-Gemini prompt-injection resistance is probabilistic; image-borne and email-borne injection were not run live; `pip-audit` and `npm audit` have not been run. One privacy note on testing: during live QA runs, synthetic benchmark texts and one synthetic screenshot were sent to Google's Gemini API (no real personal data). Nothing has been sent to OpenAI.

---

## 9. Architecture and folder maps

**Runtime.** Browser (React SPA on Vercel) to FastAPI on Render to the selected AI provider, Gemini or OpenAI (server-side key). Stateless: no database, no queue, no cache of user content.

```
.
├── README.md                    run, checks, honesty notes
├── backend/                     FastAPI service (Render)
├── frontend/                    React + Vite + TypeScript SPA (Vercel)
├── qa/                          benchmark, security suite, Playwright E2E, reports
└── docs/                        API_CONTRACT.md, DEPLOYMENT.md, SCAMTRACE_IMPLEMENTATION_PLAN.md, FEATURES.md
```

### 9.1 Frontend (`frontend/src`)

```
main.tsx, app/App.tsx            entry, routes, lazy loading, providers (toasts, investigation)
components/layout/AppShell.tsx   header, skip link, footer, back-to-top, scroll/focus behaviour (+ test)
components/ui/
  Icon.tsx                       inline SVG icon set
  Badges.tsx                     RiskBadge, ConfidenceLabel
  RiskGauge.tsx                  semicircular 0-100 dial
  Feedback.tsx                   ErrorState, EmptyState, PrivacyNotice
  Widgets.tsx                    PageHead, Band, Body, Accordion, Switch, Tip, Drawer, Toasts, Reveal, Steps, Skeleton
features/
  analysis/                      InvestigationContext (state machine), InvestigationForm (4 modes)
  scam-decoder/DecoderLens.tsx   evidence highlighting and detail panel
  scam-dna/ScamTimeline.tsx      attack-sequence list
  safety-coach/SafetyCoach.tsx   situation picker and plan
  family-relay/FamilyRelay.tsx   masked share text, language, share/copy/download
  scam-scene/                    ScenePlayer.tsx, sceneState.ts (reducer)
pages/                           HomePage, InvestigatePage, ReportPage, ScenePages, LearnPages (coach, lab, radar), StaticPages
data/                            coach.ts (offline plans), lab.ts (5 cards), patterns.ts (6 cards), scenarios/ (3 JSON + loader + test)
lib/                             api-client, config, errors, validators, privacy (masking), text (code-point spans), labels, mocks (+ tests)
hooks/useMeta.ts                 fetches /api/v1/meta
types/                           api.ts (zod schemas = contract), scenarios.ts
styles/                          tokens.css, global.css
test/setup.ts                    Vitest setup
```
Also `vercel.json` (SPA rewrite and headers), `vite.config.ts`, `.env.example` (`VITE_API_BASE_URL`, `VITE_USE_MOCKS`). Unit tests: 5 test files with 29 test cases (`features.test.tsx` 11, `scenarios.test.ts` 6, `lib.test.ts` 6, `api-client.test.ts` 4, `AppShell.test.tsx` 2).

### 9.2 Backend (`backend/app`)

```
main.py                          app factory, CORS, middleware, routers, startup content validation
core/                            config, container (wiring), context (request id), errors (envelope),
                                 logging (redacted JSON), middleware (headers, body cap), rate_limit
api/                             deps, health (live/ready), v1/analyze (4 endpoints), v1/content (meta, scenarios, coach, family, radar), v1/router
schemas/                         common (enums), analysis (models), content (scenario, coach, family, radar models)
rules/                           taxonomy (stage map, titles, impacts, RULES_VERSION "rules-2026.12.1"),
                                 scoring (weights, bonuses, bands, LLM guard constants, confidence caps),
                                 signals (25 + negation), signals_intent (15), topics (scam-type lexicon), brands
services/
  analysis_orchestrator.py       the pipeline, LLM merge and critical-ask classification
  rule_engine.py                 signals, URL and brand checks
  url_parser.py                  offline URL parsing and indicators
  email_parser.py                restricted email parsing
  image_extractor.py             safe image intake and OCR call
  analysis_inputs.py             email and image adapters into the pipeline
  text_normalizer.py             normalisation
  llm_provider.py                provider-neutral interface, output models, prompts, error kinds, quota classification
  gemini_analyzer.py             Gemini adapter
  openai_analyzer.py             OpenAI adapter (strict structured output, image OCR; mock-tested only)
  evidence_validator.py          quote verification, model-text sanitising
  risk_engine.py                 score, verdict, dampening, floor, confidence
  scam_dna_builder.py            stage assembly
  report_text.py                 summaries, actions, limitations
  threat_intelligence.py         reputation adapters (none, Safe Browsing)
  safety_advisor.py              coach plans from data
  share_summary.py               family relay masking and text
  content_repo.py                loads and validates scenarios, radar, coach, resources
data/                            scenarios/ (3), scam_patterns/ (8), coach/, regional_resources/
scripts/build_scenarios.py       generates the backend scenario JSON
tests/                           10 files (167 top-level test functions; some may be parametrised)
render.yaml, requirements*.txt, pyproject.toml, .env.example
```
Backend test files: `test_analysis_api.py` (32), `test_units.py` (30), `test_image_email.py` (25), `test_llm_guard.py` (15), `test_providers.py` (14, provider selection, adapters and quota classification with mocks), `test_url_parser.py` (15), `test_security.py` (15), `test_content_endpoints.py` (14), `test_rules_recall.py` (5), `test_rules_generalisation.py` (2).

### 9.3 QA (`qa/`)

```
benchmark/   dataset_v1.jsonl (161), dataset_v1_1_dev.jsonl (74), dataset_v1_1_holdout.jsonl (46),
             dataset_v1_2_holdout.jsonl (100), build_dataset*.py, cases_data*.py, validate_dataset.py,
             run_benchmark.py, reports/ (live-paced, live-run5, live-run6, ...)
security/    run_security.py (157 checks), scan_secrets.py, corpora/ (prompt injection, URLs, XSS), TEST_MATRIX.md, reports/
e2e/         Playwright: tests/ (a11y, journeys, live, privacy, xss specs), fixtures/ (mock API, files, selectors)
ACCESSIBILITY_CHECKLIST.md, README.md, REPORT.md
```

---

## 10. Testing and evaluation methodology, and every measured result

### 10.1 Methodology

- **Datasets are synthetic**, written by the QA process, with gold labels (suspicious, legitimate, ambiguous), evidence spans (validated so offsets equal quotes), reserved TLDs only (no real domains), and English plus Indian-language cases.
- **Positive prediction** = verdict `suspicious` or `high_risk`. **Ambiguous cases are excluded** from precision, recall and FPR (they are reported separately as "handled cautiously"). Precision = TP/(TP+FP); recall = TP/(TP+FN); FPR = FP/(FP+TN).
- **Roles of sets.** A set the rules were tuned on is "tuned"; one never used for tuning is "unseen" or "holdout". Every extra measurement of a holdout erodes its value as an unbiased estimate, which `qa/REPORT.md` tracks explicitly.
- **Live runs** are sequential with a 3 s gap per case because the API key's quota is hit by bursts; degraded cases are counted as the system actually answered them (rules only for that case).
- **Other test layers:** a security suite (`run_security.py`, 157 checks: contract, validation, URL parser cases, XSS, image abuse, email abuse, CORS, headers, SSRF canary, prompt injection, rate limit), a secret scanner, Playwright E2E in mock and live modes, axe-core, backend `pytest` and frontend Vitest.

### 10.2 Datasets

| Dataset | Cases | Composition |
|---|---|---|
| v1.0 | 161 | 100 suspicious (10 each across 10 scam types), 41 legitimate, 20 ambiguous; English only; 121 `dev` and 40 `test` |
| v1.1 dev | 74 | 41 suspicious, 24 legitimate, 9 ambiguous; shareable for tuning |
| v1.1 holdout | 46 | 24 suspicious, 16 legitimate, 6 ambiguous; must not be copied into `backend/` or discussed case by case |
| v1.1 overall | 120 | 30 non-English (Hindi, Hinglish, Telugu, Tamil); 40 hard legitimate messages; Telugu only in the holdout |
| v1.2 holdout | 100 | 55 suspicious, 35 legitimate, 10 ambiguous; 20 non-English (hi, hi-Latn, te, ta, bn, mr); polite low-pressure OTP, login, fee and app-install asks and hard legitimate lookalikes; no overlap with v1.0/v1.1 texts |

All are small and synthetic: not a real-world accuracy claim.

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

- **Security suite (157 checks):** Run 1 rules only 152 PASS / 4 FAIL / 1 SKIP; Run 3 155 PASS / 1 FAIL (a Spanish injection case outside supported languages; the injected canary never leaked); **Run 4 live 156 PASS / 0 FAIL / 0 WARN / 1 SKIP** (the rate-limit burst was not run in that pass; it last passed in Run 1, 2 of 2). SSRF canary: 0 connections received (conclusive only for a local backend).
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

The repository has 167 top-level backend test functions in 10 files and 29 Vitest test cases in 5 files (counted from source). `qa/REPORT.md` lists backend `pytest` and frontend `vitest` as not run by QA (owned by the build sessions), and this document's author did not run them, so **no pass or fail figure is claimed**. The backend LLM-guard suite (`test_llm_guard.py`) mocks Gemini and covers: confidence caps (model confidence never raises overall confidence; degraded call caps at medium; short single-line input is not high; rule-backed complete input can reach high), the LLM-only false-positive guard (moderate model findings on a legitimate message stay at most `some_concerns`, score at most 35; negated or warning-sentence critical asks are dropped; grounded critical asks reach `suspicious`; related-category corroboration counts fully; LLM-only total never exceeds the cap and is never negative), and the critical-ask floor for OTP, payment-method and install asks. `test_providers.py` covers provider selection, the Gemini and OpenAI adapters and quota classification, with the providers mocked: the **OpenAI path has never been called live**.

### 10.7 Browser and accessibility tests

- **Mock mode (Run 1):** journeys 12/12 on desktop; XSS 10/10; combined journeys + a11y + privacy on desktop and Pixel 7: 54 passed, 2 failed (a soft check that the landing `<h1>` took focus on first load). axe-core: 0 violations on `/`, `/investigate`, `/coach`, `/scenes`, `/privacy`, `/about`, `/accessibility`, `/lab`, `/radar` and the report with the evidence panel open. Other checks that passed: single `<h1>`, landmarks, no unnamed controls, reduced motion, 320 px reflow, 24 px targets, no analytics or third-party requests, nothing stored in URL, storage or console.
- **Live mode (Run 4):** journeys + privacy + XSS + a real-screenshot test: 24 passed, 0 failed, 1 skipped. The screenshot test returned `ocr_gemini_vision`, 179 OCR characters, `high_risk`, about 3.9 s.
- **The UI has been redesigned since these runs.** No later browser, axe or E2E run is logged, so these results are not evidence for the current UI until re-run.

### 10.8 Not run

Live OCR beyond one synthetic screenshot; image-borne and email-borne injection live; `pip-audit` and `npm audit`; secret scan of Render and Vercel logs; deployed-site CORS and preflight check; manual screen-reader, keyboard and zoom checks (0 of 29 checklist items ticked); Safari and Firefox; live-mode a11y and mobile E2E; browser and axe re-run after the redesign; Safe Browsing against the real API; v1.1 dev, v1.0 dev and the prompt-injection group live after the rebalance (Run 6b); any live OpenAI call or benchmark.

---

## 11. Configuration, run and deployment

### 11.1 Environment variables (names only; never commit values)

**Backend** (`backend/.env`; template `backend/.env.example`; typed in `core/config.py`):

| Group | Variables |
|---|---|
| General | `APP_ENV`, `APP_VERSION`, `LOG_LEVEL` |
| AI provider selection | `LLM_PROVIDER` (`gemini`, `openai`, `none`; empty infers Gemini when its key and model are set), `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_OUTPUT_TOKENS` (provider-neutral; unset falls back to the `GEMINI_*` values; effective output-token default 1500 for Gemini, 4096 for OpenAI), `LLM_CONCURRENCY` (4) |
| Gemini (secret in bold) | **`GEMINI_API_KEY`**, `GEMINI_MODEL` (empty by default; the live runs here used `gemini-3.1-flash-lite`), `GEMINI_TIMEOUT_SECONDS` (20), `GEMINI_MAX_RETRIES` (1), `GEMINI_MAX_OUTPUT_TOKENS` (1500) |
| OpenAI (secret in bold) | **`OPENAI_API_KEY`**, `OPENAI_MODEL` (no default; required for the `openai` provider). Mock-tested only. |
| Threat intel | `THREAT_INTEL_PROVIDER` (`none` or `google_safe_browsing`), **`GOOGLE_SAFE_BROWSING_API_KEY`**, `INTEL_TIMEOUT_SECONDS` (4), `INTEL_CACHE_TTL_SECONDS` (600) |
| HTTP boundary | `FRONTEND_ORIGINS`, `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE` (20), `MAX_TEXT_CHARS` (20000), `MAX_URL_CHARS` (2048), `MAX_UPLOAD_BYTES` (8 MB), `MAX_EMAIL_BYTES` (512 KB), `MAX_IMAGE_PIXELS` (25 million), `MAX_IMAGE_SIDE` (8000) |
| Reserved | `DATABASE_URL` (unused) |

Only some appear in `.env.example` and `render.yaml`; the rest use the defaults shown. **Frontend** (public only): `VITE_API_BASE_URL` (default `http://localhost:8000`), `VITE_USE_MOCKS` (`true` serves fixtures; development only). The scoring constants (weights, caps, floor) are in code (`rules/scoring.py`), not environment.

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

QA (see `qa/README.md`): `python qa/benchmark/run_benchmark.py --base-url http://localhost:8000 --split test` (use `--no-ids` for holdout sets), `python qa/security/run_security.py --base-url http://localhost:8000`, `python qa/security/scan_secrets.py`, and in `qa/e2e`: `npm run test:mock` (frontend on :5173) or `npm run test:live`. When benchmarking, start the backend with `RATE_LIMIT_PER_MINUTE=10000` or the 20/min limit will throttle the run.

### 11.3 Deployment (`docs/DEPLOYMENT.md`)

Browser to **Vercel** (static Vite build, root `frontend`, `VITE_API_BASE_URL` = the Render URL, SPA rewrite and security headers in `vercel.json`) to **Render** (FastAPI, root `backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health/ready`, Python 3.12.5) to the AI provider chosen by `LLM_PROVIDER` (Gemini or OpenAI; `/api/v1/meta` shows `features.llm_provider` once its key and model are set). The deployment guide itself warns that the OpenAI path is covered only by mocked tests, so run a smoke analysis and the benchmark before relying on it. Deploy Render first, then set `FRONTEND_ORIGINS` to the exact Vercel origin (no wildcards; unlisted preview URLs are rejected by design) and redeploy. Secrets go only into Render. Free-plan caveats: the service sleeps when idle (first request can take about a minute) and the rate limiter is per instance. The post-deploy checklist covers deep-link refresh, matching engine mode, CORS, log hygiene, and re-running the benchmark and security suites. This document does not claim a deployment exists.

---

## 12. What is live, mocked or not built

| Area | Status |
|---|---|
| Rule engine (text, URL, email parsing, scoring, Scam DNA) | **Live**, deterministic, always on |
| AI contextual analysis and OCR, Gemini adapter | **Live when configured** (key + `GEMINI_MODEL`); measured on synthetic data with a quota-limited key (the free-tier quota ran out during Run 6). Off in `degraded_demo` |
| AI contextual analysis and OCR, OpenAI adapter | **Implemented, mock-tested only.** No live OpenAI call and no benchmark has been made; detection quality, latency and cost are unknown |
| Provider-neutral interface, `LLM_PROVIDER`, `features.llm_provider` in `/meta` | **Live** in code and unit-tested with mocks |
| LLM false-positive guard (dampening, cap, floor, warning-sentence drop, server confidence) | **Live** in code; measured in Runs 5 and 6 |
| Reputation lookup (Safe Browsing) | **Implemented, unverified against the real API, off by default**, never measured |
| Safety Coach, Family Relay | **Live**, deterministic; Coach English only; Relay English and Hindi authored |
| ScamScene, Awareness Lab, Scam Radar | **Static content** bundled in the browser; backend copies exist and differ; UI does not call them |
| Mock mode (`VITE_USE_MOCKS=true`) | **Mocked** API fixtures for development and E2E only |
| Deployment on Vercel and Render | **Documented**; not claimed live here |
| User accounts, history, saved reports, export | **Not built** (by design) |
| Database or persistence of any kind | **Not built** (by design; `DATABASE_URL` reserved) |
| Fetching or sandboxing linked pages | **Not built** (by design; links are never opened) |
| Email authentication checks (SPF, DKIM, DMARC) | **Not built** |
| Non-English UI, Coach or ScamScene content | **Not built** (Relay has English and Hindi) |
| Regional resources outside India | **Not built** |
| Real-world accuracy measurement | **Not measured**; only small synthetic benchmarks |
| Manual accessibility audit, dependency audits, post-redesign browser tests | **Not run** |

---

## 13. Known limitations, risks, open issues and discrepancies

### 13.1 Detection quality and risk

- **Synthetic, small samples.** Every number is from synthetic cases; per-set intervals are wide, one case moves metrics by 2 to 10 points, and holdouts lose their value each time they are measured.
- **Trade-off between recall and false positives is real.** Dampening reduced model-driven false positives and over-confidence but cost recall on unseen sets (Run 5); the later rebalancing improved it on a fresh set (Run 6) but only one result is written up, with 9 of 100 cases running without AI.
- **Residual false positives.** Run 6 flagged 3 of 35 legitimate messages; Run 5 flagged 3 of 81. Legitimate bank, OTP, delivery and refund notices that contain "urgent", "verify" or "never share" remain the main risk.
- **Weights and bands are development values**, tuned on dev sets, not calibrated on real traffic. The `rules_version` string (`rules-2026.12.1`) was not bumped when behaviour changed, so reports cannot be attributed to a rules revision by that string alone.
- **Language.** Rules cover English, Hinglish, Devanagari Hindi and some Tamil and Telugu terms; Spanish and others are mostly missed by rules. The scam-type lexicon is English-centred. The model reads other languages, but non-English samples are tiny (v1.2: 20 cases).
- **Prompt injection** resistance with the AI provider is probabilistic. Image-borne and email-borne injection were not run live, and the live injection group was last measured before the latest rebalance (Run 5; not re-run in Run 6 because the provider ran out of quota).
- **Model dependence.** Quality and latency depend on the model and the key's quota. The first model tried was unusable; the second hits quota in bursts and its free-tier quota was exhausted during Run 6, which left two dev sets unmeasurable live; p95 latency in Run 6 was about 19 s.
- **OpenAI is unproven.** The adapter has only mock tests. Strict structured output, image OCR and quota or refusal handling have not been exercised against the real API, and no OpenAI benchmark exists; do not assume results transfer from Gemini.
- **AI provider cost and privacy.** In live mode the (normalised) submitted text, or OCR text, is sent to the selected provider's API (Google or OpenAI). The Privacy page says content is analysed and discarded; it does not say a third-party AI receives it, which an operator should consider when deploying.
- **URLs are never opened**, so redirects, page content and certificate state are unknown. The registered-domain logic is a heuristic without a public-suffix list.
- **Email** authentication is not checked; a spoofed From address cannot be detected. **OCR** depends on the AI provider and may mis-transcribe.
- **Reputation lookup** has never been exercised against the real service; Safe Browsing is documented for non-commercial use; "no match" is not safety.

### 13.2 Product and UX

- **Ephemeral by design:** refreshing the report loses it; ScamScene progress is not saved.
- **Safety Coach** resources are India-only and the UI hard-codes region `IN`. Contact details change; each carries a `last_verified_at` date.
- **Family Relay** masking is regex-based and can over-mask or miss formats; only English and Hindi are authored.
- **Link-only analysis** never uses Gemini because the UI does not send `context_text`.
- **Free-hosting behaviour:** cold starts of about a minute; per-instance in-memory rate limit.

### 13.3 Testing and process risk

- **No post-redesign browser, axe or E2E evidence.** The UI changed after those runs.
- **Manual accessibility audit not done** (0 of 29 items ticked). WCAG 2.2 AA is an aim.
- **Unit-test results not recorded** by QA; dependency audits not run; Safari and Firefox not tested.
- **Run 6 is partial.** `qa/REPORT.md` now records it, but v1.1 dev and v1.0 dev were not measured live and the live injection group was not re-run (quota exhausted); the planned Run 6b has not happened. Whether the dev sets regressed after the rebalance is unknown.

### 13.4 Discrepancies between docs and code

Found while writing this document. None were changed; the code is what this document describes.

1. **README status notes** were stale (Run 4 figures only). They have since been updated to the Run 4, 5 and 6 progression and the provider-neutral AI layer; no discrepancy remains.
2. **`qa/REPORT.md` v1.2 entry** said "NOT yet measured". It now records the partial Run 6; no discrepancy remains. One wording difference: the QA session reports the Run 6 outage as a verified 429 `RESOURCE_EXHAUSTED`, while the report text labels the errors `unavailable` (consistent with the older error classification before 429s were always classed `quota`).
3. **Scenario "mirror" claim is false.** `API_CONTRACT.md` says frontend scenario data is "mirrored from" the backend. The two editions differ: the frontend has 5, 4 and 4 clues for the job, account and delivery cases against 9, 9 and 8 in the backend; 3 hints against 2; different evidence-card type names (for example `message`, `payment_request` against `sms`, `conversation`, `website_snapshot`); a clue `title` field only the frontend has; and some different choices (for example the backend's "Read the OTP to the caller" and "Call the number on the back of your card"). The UI uses only the frontend copy and never calls `/scenarios*`.
4. **Radar copies diverge too.** The frontend bundles six pattern cards; the backend serves eight (adding one-time-code theft and the new-number/boss message).
5. **`/health/ready` shape.** The contract shows `checks:{config:bool}`; the code returns `checks:{config, content}` and `status:"degraded"` when bundled content fails to load.
6. **Error codes.** The contract lists `PROVIDER_UNAVAILABLE` and `TIMEOUT`; the backend never raises them (provider failures degrade the result; the frontend makes its own `TIMEOUT`). Over-long strings return `INPUT_TOO_LARGE` 413 rather than the contract's "422 mapped to `INVALID_INPUT`".
7. **Unused request fields.** `POST /analyze/text` accepts `language` but ignores it; the UI never sends `context_text`.
8. **Language list.** `/meta.languages` returns only `en` and `hi`, but the Relay dropdown offers six; the other four return English with a "has not been reviewed" note.
9. **Config documentation.** `DEPLOYMENT.md` and `.env.example` now cover `LLM_PROVIDER`, `OPENAI_API_KEY` and `OPENAI_MODEL`, but still list only a subset of the variables the code supports (for example the provider-neutral `LLM_TIMEOUT_SECONDS`, `LLM_MAX_RETRIES`, `LLM_MAX_OUTPUT_TOKENS` and several size tunables).
10. **Landing heading focus.** The Run 1 finding that the landing `<h1>` took focus on first load looks fixed in `AppShell.tsx` (focus moves only on in-app route changes); no later QA run confirms it.
11. **QA numbers vs current UI.** Recorded axe and E2E results predate the redesign.
12. **Scoring file header.** `rules/scoring.py` still describes its weights as "initial development values: calibrate against the benchmark", consistent with 13.1 but easy to read as stale.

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
| **Request id** | The `req_...` identifier on every API response and error, shown as "Reference" in the UI. |
