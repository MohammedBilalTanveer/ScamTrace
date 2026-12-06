/**
 * Live-mode only (E2E_MODE=live): real backend, real Gemini. Exercises vision OCR with a real
 * screenshot that contains text. Skipped in mock mode. Synthetic content only.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import { MODE } from '../fixtures/api';
import { ui } from '../fixtures/selectors';

test.skip(MODE !== 'live', 'live-only');

test('with the real backend up, /meta parses and no "service unreachable" notice or wake-up card appears', async ({ page }) => {
  await page.goto('/investigate');
  // The page shows the backend's own provider disclosure once /meta has been parsed.
  await page.waitForResponse((r) => r.url().includes('/api/v1/meta') && r.ok());
  await page.waitForTimeout(2_500); // past the wake-up card delay and any parse failure
  await expect(page.getByText(/could not reach the analysis service/i)).toHaveCount(0);
  await expect(page.locator('.wake-card')).toHaveCount(0);
});

test('real screenshot with text: OCR extracts it and the report flags it with grounded evidence', async ({ page, request }) => {
  // OCR needs a configured AI provider; in rules-only (degraded_demo) mode this is NOT RUN, not a failure.
  const apiBase = process.env.E2E_API_URL ?? 'http://localhost:8000';
  const meta = await (await request.get(`${apiBase}/api/v1/meta`)).json();
  test.skip(!meta?.features?.ocr, 'backend has no AI provider configured (features.ocr=false): OCR not testable');
  const png = readFileSync(join(__dirname, '../fixtures/scam_screenshot.png'));
  const apiResponse = page.waitForResponse((r) => r.url().includes('/api/v1/analyze/image'), { timeout: 90_000 });
  await page.goto('/investigate');
  await ui.modeTab(page, 'image').click();
  await ui.fileInput(page).setInputFiles({ name: 'screenshot.png', mimeType: 'image/png', buffer: png });
  await ui.analyseButton(page).click();
  const resp = await apiResponse;
  const status = resp.status();
  const body = await resp.json();
  await expect(ui.verdict(page).or(ui.alert(page))).toBeVisible({ timeout: 30_000 });
  test.info().annotations.push({ type: 'api', description: `status=${status} method=${body?.extraction?.method} verdict=${body?.verdict} llm_used=${body?.engine?.llm_used}` });
  expect(status).toBe(200);
  expect(body.extraction.method).toBe('ocr_gemini_vision');
  expect(String(body.extraction.text).toLowerCase()).toMatch(/otp|blocked|kyc/);
  expect(['suspicious', 'high_risk']).toContain(body.verdict);
  for (const f of body.findings) {
    const ev = f.evidence;
    if (ev && ev.start !== null) expect(body.extraction.text.slice(ev.start, ev.end)).toBe(ev.quote);
  }
  // the report shows the extracted text as plain text, and no raw image/base64 is persisted in storage
  const stored = await page.evaluate(() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }));
  expect(stored).not.toMatch(/iVBOR|data:image/);
});
