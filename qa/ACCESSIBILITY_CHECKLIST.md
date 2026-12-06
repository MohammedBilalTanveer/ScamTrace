# Manual accessibility checklist (WCAG 2.2 AA target)

Automated axe scans (`qa/e2e/tests/a11y.spec.ts`) cover only a subset. Tick each item **only after doing it**; record who/when/what in `qa/REPORT.md`.

## Keyboard
- [ ] Every page: Tab order follows visual order; no keyboard traps (incl. dialogs, evidence panel, ScamScene board).
- [ ] First Tab stop is a "Skip to main content" link and it works.
- [ ] Input-mode tabs: arrow keys move between tabs; Enter/Space activates.
- [ ] Decoder Lens: markers reachable; next/previous finding by keyboard; Esc closes detail panel and returns focus to the marker.
- [ ] ScamScene: clues, hints, choices, replay, next case all operable without a mouse.
- [ ] Focus never lost after analysis completes, error appears, or Clear is pressed (focus moves to a sensible element).
- [ ] Visible focus indicator on every control, ≥3:1 contrast against adjacent colours (2.4.11/2.4.13).

## Screen reader (NVDA/VoiceOver/TalkBack — record which)
- [ ] Landmarks + one `h1` per page; heading order not skipped.
- [ ] Analysis progress, completion, partial result and errors are announced (live region), without announcing twice.
- [ ] Risk is conveyed in text ("High risk") not only colour/icon; confidence announced separately.
- [ ] Evidence markers announce category, severity and the quoted text; selected state announced.
- [ ] Scam DNA exposed as an ordered list with stage names and certainty (supported vs inferred).
- [ ] ScamScene progress ("2 of 4 clues found") announced when a clue is found.
- [ ] Images/icons: decorative hidden, meaningful have text alternatives; evidence board has a text alternative.
- [ ] Language changes (`lang`) set for translated Family Relay output.

## Visual
- [ ] Text contrast ≥4.5:1 (≥3:1 large text, UI components, focus rings) in default and any alternate theme — check amber-on-navy specifically.
- [ ] 200% zoom and 400% reflow (320 CSS px): no loss of content, no horizontal scroll (except data tables).
- [ ] Browser text-size increase to 200% only: nothing clipped or overlapping.
- [ ] Windows High Contrast / forced-colors: controls and markers still distinguishable.
- [ ] `prefers-reduced-motion: reduce` removes non-essential animation (Scam DNA animation, transitions) with no loss of information.
- [ ] No content flashes more than 3 times/second.

## Internationalisation (v1.1: en, hi, kn; unreviewed catalogs are beta)
- [ ] `<html lang>` updates dynamically when the UI language changes (en -> hi -> kn) and on reload; verified in DevTools, not only by the e2e check.
- [ ] Content in a different language than the page (report text rendered in `rendered_language`, evidence quotes in the original script, Family Relay output, language names in the selector) carries its own `lang` attribute (WCAG 3.1.2). Mixed-language quotes (kn+en, hi+en) use the dominant script's `lang`.
- [ ] Language selector: accessible name says "language" (and the native word); each option is labelled in its own script (English / हिन्दी / ಕನ್ನಡ) with `lang` on the option; current value is exposed; works with keyboard only; does not trigger a context change on focus.
- [ ] Selector change is announced politely (live region, or focus kept on the control with the new value read out); focus is not lost and the page is not reloaded; checked with NVDA and VoiceOver/TalkBack for Hindi and Kannada voices, or the gap is recorded honestly.
- [ ] UI language, input language and report language controls have different, unambiguous labels and help text; translation notices (unreviewed / partial / fallback / ai_assisted) are text, not colour only, and are announced when the report appears.
- [ ] Native-script fonts: Devanagari and Kannada render without tofu boxes, broken conjuncts (e.g. ಕ್ಷ, ಸ್ತ್ರ, क्ष, ज्ञ) or clipped matras at 100%, 200% and with the OS minimum font; line-height is large enough for Indic ascenders/descenders; fonts are self-hosted or same-origin (no third-party font request leaking visits).
- [ ] No letter-spacing, `text-transform: uppercase` or justified text applied to Indic scripts; no ellipsis truncation that cuts a grapheme cluster.
- [ ] Forced-colors / Windows High Contrast: language control, translation notice, evidence markers and focus rings remain visible in hi and kn (longer strings must not hide the state indicator).
- [ ] 400% zoom / 320 CSS px reflow in hi and kn: no horizontal scroll or overlap (Indic strings are often longer than English); mobile menu and language control stay reachable; Escape closes the menu and returns focus to its button.
- [ ] Text-spacing override (WCAG 1.4.12 bookmarklet) in hi and kn: nothing clipped.
- [ ] Dates, numbers and currency follow the locale consistently (Indic numerals only if intentionally chosen) and the screen reader reads them correctly.
- [ ] Voice input / IME: Hindi and Kannada keyboards can type into the message box; combining sequences are not broken by input handlers; paste preserves ZWJ/ZWNJ.

## Cognitive / content
- [ ] Plain-language wording; error messages say what happened and what to do; no blame ("you should have…").
- [ ] No timers or countdowns in ScamScene/Awareness Lab; hints never block progress.
- [ ] Consistent navigation and help location (3.2.3, 3.2.6); redundant entry avoided (3.3.7).
- [ ] Authentication not required for any core flow (3.3.8) — guest use works.

## Mobile
- [ ] 360×640 and 390×844 portrait and landscape: all flows complete.
- [ ] Targets ≥24×24 CSS px (2.5.8); recommend ≥44px for primary actions.
- [ ] Drag-and-drop upload has a keyboard/tap alternative (2.5.7).
- [ ] Web Share / clipboard fallbacks work when permission denied or API missing.
