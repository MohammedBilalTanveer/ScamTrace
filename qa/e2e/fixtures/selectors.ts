/**
 * SINGLE place where the specs bind to the UI. Selectors use accessible roles/names only
 * (no CSS/test-ids), so they double as an accessibility check. If the frontend uses different
 * wording, adjust the regexes here — nothing else. Items marked ASSUMPTION need confirming
 * against the built UI.
 */
import type { Locator, Page } from '@playwright/test';

export const ui = {
  // Landing (plan §3.1): two CTAs
  ctaInvestigate: (p: Page): Locator => p.getByRole('link', { name: /investigate something suspicious|i have something suspicious/i }).first(),
  ctaMission: (p: Page): Locator => p.getByRole('link', { name: /60-second mission|test my skills|try a .*mission/i }).first(),
  // Investigate page
  modeTab: (p: Page, mode: 'text' | 'url' | 'email' | 'image'): Locator =>
    p.getByRole('tab', { name: new RegExp(mode === 'image' ? 'screenshot|image|upload' : mode === 'url' ? 'url|link|web address' : mode, 'i') }).first(),
  // Language-independent fallbacks (#in-text, submit button, .verdict-panel) keep these working when the UI is in hi/kn.
  textInput: (p: Page): Locator => p.locator('#in-text').or(p.getByRole('textbox', { name: /message|text|paste|suspicious content/i })).first(),
  urlInput: (p: Page): Locator => p.getByRole('textbox', { name: /url|link|web address/i }).first(),
  fileInput: (p: Page): Locator => p.locator('input[type="file"]').first(), // file inputs have no reliable role
  analyseButton: (p: Page): Locator => p.locator('form button[type="submit"]').or(p.getByRole('button', { name: /^analy[sz]e|investigate$|check (this|it)/i })).first(),
  clearButton: (p: Page): Locator => p.getByRole('button', { name: /clear( this)?( investigation| analysis| input)?|delete/i }).first(),
  privacyNotice: (p: Page): Locator => p.getByText(/not (stored|saved|retained)|privacy/i).first(),
  // Report (plan §3.3)
  verdict: (p: Page): Locator => p.locator('.verdict-panel').or(p.getByText(/high risk|suspicious/i)).first(),
  scoreDisclaimer: (p: Page): Locator => p.getByText(/indicator score|not a probability/i).first(),
  confidence: (p: Page): Locator => p.getByText(/confidence/i).first(),
  evidenceMarkers: (p: Page): Locator => p.getByRole('button', { name: /evidence|marker|finding/i }), // ASSUMPTION: markers are buttons
  evidencePanel: (p: Page): Locator => p.getByRole('region', { name: /evidence|finding|detail/i }).first(),
  dnaList: (p: Page): Locator => p.getByRole('region', { name: /scam dna|attack sequence|timeline/i }).getByRole('list').first(),
  alert: (p: Page): Locator => p.getByRole('alert').first(),
  status: (p: Page): Locator => p.getByRole('status').first(),
  // Safety Coach
  coachChoice: (p: Page, re: RegExp): Locator => p.getByRole('radio', { name: re }).or(p.getByRole('button', { name: re })).first(),
  // ScamScene
  caseCard: (p: Page, re: RegExp): Locator => p.getByRole('link', { name: re }).or(p.getByRole('button', { name: re })).first(),
  clueButtons: (p: Page): Locator => p.getByRole('button', { name: /inspect clue|clue/i }),
  progress: (p: Page): Locator => p.getByText(/\d+\s*\/\s*\d+\s*clues?|clues? found/i).first(),
  choiceButton: (p: Page, re: RegExp): Locator => p.getByRole('button', { name: re }).or(p.getByRole('radio', { name: re })).first(),
  debrief: (p: Page): Locator => p.getByRole('heading', { name: /debrief/i }).first(),

  // ---- i18n (v1.1). ASSUMPTIONS: the UI language control is a labelled <select> OR a button that opens a
  // menu/listbox of options; its accessible name contains "language" (or the native word for it in hi/kn).
  // The input-language and report-language controls are separate labelled comboboxes (<select> or ARIA combobox).
  uiLanguage: (p: Page): Locator =>
    p.getByRole('combobox', { name: /^(ui |site |interface |display )?language$|^language$|भाषा|ಭಾಷೆ/i })
      .or(p.getByRole('button', { name: /^(ui |site |interface |display )?language\b|भाषा|ಭಾಷೆ/i })).first(),
  inputLanguage: (p: Page): Locator =>
    p.locator('#in-lang').or(p.getByRole('combobox', { name: /input language|language of (the )?(message|text|content)|message language|content language/i })).first(),
  reportLanguage: (p: Page): Locator =>
    p.locator('#out-lang').or(p.getByRole('combobox', { name: /report language|response language|explain(ed)? in|show (the )?report in|explanation language/i })).first(),
  /** Visible notice for unreviewed / partial / fallback / ai_assisted translations. */
  translationNotice: (p: Page): Locator =>
    p.getByText(/not (yet )?(been )?(reviewed|verified|checked)|unreviewed|draft translation|translated automatically|shown in english|english (is )?shown|ai[- ]assisted|translation (may|might|is)/i).first(),
  /** Home page: opens a fictional sample without calling the API. ASSUMPTION: a link or button. */
  homeSample: (p: Page): Locator =>
    p.getByRole('button', { name: /(try|see|view|open|show)( an?| the)? (sample|example|demo)|sample (message|scam|report)/i })
      .or(p.getByRole('link', { name: /(try|see|view|open|show)( an?| the)? (sample|example|demo)|sample (message|scam|report)/i })).first(),
  fictionalMarker: (p: Page): Locator => p.getByText(/fictional|sample|example|demo/i).first(),
  /** Mobile navigation toggle ("Menu"); ASSUMPTION: a button with aria-expanded controlling the nav. */
  menuButton: (p: Page): Locator => p.getByRole('button', { name: /^(open |close |toggle )?(main )?(menu|navigation)/i }).first(),
  // Primary site navigation (header on desktop, drawer on mobile); footer navs are separate landmarks.
  navigation: (p: Page): Locator => p.getByRole('navigation', { name: /^primary$|मुख्य|ಮುಖ್ಯ/i }).first(),
};

