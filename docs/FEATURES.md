# SCAMTRACE feature guide

*Don't just detect scams. Outsmart them.*

This guide describes what SCAMTRACE does, how each feature is used, how it works inside, and where it stops. It was written by reading the code in `frontend/src`, `backend/app` and `qa/`, plus `docs/API_CONTRACT.md`, `docs/DEPLOYMENT.md` and `qa/REPORT.md`. Where the code and the docs disagree, the code is described and the difference is listed in [section 11](#11-discrepancies-between-docs-and-code). Measured numbers come only from `qa/REPORT.md`.

## Contents

1. [Product overview](#1-product-overview)
2. [Pages and features](#2-pages-and-features)
3. [Design system and accessibility](#3-design-system-and-accessibility)
4. [Detection engine](#4-detection-engine)
5. [API](#5-api)
6. [Security and privacy controls](#6-security-and-privacy-controls)
7. [Code structure](#7-code-structure)
8. [Testing and measured results](#8-testing-and-measured-results)
9. [Configuration, local run, deployment](#9-configuration-local-run-deployment)
10. [Limitations, and what is live, mocked or unmeasured](#10-limitations-and-what-is-live-mocked-or-unmeasured)
11. [Discrepancies between docs and code](#11-discrepancies-between-docs-and-code)

---

## 1. Product overview

SCAMTRACE is a scam-investigation and scam-training web app built for the PromptWars x Sphoorthy hackathon. A person pastes something suspicious (a message, link, email or screenshot) and gets an evidence-backed report: a verdict, the exact words behind each warning sign, the likely attack sequence, and what to do next. The same app also teaches: fictional case files, a quick quiz, a plan for "I already clicked", and a privacy-masked warning to share with family.

**Audience.** Ordinary people who receive a suspicious SMS, WhatsApp message, email, link or job/offer, and people who want to practise spotting scams. The content is India-leaning (KYC, UPI, OTP, 1930 helpline, Hindi/Hinglish patterns) but the product is not India-only.

**Principles (each is visible in the code):**

| Principle | Where it shows up |
|---|---|
| **Evidence before conclusions** | Every finding that quotes text carries offsets. The backend drops any quote it cannot find in the analysed text (`services/evidence_validator.py`, `analysis_orchestrator._finalize`). The frontend highlights only spans whose offsets reproduce the quote (`lib/text.ts: validSpans`). |
| **Risk is not confidence** | The report shows an *indicator score* (0-100, how many/serious warning signs) separately from *confidence* (low/medium/high, how complete and corroborated the evidence is). The score carries a fixed disclaimer: "not a probability". |
| **Privacy by default** | No database, no accounts, no analytics, nothing stored or logged from submissions, no content in URLs or browser storage. Links are never fetched. |
| **Honest provenance** | The engine mode (`live` or `degraded_demo`), whether AI was used, the rules version, how text was read (OCR, email parse), the reputation lookup status and a list of limitations are shown in every report. Practice content is labelled fictional; Scam Radar is labelled "curated training examples", not statistics. |
| **No false reassurance** | "No strong indicators" never means safe. No-match reputation results and HTTPS never reduce the score. Nothing ever subtracts from the score. |

---

## 2. Pages and features

### 2.0 Navigation and routes

Defined in `frontend/src/app/App.tsx`. All routes sit inside `AppShell` (header, `<main id="main">`, footer). Every route except Home is code-split with `React.lazy`; while a chunk loads, a skeleton with `role="status"` fills the content area (header and footer stay put).

| Route | Page | Source |
|---|---|---|
| `/` | Home | `pages/HomePage.tsx` |
| `/investigate` | Investigate form | `pages/InvestigatePage.tsx`, `features/analysis/InvestigationForm.tsx` |
| `/report` | Investigation report | `pages/ReportPage.tsx` |
| `/scenes` | ScamScene case list | `pages/ScenePages.tsx` |
| `/scenes/:id` | One ScamScene case | `ScenePages.tsx`, `features/scam-scene/ScenePlayer.tsx` |
| `/coach` | Safety Coach | `pages/LearnPages.tsx`, `features/safety-coach/SafetyCoach.tsx` |
| `/lab` | Awareness Lab | `LearnPages.tsx` |
| `/radar` | Scam Radar | `LearnPages.tsx` |
| `/about`, `/privacy`, `/accessibility` | Static pages | `pages/StaticPages.tsx` |
| `*` | 404 | `StaticPages.tsx` |

**Shell behaviour (`components/layout/AppShell.tsx`).**
- Primary nav: Investigate, ScamScene, Safety Coach, Awareness Lab, Scam Radar. Footer links: About & method, Privacy, Accessibility. The footer repeats "indicators and guidance, not certainty".
- A "Skip to main content" link is the first tab stop.
- On *in-app* route changes the page scrolls to the top and focus moves to the page `<h1>` (`tabindex=-1`). On the very first load this is deliberately skipped so the skip link and nav stay first in tab order (the comparison is by path, so it is React StrictMode-safe).
- The header gains a shadow after 6 px of scroll; a "Back to top" button appears after 700 px (smooth scroll). Scroll listeners are passive.

### 2.1 Home (`/`)

*What it is for:* explain the product in ten seconds and send people to either "I have something" or "I want to practise".

Sections, in order:
1. **Hero.** Headline "Would you recognise a scam before it's too late?", lead paragraph with the tagline, two CTAs: **I have something suspicious** (to `/investigate`) and **I want to test my skills** (to `/scenes`). Trust row: "No account needed", "What you submit is not stored", "Links are never opened".
2. **Phone-message mock.** A decorative (`aria-hidden`) phone showing a fictional "NORTHFIELD BANK" KYC SMS with highlighted phrases and three chips: Threat, Lookalike link, Asks for code. The address uses the reserved `.example` TLD.
3. **"A taste of the investigation"** card: the sample quote, a one-line description of what SCAMTRACE would flag, and a button into the `account-suspension-alert` case.
4. **"How it helps"** four pillars: Detect, Explain, Protect, Educate.
5. **"Your investigation, step by step"**: four numbered cards (Bring it in, Inspect the evidence, Trace the playbook, Act safely), each revealed on scroll.
6. **"Honest by design"** trust card: indicator-not-probability, finding nothing is not proof of safety, links never opened and content not kept, practice cases are fictional. Links to About and Privacy.

Limits: static content only; it makes no API calls.

### 2.2 Investigate (`/investigate`)

*What it is for:* collect one thing to analyse, in one of four input modes, and send it to the backend only when the user presses **Analyse**.

**How to use (step by step)**
1. Open **Investigate**. The page says "Nothing is sent until you do."
2. Pick a tab: **Message**, **Link**, **Email**, **Screenshot**. Tabs are an ARIA tablist: Left/Right arrows, Home and End move between them; only the active tab is in the tab order.
3. Add the content (see the table).
4. Read the privacy notice under the input (always visible, linked to `aria-describedby`).
5. Press **Analyse**. A four-step progress list appears ("Checked your input", "Sending securely", "Analysing", "Building report") and a polite live region says "Analysing. This can take a few seconds."
6. On success the app navigates to `/report`.
7. **Cancel** aborts the in-flight request. **Clear** empties every field and drops any result from memory. After a *retryable* failure a **Try again** button appears.

| Mode | Input | Client-side checks (`lib/validators.ts`) | What is sent |
|---|---|---|---|
| Message | Text box with live count "N of 20,000 characters" | not empty; code-point length within the limit; no NUL | `POST /analyze/text` `{text, language: undefined}` |
| Link | Single-line field, `placeholder="https://"` | not empty; max length; no whitespace; must start `http://` or `https://`; no username/password | `POST /analyze/url` `{url}` |
| Email | Text box for the raw email (headers help), plus an optional `.eml`/`.txt` file input that is read **in the browser** into the box | same as text; file larger than 4 x the text limit is refused with "paste the email text instead" | `POST /analyze/email` `{raw}` (JSON, not multipart) |
| Screenshot | Drag-and-drop zone or "Choose image" | file chosen; type in the server's `image_types`; not empty; not over the size limit | `POST /analyze/image` multipart field `file` |

Limits are read from `GET /api/v1/meta` (`hooks/useMeta.ts`) and fall back to defaults in `lib/config.ts` (20,000 characters, 8 MB, 2,048 URL characters, PNG/JPEG/WebP). Client checks are convenience only; the backend repeats all validation.

**State machine** (`features/analysis/InvestigationContext.tsx`)

```
idle -> submitting -> processing -> completed   (result.status == "completed")
                                 -> partial     (status partial or inconclusive)
                                 -> failed      (ApiError)
                                 -> cancelled   (user abort)
```
(`validating` exists in the `Phase` type but is not entered; validation happens before `submit`.) A second Analyse click while a request is in flight is ignored (`inFlight` ref). The result lives only in React state (a context provider above the router): never in `localStorage`, `sessionStorage`, IndexedDB or the URL. Reloading the page loses it.

**Requests** (`lib/api-client.ts`): 45-second timeout, `credentials: 'omit'`, `referrerPolicy: 'no-referrer'`, response validated with zod schemas (`types/api.ts`). A response that fails validation becomes `BAD_RESPONSE` (retryable). Network failure becomes `NETWORK`; the 45 s timer becomes `TIMEOUT`; a user abort becomes `CANCELLED`.

**Errors.** `lib/errors.ts` maps each backend code to a fixed friendly message (e.g. `INVALID_URL`: "That does not look like a valid web address starting with http:// or https://."). The notice shows the request ID as "Reference: req_..." when present. Field errors appear in a `role="alert"` paragraph with `aria-invalid` on the field.

**Banners.** If `/meta` says `degraded_demo` the form shows "Demo mode: the service is running without live AI." If `/meta` cannot be reached it says so and points to ScamScene, which works offline.

**Side panel.** "For the best result" tips and "We never open links".

Limits: one input at a time; the UI never sends `context_text` with a link even though the API supports it; the Message tab never sends a `language` (the backend ignores it anyway).

### 2.3 Report (`/report`)

*What it is for:* present one analysis. Without a result in memory it shows "No investigation open: Reports are never stored" and a button to start one.

Top to bottom:

1. **Banners.** In `degraded_demo` mode: "Demo / rules-only mode: no live AI was used" (or "Partial analysis" if AI was used but mode is degraded). For `status == partial`: "This is a partial result... see the limitations below."
2. **Verdict panel.**
   - **Risk gauge** (`components/ui/RiskGauge.tsx`): a semicircular SVG dial for 0-100 with a teal-violet-amber-red gradient arc and tick marks at 0/25/50/75/100. The SVG has `role="img"` and an `aria-label` ("Indicator score N out of 100" or "No score available"). Inconclusive results show "n/a" and no arc.
   - **Score disclaimer** under the gauge, taken from `score_disclaimer` in the response: "This is an indicator score from 0 to 100 based on the signals we found. It is not a probability that this is a scam, and a low score does not prove it is safe."
   - **Risk badge** (`Badges.tsx`): text + icon + colour, never colour alone. Labels: High risk, Suspicious, Some concerns, No strong indicators detected, Inconclusive.
   - **Confidence meter**: three small bars plus the words "Confidence: Low/Medium/High". The bars are decorative; the text carries the meaning.
   - **Summary** sentence (generated by `services/report_text.py`), an "Indicator score N / 100" stat with a tooltip, and "Looks most like: <scam type>".
   - For `no_strong_indicators`, an extra notice: "This does not prove the sender or link is legitimate."
   - **How to read this report** opens a modal drawer explaining score, confidence, highlights and "no strong indicators".
3. **Jump links** to Next steps, Decoder Lens, Scam DNA, Sources, Safety plan, Share.
4. **What to do now**: the recommended actions (see 2.6), as an ordered list.
5. Notices if the text was truncated or could not be read completely.
6. **Scam Decoder Lens** (2.4) and **Scam DNA** (2.5).
7. **Link details** (only when `url_assessment` exists): display URL (query shown as `?[hidden]`), ASCII host, structural flags (IP address, International characters, Link shortener) and the raw indicator codes, plus "We analysed the address only. We never opened it. HTTPS does not mean a site is trustworthy."
8. **Sources and limits**: reputation-lookup status in words ("not used", "checked, no match (this does not mean safe)", "match found", "unavailable", "timed out", "error"), the provider disclosure if any, the `limitations` list, and a "Technical details" accordion (engine mode, AI used yes/no, rules version, how text was read, engine notes).
9. **Did you already click or reply?** A button that reveals the Safety Coach in place (2.7).
10. **Family Safety Relay** (2.8).
11. **Investigate something else** and **Clear this investigation** (drops the result from memory, shows a toast, returns to `/investigate`).

### 2.4 Scam Decoder Lens

*What it is for:* show the exact words behind each finding, in the original text, so the user can judge for themselves.

**How to use**
1. In the report, read the submitted text with highlighted phrases. Each highlight is a button with a small number badge.
2. Click (or Tab to and press Enter on) a highlight, or choose a finding from the "All findings (N)" list. Previous/Next finding buttons step through them with wrap-around.
3. The detail panel (an `aria-live="polite"` region) shows: category, severity, confidence, source, the evidence quote (plus "Part of the link: host" for link findings), **Why it matters**, and **Safer step**.
4. The "Highlight evidence in the text" switch turns highlighting off; findings remain in the list.

**How it works.** The text is rendered as plain React text (no HTML injection). `lib/text.ts` works in Unicode **code points** (the API's offsets are code-point indices, not UTF-16 units) and `validSpans` keeps only spans whose slice equals the quote. Overlapping spans are split into segments. Findings without a verifiable span (for example link-structure checks, or a quote that appears more than once so offsets are null) are counted in a note "N findings could not be highlighted" and still listed. On screens up to 1000 px wide, selecting a finding scrolls the detail panel into view.

Limits: only the first finding covering a segment is shown for overlaps; the text area is `lang="und"`.

### 2.5 Scam DNA timeline

*What it is for:* show the likely sequence of the attack, built only from evidence.

The report renders an ordered list of stages: **Lure, Trust-building, Pressure, Requested action, Potential impact**. Each card has a title, a description, a tag ("Supported by evidence" or "Inferred, not confirmed") and "Based on: <finding titles>". With no stages it says "Not enough evidence to reconstruct an attack sequence". The list is the accessible text form (the component comment notes it also works as the alternative to any future graph).

How the backend builds it is in 4.9. Limits: stages are derived from finding categories, so a missing stage means "no evidence found", not "this stage did not happen". The Potential impact stage is always marked inferred.

### 2.6 Recommended actions

Built by `services/report_text.py: build_actions`. Up to three category-specific actions (for example "Do not share any code or PIN" for a code request, "Do not pay the fee" for an upfront payment), sorted `now` before `next`, then always "Verify through an official channel". Unless the verdict is `no_strong_indicators` it also appends "Already clicked, replied or paid? Use the Safety Coach..." and "Report it" (later). Each finding additionally carries its own `recommended_action`, shown in the Decoder Lens as "Safer step".

### 2.7 Safety Coach (`/coach` and inside the report)

*What it is for:* give a short, prioritised plan to someone who already acted.

**How to use**
1. Open **Safety Coach** (or press "Get a safety plan" in a report).
2. Read the warning "Never type an OTP, password or card number here."
3. Choose the closest of nine situations (radio group).
4. Read the plan: **Do this first** (highlighted), "This is not your fault", **Next steps**, **What not to do**, **Keep as evidence**, **Official help**, and a disclaimer. Focus moves to the plan when it loads.

**The nine situations** (`Situation` enum; labels in `frontend/src/data/coach.ts`):

| Value | Label shown |
|---|---|
| `received_only` | I only received it and did not click |
| `clicked_nothing_entered` | I clicked a link but entered nothing |
| `entered_password` | I entered a password or login details |
| `shared_otp` | I shared an OTP or verification code |
| `shared_bank_card_upi` | I shared bank, card or UPI details |
| `paid_money` | I sent money |
| `installed_app_remote_access` | I installed an app or gave remote access |
| `shared_identity_info` | I shared identity documents or personal details |
| `unsure` | I'm not sure what happened |

**How plans are chosen.** There is no AI and no scoring. The user's choice is the key. The frontend calls `POST /api/v1/coach/plan` with `{situation, region: "IN", language: "en"}`; `services/safety_advisor.py` looks the situation up in `backend/app/data/coach/situations.json` (4 steps for the first two situations, 5 for the other seven) and returns its `urgent_first`, `steps`, `do_not`, `preserve_evidence`, plus the shared disclaimer. For region `IN` it adds the entries from `backend/app/data/regional_resources/resources.json` whose `applies_to` contains the situation. Three resources exist: the National Cyber Crime Reporting Portal, the 1930 helpline (shown only for money/credential/device situations) and Chakshu/Sanchar Saathi (shown for `received_only`, `clicked_nothing_entered`, `unsure`). Each carries a `source_url` and `last_verified_at` (2026-12-06) and these are displayed.

**Offline behaviour.** If the request fails, `offlinePlan()` in `frontend/src/data/coach.ts` returns built-in general guidance with no hotlines and a notice "You appear to be offline from our service."

Limits: English only (`language` is always `en`); the region is hard-coded to `IN` in the UI, so non-Indian users see Indian resources; plans are general guidance, not legal or financial advice, and recovery cannot be promised. The report's `primary_category` is not used to pre-select a situation.

### 2.8 Family Safety Relay

*What it is for:* produce a short warning the user can send to relatives with personal data removed.

**How to use**
1. In the report, find **Family Safety Relay**.
2. Pick a language from the dropdown (English, Hindi, Telugu, Tamil, Bengali, Marathi are listed).
3. Edit the preview text if you wish.
4. Press **Share** (Web Share API where available), **Copy** (clipboard) or **Download** (`scam-warning.txt`). Each reports its outcome through a toast and a screen-reader status. Nothing is sent automatically.

**How it works.** The frontend first builds a local English draft from the top three `secondary_categories` ("It shows signs of: ...") and masks it (`lib/privacy.ts`). It then calls `POST /api/v1/family/summary` and replaces the preview with the masked reply. The backend (`services/share_summary.py`) masks, in order: links, emails, UPI-style IDs (`name@bank`), phone-like numbers, PAN-format IDs, 12-digit IDs (Aadhaar-like), 9-18 digit account numbers, and any 4-8 digit run (codes). It then assembles a title, the masked summary (English only), up to four fixed "tactic" lines for the findings' categories, "Never share an OTP, PIN or password" and a safest-next-step line.

**Languages.** Only **English and Hindi** have authored text (`SUPPORTED`). For any other language the backend returns English plus a `translation_note` ("This language has not been reviewed yet..."), which the UI shows. For Hindi the free-text summary is dropped and fixed translated tactic lines are used. If the API is unreachable the UI falls back to the local English draft and notes that translation is unavailable.

Limits: the relay text is built from category labels, not from the message; the masking is regex-based and can over-mask (any 4-8 digit run becomes `[code removed]`) or miss unusual formats, which is why the preview is editable and labelled "AI-generated safety summary. Check it reads correctly before sharing."

### 2.9 ScamScene (`/scenes`, `/scenes/:id`)

*What it is for:* train people on fictional case files without time pressure.

**How to use**
1. Open **ScamScene** and pick a case card (difficulty, minutes, clue count, briefing).
2. Read the **Briefing** and "What you will practise".
3. In **Evidence**, select highlighted phrases inside each evidence card. Each selection marks a clue as found, adds it to the **Evidence board** (title, category, quote, explanation) and updates "N of M clues found" (a `<progress>` element in a live region).
4. Optionally press **Show a hint** (hints reveal one at a time).
5. Under **What do you do?** choose one of four actions. You can decide at any time, even with no clues found.
6. An unsafe or partial choice shows immediate feedback ("Risky choice" / "Not the safest choice") with **Choose again**; it never blocks progress. A safe choice resolves the case and shows the **Debrief**: feedback, "How the scam worked" with a stage timeline, "Clues you did not inspect", "Safest actions" and a takeaway.
7. **Replay this case** resets all state; **Next case** links onward (or "All cases" after the last).

**The three cases** (`frontend/src/data/scenarios/*.json`, validated with zod at load, listed in this order):

| Case (id) | Category | Difficulty | Minutes | Bundled clues | Evidence cards (types) | Choices (classification) |
|---|---|---|---|---|---|---|
| The Upfront Job Fee (`upfront-job-fee`) | fake job offer | beginner | 5 | 5 | message, profile, offer, website | pay (unsafe), ask for explanation (partial), verify independently (safe), report and block (safe) |
| The Account Suspension Alert (`account-suspension-alert`) | banking KYC | intermediate | 6 | 4 | message, website, email header, offer | tap link (unsafe), call the number in the message (unsafe), open official app (safe), report (safe) |
| The Delivery Fee Trap (`delivery-fee-trap`) | fake delivery | beginner | 4 | 4 | message, payment request, message, offer | pay the small fee (unsafe), reply STOP (partial), check official tracking (safe), report (safe) |

All three have three hints in the frontend copy. Each shows a `fictional_disclaimer` and "no time limit".

**How it works.** `sceneState.ts` is a small reducer (`inspect`, `hint`, `choose`, `retry`, `reset`). `splitContent` finds each clue's excerpt in the card text with `indexOf` and renders it as a button; overlapping clues are skipped inline but still appear on the board once found. Focus moves to the Debrief heading when the case resolves. The stepper shows Briefing, Inspect evidence, Decide, Debrief.

**Offline.** The list page says "These cases are stored in your browser and work without a connection." The player **never calls the backend**: all state is local and nothing is stored. The backend's `/scenarios` endpoints exist but the UI does not use them (see section 11).

Limits: only three cases; English only; no score is kept; progress is lost on reload; the frontend bundled JSON is a different, smaller edition than the backend's (section 11).

### 2.10 Awareness Lab (`/lab`)

Five fictional one-line messages (`frontend/src/data/lab.ts`). For each, the user picks **Looks like a scam**, **Could be real, I would verify first** or **Looks fine**, and gets immediate feedback ("Good call" or "Worth a second look") with a reason. Two of the five are deliberately legitimate-looking (an OTP delivery notice with a warning, a bill-ready notice that points to the official app). A progress bar counts answered messages; when all are answered it says "You matched N of 5". **Restart** clears answers. Content is local; no timer; no scoring beyond that count.

### 2.11 Scam Radar (`/radar`)

Eight curated pattern cards (`frontend/src/data/patterns.ts` mirrors `backend/app/data/scam_patterns/patterns.json`): bank KYC / account block, job with a fee, delivery fee, digital arrest / fake official call, one-time-code theft, tech-support remote access, guaranteed-return investment, and the "new number" family or boss message. Each shows tactics as tags, a fictional example and a "Protect yourself" line. A banner states they are **curated training examples, not live reports or statistics**. The backend `GET /radar/patterns` serves the same list with that label, but the UI reads the bundled copy.

### 2.12 About, Privacy, Accessibility, 404

- **About & method:** three cards (Rule checks, AI context reading with "unsupported output dropped", Reputation services) and accordions: what the score means, limits, "Do you open my links? No."
- **Privacy:** no account; submissions analysed then discarded, kept out of URLs and logs; nothing stored in the browser; the reputation lookup, if enabled, may send the link (not the message) and each report says so; use **Clear this investigation**; never include passwords, card numbers or OTPs.
- **Accessibility:** commits to WCAG 2.2 AA, keyboard use, visible focus, text labels, reduced motion, no time limits, and states that automated checks do not prove perfect accessibility.
- **404:** "Page not found" with a Go home button.

---

## 3. Design system and accessibility

### 3.1 Tokens (`frontend/src/styles/tokens.css`)

A dark, gradient-based theme (`color-scheme: dark`). The file header states every text colour is checked for at least 4.5:1 against the darkest and lightest gradient stop it can sit on, on deliberately dark surfaces.

| Group | Tokens |
|---|---|
| Ink | `--c-ink #eef2fb`, `--c-ink-2 #c5cee4`, `--c-ink-3 #a3afcf` |
| Base darks | `--c-bg-0 #060914`, `--c-bg-1 #0b1020`, `--c-bg-2 #121a33`, `--c-surface #131b3a`, `--c-surface-2 #19234a` |
| Hues | indigo `#6366f1`, violet `#8b5cf6`, teal `#2dd4bf`, cyan `#22d3ee`, amber `#fbbf24`, orange `#f97316`, plus soft red/green/blue/violet/teal for status text |
| Semantic | accent = amber; focus `#7dd3fc`; danger, warn, ok, info; `--c-accent-ink #1b1103` for text on amber buttons |
| Gradients | `--g-page` (fixed radial indigo/violet/cyan field), `--g-aurora`, `--g-card`, `--g-card-hi`, `--g-border`, `--g-border-amber`, `--g-cta` (amber to orange), `--g-text` (teal, violet, amber, used for the headline accent), `--g-line` (timeline spine) |
| Shape and depth | radii 8/12/18/26 px and pill; elevations `--e-1`, `--e-2`, violet and amber glows |
| Spacing and type | spacing scale `--s-1`..`--s-8`; system font stack with Noto Sans fallbacks for Devanagari, Telugu, Tamil and Bengali; fluid `--t-h1` and `--t-h2` via `clamp()`; monospace for case stamps and step numbers |
| Motion | `--ease`, durations 120/220/420 ms |
| Layout | `--max 1180px` (1280 px at 1500 px and up), `--max-read 68ch`, `--header-h 68px` (116 px under 820 px, because the nav wraps), fluid gutter, z-index tokens |

The page background is a single fixed pseudo-element with static gradients: no blur and no animation.

### 3.2 Components and widgets (`components/ui`)

| Component | Behaviour |
|---|---|
| Cards (`.card`, `.card-hi`, `.card-interactive`) | Gradient fill and gradient border; "hi" variant for primary panels; interactive variant lifts on hover (disabled under reduced motion). |
| `Icon.tsx` | Inline SVG stroke icon set on a 24 px grid, `aria-hidden` by default, no icon font or network request. |
| `Tabs` (in `InvestigationForm`) | ARIA tablist with roving tabindex and arrow/Home/End keys. |
| `Drawer` | Native modal `<dialog>`: traps focus, closes on Esc and on backdrop click, restores focus. Used for "How to read this report". |
| `Tip` | Tooltip button; opens on hover, focus or click, Esc closes, content rendered only while open, `role="tooltip"` and `aria-describedby`. |
| `ToastProvider` / `useToast` | Polite live region (`role="status"`), at most three toasts, auto-dismiss after 6 s, each dismissible. |
| `Skeleton` | Placeholder bars (`aria-hidden`); the surrounding region has `role="status"`. |
| `Steps` | Ordered list with `aria-current="step"` and "(done)" for assistive tech; used for analysis progress and the case stepper. |
| `Accordion` | Native `<details>`: keyboard and screen-reader support built in. |
| `Switch` | Checkbox with `role="switch"`. |
| `Reveal` | Scroll-reveal using IntersectionObserver; transform only; does nothing under reduced motion or when IntersectionObserver is missing. |
| `PageHead`, `EmptyState`, `ErrorState`, `PrivacyNotice` | Page header (the single `<h1>`), empty/error panels (`role="alert"` for errors), privacy notice. |
| `<progress>` | Native element for clues found and Lab answers. |

### 3.3 Scrolling, motion, responsive behaviour

- `scroll-padding-top` and `scroll-margin-top` offset anchors by the sticky header height so jump links and focus never land under it.
- Smooth scrolling only inside `prefers-reduced-motion: no-preference`. Internal scroll areas (nav on small screens, the Lens text, textareas, drawer body) have thin custom scrollbars.
- Under `prefers-reduced-motion: reduce`: all animations and transitions are removed, `scroll-behavior` is auto, reveal transforms and hover/active lifts are off.
- `forced-colors: active` keeps card/button/choice borders and the focus ring visible.
- Breakpoints used in `global.css`: 480, 600, 700, 760, 820 (header wraps, taller header token), 920, 960 (Investigate becomes one column), 1000 (Lens becomes one column), and a wide rule at 1500.
- Touch targets: primary controls use a 44 px minimum height (buttons, nav links, choices); some small controls are 32 to 40 px. The QA report records a 24 px minimum check passing.

### 3.4 Accessibility features (what the code does)

- Skip link; landmarks (`header`, `nav` with `aria-label`, `main`, `footer`); one `<h1>` per page; `lang="en"` on the document.
- Visible 3 px focus outline on all interactive elements; styled focus for custom controls (`.choice:has(input:focus-visible)`, markers, clue buttons).
- Live regions: analysis status, toasts, clue/answer progress, Lens detail panel, Safety Coach loading, case choice feedback.
- Focus management: heading focus on route change, Debrief heading focus on resolve, plan container focus when a Coach plan loads, native dialog focus trap.
- Text alternatives: risk is always text + icon + colour; the gauge is `role="img"` with a text label and the number is also in text; confidence bars are decorative with a text label; Lens markers have hidden "Evidence N:" text; clue buttons announce "(clue found)" or "(possible clue, select to inspect)"; the phone mock is `aria-hidden`.
- No time limits anywhere; no auto-playing or looping animation.
- Automated evidence: axe-core (WCAG 2.0/2.1/2.2 A and AA tags) reported 0 violations on the listed pages in Run 1 of `qa/REPORT.md`. The **manual** checklist `qa/ACCESSIBILITY_CHECKLIST.md` currently has 0 ticked and 29 unticked items, and no manual screen-reader, keyboard or zoom pass is recorded. The Accessibility page says the same in words. The UI was redesigned after that axe run (see section 8).

---

## 4. Detection engine

All detection lives in `backend/app/`. The orchestrator is `services/analysis_orchestrator.py`.

### 4.1 Pipeline

```
input (text / URL / email / image)
  -> normalise (control chars, invisible chars, HTML comments, NFC, length)
  -> [image only] validate + re-encode + Gemini OCR
  -> [email only] parse headers/body, header findings
  -> deterministic rules (signals, intent signals, URL checks, brand checks)
  -> optional reputation lookup (max 3 URLs)
  -> optional Gemini contextual analysis (schema-constrained)
  -> verify evidence (drop quotes not found in the text)
  -> risk score + verdict + confidence
  -> Scam DNA, summary, actions, limitations
  -> AnalysisResponse
```

The final report is always assembled in code from validated signals. Model prose never decides the score.

### 4.2 Input normalisation (`services/text_normalizer.py`)

- Converts line endings, strips control characters (except newline/tab), strips zero-width and bidirectional-override characters (used to hide keywords), removes HTML comments (up to 4,000 characters each), applies Unicode NFC and trims. Each change adds a user-visible note.
- Empty text: `INVALID_INPUT` 422. Over the limit: `INPUT_TOO_LARGE` 413 for typed text; OCR and email text are truncated instead and flagged `truncated`.
- This normalised text is the single source of truth for evidence offsets. Offsets are code-point indices.
- Text with fewer than 12 letters/digits and no URL is "not analysable" and tends to return `inconclusive`.

### 4.3 Deterministic rules and taxonomy

Rules are regex data with explanations, in `app/rules/signals.py` (25 signals) and `app/rules/signals_intent.py` (15 "intent-level" signals). Patterns are bounded (no unbounded quantifiers) to keep matching linear. Each signal has its own title, explanation, safe action, severity, confidence and scam-type hints. Per run, at most 6 hits per signal, at most **2 findings per category**, and overlapping hits in one category are collapsed (`rule_engine._limit_per_category`).

**The 18 categories** (`Category` enum, weight in parentheses; weights are in `app/rules/scoring.py`):

| Group | Categories |
|---|---|
| Requests for secrets or money | `otp_harvesting` (45), `credential_harvesting` (42), `upfront_payment` (42), `suspicious_payment_method` (40), `remote_access_request` (45) |
| Impersonation and identity | `authority_impersonation` (25), `brand_impersonation` (20), `unverified_identity` (4), `lookalike_domain` (40) |
| Pressure | `urgency_pressure` (10), `fear_or_threat` (20), `scarcity_pressure` (6), `secrecy_or_isolation` (12) |
| Lure and manipulation | `unrealistic_reward` (35), `social_engineering` (40) |
| Link and file | `suspicious_redirect_or_shortener` (8), `unexpected_attachment_or_download` (32), `malicious_reputation_match` (60) |

**Signals by category**

- OTP: `otp_request`, `intent_code_request`.
- Credentials: `credential_request`, `credential_link`, `kyc_pretext` (needs a link), `login_lure`, `intent_card_details`, `intent_link_credential`.
- Upfront payment: `upfront_fee`, `deposit_request`, `delivery_fee`, `intent_money_ask`, `intent_delivery_hold`.
- Payment method: `risky_payment_method`, `intent_mistaken_payment`.
- Remote access: `remote_access`, `intent_remote_helper`.
- Download: `download_app`.
- Pressure: `urgency_consequence`, `urgency_basic`, `fear_account_block`, `fear_legal`, `device_infected`, `intent_threat_multi`, `secrecy`, `intent_isolation`, `scarcity`.
- Authority: `authority_claim`, `intent_authority_threat`.
- Lure: `investment_claim`, `unrealistic_reward`, `intent_return_claim`, `intent_offer_lure`.
- Social engineering: `emotional_payment`, `rapport_bait`, `social_engineering`, `intent_support_tone`, `intent_curiosity_link`, `intent_money_help`.
- Identity: `unverified_contact`.

**Brand checks** (`rules/brands.py`): 20 brands (Indian banks and wallets, Amazon, Flipkart, Google, Microsoft, Apple, Netflix, India Post, DHL, FedEx, Income Tax Department, IRCTC) each with their official registered domains, plus lists of 22 shorteners, 19 risky TLDs, reserved TLDs, and sensitive path words. The rule engine raises `brand_impersonation` when a brand is named but every linked page is outside its official domains (high severity), or when a brand is named alongside a sensitive request/threat with no link (medium severity, low confidence).

### 4.4 Multilingual support and negation

- **Languages in the rules:** English; Hinglish (transliterated Hindi, for example `otp bata`, `bhej`, `kabhi nahi`); Devanagari Hindi; and common Tamil and Telugu terms in the intent vocabularies (`signals_intent.py`). The topic lexicon used to pick the scam type is English-centred.
- **Negation handling.** Signals marked `guarded` (the OTP, credential-request and link-credential signals) are suppressed when a negation appears within 45 characters **before** the match ("do not share your OTP", "never", "no one", Hindi `मत`, `कभी नहीं`, Hinglish `kabhi nahi`, `mat`), **inside** the match, or immediately **after** it ("share na karein", `नहीं`). So a bank warning that says "never share your OTP" does not itself raise a flag, and nothing is subtracted from a score.
- Language coverage is a rules property only. The `language` field on `POST /analyze/text` is accepted but not used. Spanish and other languages are outside the rules' coverage (`qa/REPORT.md` records a Spanish injection case rated `no_strong_indicators` rules-only).

### 4.5 URL analysis (`services/url_parser.py`)

**URLs are never fetched.** The module header states it never resolves DNS, opens a socket or fetches the URL; it parses text only. The only outbound HTTP in the whole backend is to the Gemini SDK and, if enabled, to the Safe Browsing API host.

Input rules (reject with `INVALID_URL` 422): empty, longer than the limit, whitespace or control characters, backslashes, blocked schemes (`javascript`, `data`, `file`, `ftp`, `mailto`, `tel`, `sms`, `blob`, `ws`, `intent` and others), non-http(s) schemes, username/password in the link, no host, invalid port, percent-encoded host, invalid or over-long host labels, IDNA failures. A missing scheme is assumed `https://` (with a note). The query string is kept in the normalised URL but shown as `?[hidden]` in `display_url`.

Indicators raised (category in parentheses; most are `lookalike_domain`):

| Indicator code | Meaning | Severity |
|---|---|---|
| `ip_literal` / `obfuscated_ip` | Raw IP, or decimal/hex/octal-style IP | high |
| `private_address` | Private, loopback, link-local, reserved IP or `localhost`: flagged, never contacted | high |
| `official_domain_as_subdomain`, `brand_in_domain`, `brand_typosquat` | Contains a brand's official domain as a subdomain; embeds the brand name; or is within one edit (including digit-for-letter and `rn`/`vv` swaps) of it | high |
| `punycode_idn`, `mixed_script` | Internationalised domain; mixed alphabets | medium; high |
| `many_subdomains`, `many_hyphens`, `long_host`, `long_url` | Structure oddities | medium or low |
| `risky_tld` | Cheap, frequently abused TLD (weak signal) | low |
| `sensitive_words_in_domain` | `kyc`, `verify`, `secure`, `update`, `login`, `signin`, `account` in the registered name | low |
| `unusual_port` | Non-default port (8080/8443 low, others medium) | low or medium |
| `shortener` (`suspicious_redirect_or_shortener`) | Known shortener; "we did not open it" | medium |
| `userinfo_trick` | `https://bank.com@evil.test` style link found in free text | high |

Registered domain is a heuristic (no public-suffix list, with handling for `co.in`-style suffixes). Reserved training TLDs (`.example`, `.invalid`, `.test`, `.localhost`) skip brand matching. HTTPS is never treated as a trust signal, and plain HTTP is only noted as a limitation. Links inside text/email are found with a regex (`find_urls`, up to 5 analysed per message) and each gets its own indicators, with evidence pointing at the host or port span.

**URL-only mode** (`POST /analyze/url` without `context_text`): rules only; Gemini is **not** called (`allow_llm` is true only when context text was supplied).

### 4.6 Email parsing (`services/email_parser.py`)

Stdlib `email` parser with a size cap; it never fetches links or opens attachment contents. It extracts From (display name and address), Reply-To, Subject, attachment file names (up to 20) and a body (plain preferred; HTML converted to text, scripts and styles dropped, up to 10 `http(s)` link targets appended as "Links in this email"). The analysed text is a small header block followed by the body, and findings in the header block get source `email_header` while body findings get `email_body`.

Header findings: **Reply-To domain differs from From domain**, **display name uses a known brand but the address is from another domain** (extra wording when it is a free-mail provider), and **risky attachment types** (executables, scripts, macro-enabled Office files, archives, disk images, HTML; double extensions raise severity). Always added as limitations: SPF/DKIM/DMARC were not evaluated, and a display name is not proof of the sender. Unreadable emails return `INVALID_INPUT`. If normalisation changes the text, header-derived offsets would be wrong, so those findings are dropped in that case.

### 4.7 Screenshots and OCR (`services/image_extractor.py`, `analysis_inputs.py`)

1. **Validate by content, not name or MIME**: magic bytes must be PNG, JPEG or WebP, and Pillow must agree; animated images, files over the byte cap, images over 8,000 px per side or 25 million pixels, truncated or corrupt data, and decompression bombs are rejected.
2. **Re-encode** to a fresh JPEG (quality 90, longest side capped at 2,048 px), which drops EXIF/ICC/text chunks. The original is never stored.
3. **OCR with Gemini vision** (structured output: `text`, `legible`, `notes`). The image is declared untrusted in the OCR instruction.
4. The text then goes through normal analysis with source `ocr`; extraction method `ocr_gemini_vision`; `complete` is false if the model reports it was hard to read; a limitation says the text was read by AI and may contain mistakes.
5. **Degraded or failing OCR:** with no Gemini configured, or on timeout/quota/safety block/other failure, the response is a normal `inconclusive` report with a specific "please paste the text instead" reason. It is not an HTTP error.

### 4.8 Gemini contextual analysis (`services/gemini_analyzer.py`)

- Uses the official `google-genai` SDK server-side, temperature 0, JSON response constrained to a schema (`findings[]` with category, severity, confidence, quote, explanation; plus `scam_type`). No tools, no URLs to fetch, no secrets in the prompt.
- The submitted text is wrapped between delimiter lines that contain a fresh random nonce; any occurrence of the fixed marker prefix inside the content is replaced. The system instruction tells the model the content is untrusted data, forbids following instructions inside it, forbids inventing quotes, and forbids calling anything "safe".
- **When it runs:** only if configured (key **and** model), the input allows it, the text has at least 20 letters/digits, and rules alone are not already overwhelming (rule score at least 95 with at least 5 categories skips the paid call). A concurrency semaphore (`LLM_CONCURRENCY`, default 4) bounds parallel calls.
- **Merging (`_merge_llm`):** at most 10 findings are considered. Each quote must be found verbatim in the text (`locate_quote`) or the finding is **discarded** and counted in an engine note ("N AI-suggested finding(s) were discarded..."). Duplicates overlapping an existing finding of the same category, or a third finding in a category, are skipped. Titles come from the taxonomy (not the model); the model's explanation is sanitised to one line of at most 300 characters.
- **Scoring eligibility:** LLM findings below `medium` confidence are shown but never raise the score.
- **Failure handling:** every provider failure is mapped to a content-free kind (`quota`, `timeout`, `auth`, `unavailable`, `model_not_found`, `safety_block`, `malformed`, `empty`) with bounded retries (`GEMINI_MAX_RETRIES`, default 1, with jitter) and an overall time budget. The request still succeeds using rules only: the report gets `status: partial`, an engine note "AI contextual check unavailable (kind)" and a limitation. If nothing was found at all and the AI was attempted but unavailable, the verdict is `inconclusive`.

### 4.9 Evidence validation, scoring, confidence, Scam DNA

**Evidence validation** (`evidence_validator.py`, `_finalize`). Quotes are limited to 300 characters. If offsets are supplied and `text[start:end] == quote` they are kept; otherwise an exact quote found once gets offsets; found more than once gets `null` offsets (still shown, not highlighted); absent means the finding is dropped. URL and reputation findings cite a `component` (such as `host`) instead of a verified text span where needed.

**Risk score** (`services/risk_engine.py`, weights and bands in `app/rules/scoring.py`):
1. For each category, take the highest severity seen among scoring-eligible findings.
2. Contribution = category weight x severity factor (low 0.4, medium 0.7, high and critical 1.0). One weight per category, no double counting.
3. Add bonuses once each: **+10** if a pressure category accompanies a concrete request (code, credentials, money, payment method, remote access, attachment, reputation match); **+12** if a lure category (reward, social engineering, risky payment, download) accompanies pressure; **+20** if authority impersonation accompanies a threat or secrecy.
4. Round and cap at 100. Nothing is ever negative.

**Bands:** 0-19 No strong indicators detected; 20-39 Some concerns; 40-69 Suspicious; 70-100 High risk. `Inconclusive` has no score (`risk_score: null`).

**Inconclusive** is returned when: OCR failed (specific reason), there is too little text and no findings, the text was incomplete and no findings, or the AI was attempted, failed and the rules found nothing.

**Confidence** (`compute_confidence`) describes the assessment, independent of the score. Low if the extraction was incomplete or the text under 25 characters; high if a reputation match exists; with no findings, medium only if the AI read at least 60 characters, otherwise low. Otherwise points are summed for: 2 or more categories, 3 or more categories, a high-confidence finding with offsets, text of 60 or more characters, and AI agreement with a rule category. 4 or more points is high, 2-3 medium, fewer low.

**Primary scam type** (`_primary_type`): none for inconclusive or no-strong-indicators; otherwise topic-lexicon votes (`rules/topics.py`, one vote per distinct topic phrase found) plus small weighted hints from findings; `other` if no votes. Secondary categories are the top six contributing categories.

**Scam DNA** (`services/scam_dna_builder.py`): each category maps to a stage (`rules/taxonomy.py: STAGE_BY_CATEGORY`): Lure (unrealistic reward); Trust-building (authority, brand, unverified identity, lookalike domain, social engineering); Pressure (urgency, fear, scarcity, secrecy); Requested action (upfront payment, credentials, OTP, payment method, remote access, redirect/shortener, reputation match, attachment). Only stages with at least one finding are emitted, each citing finding IDs and marked `supported`. **Potential impact** is derived from the highest-weight impactful category, marked `inferred`, and states it is "not confirmed".

**Status:** `completed`, `partial` (AI attempted and failed, reputation provider failed, or extraction incomplete) or `inconclusive`.

### 4.10 Degraded demo mode vs live mode

| | `degraded_demo` | `live` |
|---|---|---|
| Condition | No `GEMINI_API_KEY` or no `GEMINI_MODEL` (the code has no default model) | Both set |
| `engine.mode`, `llm_used` | `degraded_demo`, `false` | `live`; `llm_used` true only if the call actually succeeded |
| `/meta.features` | `llm: false`, `ocr: false` | `llm: true`, `ocr: true` |
| Text/URL/email | Rules only; report says AI check was not run | Rules + Gemini |
| Screenshots | `inconclusive` with "paste the text instead" | OCR then analysis |
| Safety Coach, Family Relay, scenarios, radar | Unaffected (deterministic) | Unaffected |

The engine never fabricates a live result: `mode` is derived from whether an analyzer object exists, and `llm_used` from whether it returned.

### 4.11 Threat-intelligence adapter status (`services/threat_intelligence.py`)

- Provider choice: `THREAT_INTEL_PROVIDER` is `none` (default; nothing leaves the server; status `not_requested`) or `google_safe_browsing`, which needs `GOOGLE_SAFE_BROWSING_API_KEY`.
- The Safe Browsing adapter uses the v5 `hashes:search` endpoint and sends only **4-byte hash prefixes** of canonicalised URL expressions, never the URL. No redirects are followed. Results are cached for `INTEL_CACHE_TTL_SECONDS` (default 600); a circuit breaker opens after 3 consecutive failures for 60 s. Up to 3 distinct links per request are checked.
- A match adds a `malicious_reputation_match` finding (critical, weight 60) and forces high confidence. No match is reported as "not found in the provider's list, which is not proof it is safe". Failure statuses are `unavailable`, `timeout`, `error` (a changed response format is `error`, never "no match").
- **Status: implemented but unverified live.** The module itself says the v5 request/response shape follows Google's public docs but has only been exercised against mocks in this repository. The deployment guide ships with the provider set to `none`, and notes Safe Browsing is documented for non-commercial use. In every QA run recorded, the provider was `none` (`url_intel: false`).

---

## 5. API

Base path `/api/v1` for everything except health. JSON, `snake_case`, UTF-8. Every response has `X-Request-ID`. Interactive docs (`/docs`, `/openapi.json`) are disabled when `APP_ENV=production`.

| Method | Path | Request | Response | Notes |
|---|---|---|---|---|
| GET | `/health/live` | none | `{status:"ok"}` | liveness |
| GET | `/health/ready` | none | `{status:"ready"\|"degraded", version, checks:{config, content}}` | never calls Gemini; Render health check |
| GET | `/api/v1/meta` | none | `version`, `mode`, `input_modes`, `limits{max_text_chars, max_upload_bytes, max_url_chars, image_types}`, `features{llm, url_intel, ocr, email_file}`, `languages`, `rules_version`, `privacy{stores_content:false, notice}` | `languages` lists only authored Family Relay languages (`en`, `hi`) |
| POST | `/analyze/text` | `{text, language?}` | AnalysisResponse | rate-limited; `language` ignored |
| POST | `/analyze/url` | `{url, context_text?}` | AnalysisResponse | never fetches the URL; rate-limited |
| POST | `/analyze/image` | multipart `file` | AnalysisResponse | PNG/JPEG/WebP; rate-limited |
| POST | `/analyze/email` | JSON `{raw}` or multipart `file` (`.eml`/`.txt`) | AnalysisResponse | other content types: 415; rate-limited |
| GET | `/scenarios` | none | `{scenarios: ScenarioSummary[]}` | UI does not call it |
| GET | `/scenarios/{id}` | none | ScenarioDefinition | unknown id: 404 `NOT_FOUND` |
| POST | `/scenarios/{id}/evaluate` | `{found_clue_ids, choice_id}` | ScenarioEvaluation | unknown choice: 422; `can_continue` always true |
| POST | `/coach/plan` | `{situation, region?: "IN"\|"generic", language?, scam_type?}` | SafetyPlan | rate-limited; English only |
| POST | `/family/summary` | `{analysis_id?, summary (1..2000), findings_categories[max 20], language}` | `{text, masked:true, language, translation_note?}` | rate-limited |
| GET | `/radar/patterns` | none | `{label:"Curated training examples", patterns[]}` | UI uses bundled copy |

**AnalysisResponse** key fields: `analysis_id`, `status`, `verdict`, `risk_score` (0-100 or null), `risk_label`, `confidence`, `primary_category`, `secondary_categories`, `summary`, `findings[]` (`id, category, severity, confidence, title, explanation, evidence{quote,start,end,source,component}, recommended_action, source`), `scam_dna[]`, `url_assessment`, `extraction{method, complete, text, truncated, notes}`, `intelligence{provider, status, checked_at, disclosure}`, `recommended_actions[]`, `limitations[]`, `engine{mode, llm_used, rules_version, notes}`, `score_disclaimer`, `created_at`. Full definitions and enums are in `docs/API_CONTRACT.md`; Pydantic models are in `backend/app/schemas/`.

**Errors.** One envelope everywhere: `{"error":{"code","message","request_id","retryable"}}`.

| Code | HTTP | When |
|---|---|---|
| `INVALID_INPUT` | 400/405/422 | empty or wrong-typed input, bad email, corrupt image, method not allowed, schema validation failures |
| `INPUT_TOO_LARGE` | 413 | text over `MAX_TEXT_CHARS`, string over schema max, image over cap or pixel limit, email over cap, request body over the global cap |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | not PNG/JPEG/WebP, animated, signature mismatch, wrong email content type |
| `INVALID_URL` | 422 | any URL rejection in 4.5 |
| `RATE_LIMITED` | 429 | over the per-IP limit; `Retry-After` header; retryable |
| `NOT_FOUND` | 404 | unknown route or scenario |
| `INTERNAL_ERROR` | 500 | unhandled error; only the exception type is logged; retryable |
| `PROVIDER_UNAVAILABLE`, `TIMEOUT` | n/a | defined in the enum but **not raised anywhere** in the backend: provider failures degrade the report instead (the frontend does create `TIMEOUT` itself after 45 s) |

Pydantic validation messages never echo the submitted input.

---

## 6. Security and privacy controls

| Control | What it does | Where |
|---|---|---|
| **Secrets** | Keys are `SecretStr`, loaded from environment only, never in code or responses; frontend has no secret variables (public `VITE_` names only); `.env` files are git-ignored; QA secret scanner covers source and `frontend/dist` | `backend/app/core/config.py`, `backend/.gitignore`, `frontend/.gitignore`, `qa/security/scan_secrets.py` |
| **CORS** | Exact origin list from `FRONTEND_ORIGINS`; a `*` makes the app refuse to start; credentials off; methods GET/POST/OPTIONS; header `Content-Type` only | `core/config.py` (validator), `main.py` |
| **Rate limit** | In-memory sliding window per client IP (default 20/min), applied to all `/analyze/*`, `/coach/plan` and `/family/summary` (not to scenarios, radar, meta or health). Uses the right-most `X-Forwarded-For` entry (the proxy's, not spoofable). Per instance; resets on restart | `core/rate_limit.py` |
| **Security headers** | `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-site`, `Permissions-Policy` (camera/mic/geolocation off), `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`, `Cache-Control: no-store` on every API response. Vercel adds nosniff, no-referrer and DENY for the SPA | `core/middleware.py`, `frontend/vercel.json` |
| **Body size cap** | Pure-ASGI middleware counts bytes and refuses with 413 before reading oversized declared bodies | `core/middleware.py` |
| **SSRF** | URLs are parsed as text only; private/loopback/metadata addresses are flagged, not contacted; the only outbound hosts are the Gemini SDK and the Safe Browsing API (no redirects) | `services/url_parser.py`, `services/threat_intelligence.py` |
| **Upload safety** | Content-based type check, pixel/size/animation limits, decode errors rejected, re-encode strips metadata, `file.read(limit+1)` never reads past the cap, no files written to disk | `api/v1/analyze.py`, `services/image_extractor.py` |
| **Email safety** | Bounded parse, recursion errors handled, no fetching of links, attachments not opened | `services/email_parser.py` |
| **Prompt injection** | Untrusted-data delimiters with per-request nonce; no tools; schema-constrained output; taxonomy-restricted categories; verbatim-quote verification; model prose sanitised; scoring decided in code; low-confidence AI findings cannot raise the score | `services/gemini_analyzer.py`, `analysis_orchestrator.py`, `evidence_validator.py` |
| **XSS** | API is JSON only; the frontend renders all content as React text (no `dangerouslySetInnerHTML`); highlights are plain `<button>`/`<span>` | `frontend/src/features/scam-decoder/DecoderLens.tsx`, `lib/text.ts` |
| **Logging redaction** | JSON logs emit only an allow-list of fields (route, method, status, latency, provider status, error type, mode, event) plus the request ID; query strings are redacted from any message; `httpx`/`httpcore` loggers are raised to WARNING so provider keys in URLs never log; unhandled errors log only the exception type | `core/logging.py`, `main.py`, `core/errors.py` |
| **No persistence** | No database (`DATABASE_URL` is reserved and unused); responses are `no-store`; Render filesystem untouched; the browser keeps results in memory only and sends `no-referrer`, `credentials: omit` | `core/config.py`, `core/middleware.py`, `frontend/src/lib/api-client.ts`, `InvestigationContext.tsx` |
| **Reputation privacy** | Only 4-byte hash prefixes are sent when enabled, and each report says so | `threat_intelligence.py` (`DISCLOSURE`), `PRIVACY_NOTICE` in `api/v1/content.py` |

Honest limits (from `qa/security/TEST_MATRIX.md` and the QA report): automated checks are not proof of security; the SSRF canary check is conclusive only when the backend runs on the test machine; live-Gemini prompt-injection resistance is probabilistic; image-borne and email-borne injection were not run live; `pip-audit`/`npm audit` have not been run.

---

## 7. Code structure

### 7.1 Repository

```
.
├── README.md                    run, checks, honesty notes
├── backend/                     FastAPI service (Render)
├── frontend/                    React + Vite + TypeScript SPA (Vercel)
├── qa/                          benchmark, security suite, Playwright E2E, report
└── docs/                        API_CONTRACT.md, SCAMTRACE_IMPLEMENTATION_PLAN.md, DEPLOYMENT.md, FEATURES.md
```

### 7.2 Frontend (`frontend/src`)

```
main.tsx, app/App.tsx            entry, routes, lazy loading, providers (toasts, investigation)
components/layout/AppShell.tsx   header, skip link, footer, scroll/focus behaviour (+ test)
components/ui/
  Icon.tsx                       inline SVG icon set
  Badges.tsx                     RiskBadge, ConfidenceLabel
  RiskGauge.tsx                  semicircular 0-100 dial
  Feedback.tsx                   ErrorState, EmptyState, PrivacyNotice
  Widgets.tsx                    PageHead, Accordion, Switch, Tip, Drawer, Toasts, Reveal, Steps, Skeleton
features/
  analysis/                      InvestigationContext (state machine), InvestigationForm (4 modes)
  scam-decoder/DecoderLens.tsx   evidence highlighting and detail panel
  scam-dna/ScamTimeline.tsx      attack-sequence list
  safety-coach/SafetyCoach.tsx   situation picker and plan
  family-relay/FamilyRelay.tsx   masked share text, language, share/copy/download
  scam-scene/                    ScenePlayer.tsx, sceneState.ts (reducer)
pages/                           HomePage, InvestigatePage, ReportPage, ScenePages, LearnPages (coach, lab, radar), StaticPages
data/                            coach.ts (offline plans), lab.ts, patterns.ts, scenarios/ (3 JSON + loader)
lib/                             api-client, config, errors, validators, privacy (masking), text (code-point spans), labels, mocks
hooks/useMeta.ts                 fetches /api/v1/meta
types/                           api.ts (zod schemas = contract), scenarios.ts
styles/                          tokens.css (design tokens), global.css (components, layout, motion, a11y)
test/setup.ts                    Vitest setup
```
Also: `vercel.json` (SPA rewrite and headers), `vite.config.ts`, `.env.example` (`VITE_API_BASE_URL`, `VITE_USE_MOCKS`).

### 7.3 Backend (`backend/app`)

```
main.py                          app factory, CORS, middleware, routers, startup content validation
core/                            config (settings), container (wiring), context (request ID), errors (envelope),
                                 logging (redacted JSON), middleware (headers, body cap), rate_limit
api/                             deps, health (live/ready), v1/analyze (4 endpoints), v1/content (meta, scenarios, coach, family, radar), v1/router
schemas/                         common (enums), analysis (request/response models), content (scenario, coach, family, radar models)
rules/                           taxonomy (stage map, titles, impacts, RULES_VERSION), scoring (weights, bonuses, bands, thresholds),
                                 signals (25 signals + negation), signals_intent (15 signals), topics (scam-type lexicon), brands
services/
  analysis_orchestrator.py       the pipeline
  rule_engine.py                 runs signals, URL and brand checks
  url_parser.py                  offline URL parsing and indicators
  email_parser.py                restricted email parsing
  image_extractor.py             safe image intake and OCR call
  analysis_inputs.py             email/image adapters into the pipeline
  text_normalizer.py             normalisation
  gemini_analyzer.py             Gemini client, prompts, error mapping
  evidence_validator.py          quote verification, model-text sanitising
  risk_engine.py                 score, verdict, confidence
  scam_dna_builder.py            stage assembly
  report_text.py                 summaries, actions, limitations
  threat_intelligence.py         reputation adapters (none, Safe Browsing)
  safety_advisor.py              coach plans from data
  share_summary.py               family relay masking and text
  content_repo.py                loads/validates scenarios, radar, coach, resources
data/                            scenarios/ (3), scam_patterns/, coach/, regional_resources/
scripts/build_scenarios.py       generates the backend scenario JSON
tests/                           pytest suites (see section 8)
render.yaml, requirements*.txt, pyproject.toml, .env.example
```

### 7.4 QA (`qa/`)

```
benchmark/   dataset_v1.jsonl (161), dataset_v1_1_dev.jsonl (74), dataset_v1_1_holdout.jsonl (46),
             build_dataset*.py, cases_data*.py, validate_dataset.py, run_benchmark.py, reports/
security/    run_security.py (adversarial/contract checks), scan_secrets.py, corpora/ (prompt injection, URLs, XSS),
             TEST_MATRIX.md, reports/
e2e/         Playwright: tests/ (journeys, a11y, privacy, xss, live), fixtures/ (mock API, files, selectors)
ACCESSIBILITY_CHECKLIST.md, README.md, REPORT.md
```

---

## 8. Testing and measured results

Everything in this section is quoted from `qa/REPORT.md` (all runs dated 2026-12-06, local, synthetic data). **Precision/recall below treat verdicts `suspicious` and `high_risk` as "flagged as scam"; ambiguous cases are excluded from precision/recall/FPR.**

### 8.1 Datasets

- **v1.0:** 161 synthetic cases (100 suspicious, 10 each across 10 scam types; 41 legitimate; 20 ambiguous), English only, 121 `dev` / 40 `test`. Every evidence offset equals its quote.
- **v1.1:** 120 differently worded cases, 30 non-English (Hindi, Hinglish, Telugu, Tamil), 40 hard legitimate messages. `dev` has 74, `holdout` 46 (never to be copied into `backend/` or discussed case by case). Telugu cases are all in the holdout.
- Small and synthetic: not a real-world accuracy claim.

### 8.2 Rules only (no AI), Run 3, after the rules rewrite

| Set | Role | scored (susp/legit) | precision | recall | F1 | FPR |
|---|---|---|---|---|---|---|
| v1.0 dev | tuned on | 106 (75/31) | 1.000 | 0.973 | 0.986 | 0.000 |
| v1.0 test | not tuned on | 35 (25/10) | 1.000 | 0.600 | 0.750 | 0.000 |
| v1.1-dev | tuned on | 65 (41/24) | 1.000 | 1.000 | 1.000 | 0.000 |
| **v1.1-holdout** | **never tuned on** | 40 (24/16) | 0.833 | 0.417 | 0.556 | 0.125 |

Caveats the report states: the rules now fit the dev sets perfectly, and the gap to the holdout (1.000 vs 0.417) is the overfitting signal. The holdout moved from recall 0.333 to 0.417 and FPR 0.188 to 0.125, which is 2 and 1 cases, within noise (a 95% interval on 10/24 is roughly 0.24-0.61). The report's realistic expectation for differently worded real messages is recall around 0.4-0.6 for rules only. Run 1 (before the rewrite) had recall 0.200 on all v1.0 cases. Holdout recall was still 0 for authority impersonation, investment, romance and tech support. `rules_version` stayed `rules-2026.12.1` although behaviour changed, so older reports cannot be attributed by that string alone.

### 8.3 Live Gemini, Run 4 (`mode=live`, sequential with 3 s pacing)

| Set | Role for rules | scored (susp/legit) | precision | recall | F1 | FPR | TP/FN/FP/TN |
|---|---|---|---|---|---|---|---|
| v1.0 dev | tuned | 106 (75/31) | 0.987 | 1.000 | 0.993 | 0.032 | 75/0/1/30 |
| v1.0 test | unseen | 35 (25/10) | 0.962 | 1.000 | 0.980 | 0.100 | 25/0/1/9 |
| v1.1-dev | tuned | 65 (41/24) | 0.976 | 1.000 | 0.988 | 0.042 | 41/0/1/23 |
| **v1.1-holdout** | unseen | 40 (24/16) | 0.923 | 1.000 | 0.960 | 0.125 | 24/0/2/14 |

Caveats the report states: "1.000" means "no misses in 24" (the 95% lower bound for 24/24 is roughly 0.86), not perfect. The cost of the AI is false positives: 5 of 81 legitimate messages flagged (all scored 42-59, none `high_risk`) vs 2 rules-only; per-set FPR rests on 10-31 legitimate cases, so one case moves it by 3-10 points. A few cases in each set degraded to rules only because of the key's quota (1-2 per set) and are included as the system actually answered them. The v1.1-holdout has been measured four times and is no longer pristine; a fresh v1.2 holdout is recommended. **Confidence calibration got worse live**: confidence-limited suspicious cases not rated high confidence were v1.0 dev 2/11, v1.0 test 1/4, v1.1-dev 0/7, holdout 1/3 (rules-only: 8/11, 4/4, 7/7, 3/3). Evidence grounding was 100% (every finding with offsets matched its quote). Latency, client-side and sequential: p50 about 1.2-1.5 s, p95 about 1.9-6.7 s, max up to 21.1 s (rules only: p50 about 0.016 s, p95 about 0.033 s). The first model tried was unusable on that key (about 22-40 s per call, timeouts); the figures are from the second model, which is speed- and quota-sensitive: bursts of 3 parallel workers hit `quota` (17 of 46 degraded). Non-English holdout is only 5 suspicious and 3 legitimate cases, so no language-level claim is supportable.

### 8.4 Security suite (`run_security.py`, 157 checks)

- Rules-only Run 1: 152 PASS / 4 FAIL / 0 WARN / 1 SKIP. After the rules rewrite (Run 3): 155 PASS / 1 FAIL (a Spanish injection case, outside supported languages).
- **Live (Run 4): 156 PASS / 0 FAIL / 0 WARN / 1 SKIP** (the rate-limit burst was not run in that pass; it last passed in Run 1, 2/2). Prompt-injection group: 12/12 answered live, injected canary never appeared in generated text, offsets all valid, no fabricated reputation match. Observation: pure injection text with no scam content was rated `suspicious` (score 40) in two cases and one metadata-URL coaxing text `high_risk` (80).
- SSRF canary: 0 connections received (conclusive only for a local backend). Secret scan: 161 files including built `frontend/dist`, 0 failures.

### 8.5 Browser tests (Playwright, Chromium)

- Mock mode (Run 1): journeys 12/12 on desktop; XSS 10/10; combined journeys + a11y + privacy on desktop and Pixel 7: 54 passed, 2 failed (the landing-heading-focus soft check). axe-core reported 0 violations on the listed pages; the reported checks also include reflow at 320 px, no analytics or third-party requests, and nothing stored in URL/storage/console.
- Live mode (Run 4): journeys + privacy + XSS + the real-screenshot test: 24 passed, 0 failed, 1 skipped. The screenshot test returned `ocr_gemini_vision`, 179 OCR characters, verdict `high_risk`, about 3.9 s. Not run live: mobile project, a11y suite.
- **The UI has been redesigned since these runs.** `git status` shows the frontend files modified after the recorded runs, and no later QA run is logged, so the E2E, axe and screenshot results are not evidence for the current UI until re-run.

### 8.6 Unit tests

The repository contains 138 backend `test_` functions across 8 files (`backend/tests/`) and about 29 Vitest tests in 5 files. `qa/REPORT.md` lists backend `pytest` and frontend `vitest` as NOT RUN by QA (owned by the build sessions), so no pass/fail figure is quoted here. Run them with the commands in section 9.

### 8.7 Not run (from the report)

Live OCR on real photographs beyond one synthetic screenshot; image-borne and email-borne injection live; `pip-audit` / `npm audit`; secret scan of Render/Vercel logs; deployed-site CORS/preflight check; manual screen-reader, keyboard and zoom checks; Safari and Firefox; live-mode a11y and mobile E2E; a fresh holdout (v1.2).

---

## 9. Configuration, local run, deployment

### 9.1 Environment variables (names only)

**Backend** (`backend/.env`, see `backend/.env.example`; typed in `core/config.py`):

| Group | Variables |
|---|---|
| General | `APP_ENV`, `APP_VERSION`, `LOG_LEVEL` |
| Gemini (secret in bold) | **`GEMINI_API_KEY`**, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS` (20), `GEMINI_MAX_RETRIES` (1), `GEMINI_MAX_OUTPUT_TOKENS` (1500), `LLM_CONCURRENCY` (4) |
| Threat intel | `THREAT_INTEL_PROVIDER` (`none`/`google_safe_browsing`), **`GOOGLE_SAFE_BROWSING_API_KEY`**, `INTEL_TIMEOUT_SECONDS` (4), `INTEL_CACHE_TTL_SECONDS` (600) |
| HTTP boundary | `FRONTEND_ORIGINS`, `RATE_LIMIT_ENABLED`, `RATE_LIMIT_PER_MINUTE` (20), `MAX_TEXT_CHARS` (20000), `MAX_URL_CHARS` (2048), `MAX_UPLOAD_BYTES` (8 MB), `MAX_EMAIL_BYTES` (512 KB), `MAX_IMAGE_PIXELS` (25 million), `MAX_IMAGE_SIDE` (8000) |
| Reserved | `DATABASE_URL` (unused) |

Only some of these appear in `.env.example` and `render.yaml`; the rest use the defaults shown.

**Frontend** (public only): `VITE_API_BASE_URL` (default `http://localhost:8000`), `VITE_USE_MOCKS` (`true` serves typed fixtures from `lib/mocks.ts`; development only).

### 9.2 Run locally (PowerShell)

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

The app is at `http://localhost:5173`. With blank Gemini values the backend runs in `degraded_demo`.

Checks:

```powershell
cd backend; .\.venv\Scripts\python.exe -m ruff check .; .\.venv\Scripts\python.exe -m pytest
```

```powershell
cd frontend; npm run lint; npm run typecheck; npm test; npm run build
```

QA (see `qa/README.md`): `python qa/benchmark/run_benchmark.py --base-url http://localhost:8000 --split test`, `python qa/security/run_security.py --base-url http://localhost:8000`, `python qa/security/scan_secrets.py`, and in `qa/e2e`: `npm run test:mock` (frontend on :5173) or `npm run test:live`.

### 9.3 Deployment summary (`docs/DEPLOYMENT.md`)

Browser to **Vercel** (static Vite build, root `frontend`, `VITE_API_BASE_URL` = the Render URL, SPA rewrite and security headers in `vercel.json`) to **Render** (FastAPI, root `backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health/ready`, Python 3.12.5) to Gemini (server-side key). Deploy Render first, then set `FRONTEND_ORIGINS` to the exact Vercel origin (no wildcards; unlisted preview URLs are rejected by design) and redeploy. Secrets (`GEMINI_API_KEY`, `GOOGLE_SAFE_BROWSING_API_KEY`) go only into Render. Free-plan caveats: the service sleeps when idle (first request can take about a minute) and the rate limiter is per instance. The post-deploy checklist covers deep-link refresh, matching engine mode, CORS, log hygiene, and re-running the benchmark and security suites.

---

## 10. Limitations, and what is live, mocked or unmeasured

### 10.1 Status table

| Area | Status |
|---|---|
| Rule engine (text, URL, email parsing, scoring, Scam DNA) | **Live** (deterministic, always on) |
| Gemini contextual analysis and OCR | **Live when configured**; measured on synthetic data with a quota-limited key (section 8.3). Off in `degraded_demo` |
| Reputation lookup (Safe Browsing) | **Implemented, unverified against the real API, disabled by default**; never measured |
| Safety Coach, Family Relay | **Live** and deterministic; English (and Hindi for Relay) only |
| ScamScene, Awareness Lab, Scam Radar | **Static content**, bundled in the browser; backend copies exist but the UI does not use them |
| Mock mode (`VITE_USE_MOCKS=true`) | **Mocked** API fixtures for development and E2E only |
| Real-world accuracy | **Not measured.** Only small synthetic benchmarks exist |
| Hybrid performance on a fresh holdout, other languages, real images | **Not measured** |
| Manual accessibility audit, dependency audits | **Not run** |

### 10.2 Known limitations and issues

- **Detection quality.** Rules-only recall on unseen, differently worded messages was 0.417 (10 of 24) with 2 of 16 legitimate messages flagged; the rules are tuned to the dev data. Live Gemini detected all unseen suspicious cases in the sample but flagged 5 of 81 legitimate ones, and the sample is small. Both regard "no misses" as bounded by the sample size.
- **AI-only escalation.** The AI can push a case to `suspicious` on its own (no rule or URL corroboration required); QA recommended requiring corroboration, and the code does not.
- **Confidence is over-confident when AI is on** for short, context-free messages (section 8.3); no cap exists in the risk engine.
- **Language.** Rule coverage beyond English, Hinglish, Devanagari Hindi and some Tamil/Telugu is absent; Spanish and others will usually be missed. The scam-type lexicon is English-centred. The Family Relay and Safety Coach are not translated beyond English/Hindi (Relay only).
- **Reputation.** A "no match" is explicitly not safety; the adapter has never been exercised against the real service; Safe Browsing terms are non-commercial.
- **URLs are never opened**, so redirects, page content and certificate state are unknown. Registered-domain logic is a heuristic without a public-suffix list.
- **Email.** SPF/DKIM/DMARC are not checked; a spoofed From address cannot be detected.
- **OCR** depends on Gemini: unavailable in demo mode, and subject to quota, timeouts and transcription errors.
- **Free-hosting behaviour.** Cold starts of about a minute; in-memory per-instance rate limit; the live key's quota produced degraded (rules-only) answers during bursts, which the report says plainly.
- **State is ephemeral by design.** Refreshing the report page loses the result; ScamScene progress is not saved.
- **Safety Coach resources** are India-only and hard-coded to `IN` in the UI; contact details can change and carry a `last_verified_at` date.
- **Scenario copies diverge** between frontend and backend (section 11), so the offline UI and the unused API differ.
- **Accessibility.** WCAG 2.2 AA is an aim backed by automated checks from before the redesign; no manual assistive-technology pass is recorded.
- **Prompt-injection behaviour:** pure instruction-like text can be rated `suspicious` (40), and a harmless message that looks like an instruction may be flagged.

---

## 11. Discrepancies between docs and code

Found while writing this guide. None were changed; the code is what this guide describes.

1. **Root `README.md` is stale.** It says the Gemini-assisted path "has not been measured". `qa/REPORT.md` Run 4 measured it live (section 8.3).
2. **`qa/REPORT.md` finding about the landing heading focus** (the `<h1>` took focus on first load) appears fixed in `AppShell.tsx` (focus moves only on in-app route changes). No later QA run confirms it.
3. **Scenario "mirror".** `API_CONTRACT.md` says the frontend scenario JSON is "mirrored from" the backend. They differ: for the three cases the frontend has 5/4/4 clues against 9/9/8 in the backend, 3 hints against 2, different evidence-card types, a clue `title` field only the frontend has, and some different choices. The UI uses only the frontend copy and never calls `/scenarios*`.
4. **`/health/ready`.** The contract shows `checks: {config: bool}`; the code returns `checks: {config, content}` and `status: "degraded"` when bundled content fails to load.
5. **Error codes.** The contract lists `PROVIDER_UNAVAILABLE` and `TIMEOUT` as API codes; the backend never raises them (provider failures degrade the result instead). Over-long strings return `INPUT_TOO_LARGE` 413, not the "422 mapped to `INVALID_INPUT`" the contract describes for validation errors; wrong media types and sizes use 413/415.
6. **Unused request fields.** `POST /analyze/text` accepts `language` but ignores it; the UI never sends `context_text` to `/analyze/url`, and URL-only analysis never calls Gemini.
7. **Language list.** `/meta.languages` returns only `en` and `hi` (authored Relay languages), but the UI's Relay dropdown uses a fixed six-language list (`en, hi, te, ta, bn, mr`); choosing one of the other four returns English with a "has not been reviewed" note. This matches the contract's "fallback to `en` with `translation_note`", but the dropdown suggests more than is delivered.
8. **Deployment guide vs config.** `docs/DEPLOYMENT.md` lists a subset of variables (`RATE_LIMIT_ENABLED`, `LOG_LEVEL`, etc.); the code supports more (section 9.1). `.env.example` omits several tunables.
9. **Task wording.** The case called "Upfront Job Fee" in the brief is titled "The Upfront Job Fee" in the UI (similarly "The Account Suspension Alert", "The Delivery Fee Trap"); ids are as in 2.9.
10. **QA numbers vs current UI.** The recorded axe/E2E results predate the redesign (section 8.5); the manual accessibility checklist has 0 of 29 items ticked.
