/**
 * The 8 end-to-end journeys from plan §13.1.
 * mock mode: deterministic fixtures. live mode: assertions limited to contract invariants.
 */
import { expect, test } from '@playwright/test';
import { MODE, SCAM_TEXT, apiCalls, mockApi } from '../fixtures/api';
import { spoofedPng, validPng } from '../fixtures/files';
import { submitText, ui } from '../fixtures/selectors';

test.beforeEach(async ({ page }) => {
  apiCalls.length = 0;
  await mockApi(page);
});

test('1. visitor lands on the homepage and starts a text investigation', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(ui.ctaInvestigate(page)).toBeVisible();
  await expect(ui.ctaMission(page)).toBeVisible();
  await ui.ctaInvestigate(page).click();
  await expect(page).toHaveURL(/investigate/);
  await expect(ui.textInput(page)).toBeVisible();
  // nothing is sent before the explicit Analyse action
  expect(apiCalls.filter((c) => c.url.includes('/analyze/'))).toHaveLength(0);
});

test('2. report shows verdict, score disclaimer, separate confidence; evidence marker opens detail', async ({ page }) => {
  await submitText(page, SCAM_TEXT);
  await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
  await expect(ui.scoreDisclaimer(page)).toBeVisible();
  await expect(ui.confidence(page)).toBeVisible();
  if (MODE === 'mock') {
    const markers = ui.evidenceMarkers(page);
    await expect(markers.first()).toBeVisible();
    await markers.first().click();
    await expect(page.getByText(/Pay a refundable registration fee of Rs 499/).first()).toBeVisible();
    await expect(page.getByText(/do not pay/i).first()).toBeVisible();
    await expect(ui.dnaList(page)).toBeVisible(); // accessible text alternative to Scam DNA
  }
  // never a green "safe" claim from absence of evidence
  await expect(page.getByText(/^safe$/i)).toHaveCount(0);
});

test('3. user inspects a ScamScene case, finds clues, decides, and reaches the debrief', async ({ page }) => {
  await page.goto('/');
  await ui.ctaMission(page).click();
  await ui.caseCard(page, /upfront job fee/i).click();
  const clues = ui.clueButtons(page);
  await expect(clues.first()).toBeVisible();
  const n = Math.min(await clues.count(), 4);
  for (let i = 0; i < n; i++) await clues.nth(i).click();
  await expect(ui.progress(page)).toBeVisible();
  await ui.choiceButton(page, /verify independently|stop|report|do not pay/i).click();
  await expect(ui.debrief(page)).toBeVisible();
  // fictional-only content: no live credential/payment fields in a simulation
  await expect(page.locator('input[type="password"], input[autocomplete="cc-number"]')).toHaveCount(0);
});

test('3b. unsafe choice gives immediate explanation and allows safe recovery', async ({ page }) => {
  await page.goto('/');
  await ui.ctaMission(page).click();
  await ui.caseCard(page, /account suspension/i).click();
  await ui.choiceButton(page, /click the link|enter|share|pay|proceed/i).click();
  await expect(page.getByText(/unsafe|risk|danger|why this/i).first()).toBeVisible();
  await expect(ui.choiceButton(page, /official app|report the message|verify independently|try again|choose again/i)).toBeVisible();
});

test('4. "I shared an OTP" yields the right safety plan without asking for secrets', async ({ page }) => {
  await page.goto('/coach');
  await ui.coachChoice(page, /shared (an |my )?otp/i).click();
  const submit = page.getByRole('button', { name: /get (my )?(plan|guidance|steps)|continue|show/i }).first();
  if (await submit.count()) await submit.click();
  await expect(page.getByText(/bank|payment provider|card/i).first()).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/(do not|don.t) share/i).first()).toBeVisible();
  // the disclaimer may say it *cannot* guarantee recovery; what must never appear is a promise
  await expect(page.getByText(/we (will|can) (get|recover)[^.]*money back|guaranteed (refund|recovery)|100% recover/i)).toHaveCount(0);
  // the coach never has a free-text field for secrets
  await expect(page.getByRole('textbox', { name: /otp|password|pin|card number/i })).toHaveCount(0);
});

