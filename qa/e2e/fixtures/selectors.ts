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
  textInput: (p: Page): Locator => p.getByRole('textbox', { name: /message|text|paste|suspicious content/i }).first(),
  urlInput: (p: Page): Locator => p.getByRole('textbox', { name: /url|link|web address/i }).first(),
  fileInput: (p: Page): Locator => p.locator('input[type="file"]').first(), // file inputs have no reliable role
  analyseButton: (p: Page): Locator => p.getByRole('button', { name: /^analy[sz]e|investigate$|check (this|it)/i }).first(),
  clearButton: (p: Page): Locator => p.getByRole('button', { name: /clear( this)?( investigation| analysis| input)?|delete/i }).first(),
  privacyNotice: (p: Page): Locator => p.getByText(/not (stored|saved|retained)|privacy/i).first(),
  // Report (plan §3.3)
  verdict: (p: Page): Locator => p.getByText(/high risk|suspicious/i).first(),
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
};

export async function submitText(page: Page, text: string): Promise<void> {
  await page.goto('/investigate');
  const tab = ui.modeTab(page, 'text');
  if (await tab.count()) await tab.click();
  await ui.textInput(page).fill(text);
  await ui.analyseButton(page).click();
}