/** Native labels used by the UI language control (the control must show languages in their own script). */
export const NATIVE_LABEL: Record<'en' | 'hi' | 'kn', RegExp> = { en: /english/i, hi: /हिन्दी|हिंदी|hindi/i, kn: /ಕನ್ನಡ|kannada/i };
export const SCRIPT_RE: Record<'hi' | 'kn', RegExp> = { hi: /\p{Script=Devanagari}/u, kn: /\p{Script=Kannada}/u };

/** Choose a UI language whether the control is a <select> or a menu button. */
export async function chooseUiLanguage(page: Page, lang: 'en' | 'hi' | 'kn'): Promise<void> {
  const control = ui.uiLanguage(page);
  await control.waitFor({ state: 'visible' });
  const tag = await control.evaluate((el) => el.tagName.toLowerCase());
  if (tag === 'select') {
    const options = await control.locator('option').evaluateAll((os) => os.map((o) => ({ v: (o as HTMLOptionElement).value, t: o.textContent ?? '' })));
    const hit = options.find((o) => o.v === lang || NATIVE_LABEL[lang].test(o.t));
    if (!hit) throw new Error(`no <option> for ${lang}`);
    await control.selectOption(hit.v);
    return;
  }
  await control.click();
  const option = page.getByRole('option', { name: NATIVE_LABEL[lang] })
    .or(page.getByRole('menuitemradio', { name: NATIVE_LABEL[lang] }))
    .or(page.getByRole('menuitem', { name: NATIVE_LABEL[lang] }))
    .or(page.getByRole('radio', { name: NATIVE_LABEL[lang] }))
    .or(page.getByRole('button', { name: NATIVE_LABEL[lang] })).first();
  await option.click();
}

/** Select an option on a labelled combobox (<select> or ARIA) by value/label regex. */
export async function chooseOption(page: Page, control: Locator, value: string, label: RegExp): Promise<void> {
  const tag = await control.evaluate((el) => el.tagName.toLowerCase());
  if (tag === 'select') {
    await control.selectOption(value);
    return;
  }
  await control.click();
  await page.getByRole('option', { name: label }).first().click();
}

export async function submitText(page: Page, text: string): Promise<void> {
  await page.goto('/investigate');
  const tab = ui.modeTab(page, 'text');
  if (await tab.count()) await tab.click();
  await ui.textInput(page).fill(text);
  await ui.analyseButton(page).click();
}