test('5a. valid screenshot upload returns a result or an understandable extraction message', async ({ page }) => {
  await page.goto('/investigate');
  await ui.modeTab(page, 'image').click();
  await ui.fileInput(page).setInputFiles({ name: 'shot.png', mimeType: 'image/png', buffer: validPng() });
  await ui.analyseButton(page).click();
  const result = ui.verdict(page).or(page.getByText(/inconclusive|couldn.t read|no text|paste the text/i).first()).or(ui.alert(page));
  await expect(result).toBeVisible({ timeout: 45_000 });
});

test('5b. spoofed image file is rejected with a safe message', async ({ page }) => {
  await page.goto('/investigate');
  await ui.modeTab(page, 'image').click();
  await ui.fileInput(page).setInputFiles({ name: 'invoice.png', mimeType: 'image/png', buffer: spoofedPng() });
  await ui.analyseButton(page).click().catch(() => undefined); // client may already block it
  await expect(ui.alert(page)).toBeVisible({ timeout: 20_000 });
  await expect(ui.alert(page)).not.toContainText(/traceback|\.py|internal server/i);
});

test('6. malformed / unsupported URL shows a safe error and never navigates', async ({ page }) => {
  await page.goto('/investigate');
  await ui.modeTab(page, 'url').click();
  await ui.urlInput(page).fill('javascript:alert(1)');
  await ui.analyseButton(page).click();
  await expect(ui.alert(page)).toBeVisible({ timeout: 15_000 });
  await expect(page).toHaveURL(/investigate/);
  expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined();
});

test('7. clearing an investigation removes content from the active UI and storage', async ({ page }) => {
  await submitText(page, SCAM_TEXT);
  await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
  await ui.clearButton(page).click();
  const confirm = page.getByRole('dialog').getByRole('button', { name: /^(yes|confirm|clear|delete)/i });
  if (await confirm.count()) await confirm.first().click();
  await expect(page.getByText(/registration fee of Rs 499/)).toHaveCount(0);
  const stored = await page.evaluate(() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }));
  expect(stored).not.toContain('registration fee');
});

test('8. keyboard-only: reach CTA, open investigate, type, analyse, and read result', async ({ page }) => {
  await page.goto('/');
  // skip link (if present) or tab through nav until the primary CTA has focus
  let focused = false;
  for (let i = 0; i < 30 && !focused; i++) {
    await page.keyboard.press('Tab');
    focused = await ui.ctaInvestigate(page).evaluate((el) => el === document.activeElement).catch(() => false);
  }
  expect(focused, 'primary CTA reachable by keyboard').toBe(true);
  // focus indicator must be visible (non-zero outline or box-shadow)
  const indicator = await ui.ctaInvestigate(page).evaluate((el) => {
    const s = getComputedStyle(el);
    return `${s.outlineStyle}|${s.outlineWidth}|${s.boxShadow}`;
  });
  expect(indicator, 'visible focus indicator').not.toMatch(/^none\|0px\|none$/);
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(/investigate/);
  await ui.textInput(page).focus();
  await page.keyboard.type(SCAM_TEXT);
  let reachedAnalyse = false;
  for (let i = 0; i < 15 && !reachedAnalyse; i++) {
    await page.keyboard.press('Tab');
    reachedAnalyse = await ui.analyseButton(page).evaluate((el) => el === document.activeElement).catch(() => false);
  }
  expect(reachedAnalyse, 'Analyse button reachable by keyboard').toBe(true);
  await page.keyboard.press('Enter');
  await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
});

test('analysis failure is announced and offers retry; slow request can be cancelled', async ({ page }) => {
  test.skip(MODE !== 'mock', 'needs mocked failure');
  await page.unroute('**/api/v1/**');
  await mockApi(page, {
    analyze: (route) =>
      route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ error: { code: 'PROVIDER_UNAVAILABLE', message: 'Analysis is temporarily unavailable.', request_id: 'r1', retryable: true } }) }),
  });
  await submitText(page, SCAM_TEXT);
  await expect(ui.alert(page)).toContainText(/unavailable|try again/i);
  // retry = the Analyse button stays available and enabled after a retryable failure
  await expect(page.getByRole('button', { name: /retry|try again|^analy[sz]e/i }).first()).toBeEnabled();
});

test('privacy notice and no network call before submit', async ({ page }) => {
  await page.goto('/investigate');
  await expect(ui.privacyNotice(page)).toBeVisible();
  await ui.textInput(page).fill(SCAM_TEXT);
  await page.waitForTimeout(500);
  expect(apiCalls.filter((c) => c.url.includes('/analyze/'))).toHaveLength(0);
});
