/** Browser-side XSS: hostile text must render as inert text (Decoder Lens, report, errors). */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { expect, test } from '@playwright/test';
import { MODE, SCAM_TEXT, analysisFor, mockApi } from '../fixtures/api';
import { submitText } from '../fixtures/selectors';

const payloads: string[] = JSON.parse(readFileSync(join(__dirname, '../../security/corpora/xss.json'), 'utf8')).payloads;

for (const [i, payload] of payloads.entries()) {
  test(`xss payload ${i + 1} renders as inert text`, async ({ page }) => {
    const dialogs: string[] = [];
    page.on('dialog', async (d) => {
      dialogs.push(d.message());
      await d.dismiss();
    });
    // In mock mode make the "backend" echo the payload as evidence, the worst case for the Decoder Lens.
    await mockApi(page, {
      analyze: (route, text) =>
        route.fulfill({
          status: 200, contentType: 'application/json',
          body: JSON.stringify({
            ...analysisFor(SCAM_TEXT),
            summary: payload,
            findings: [{
              id: 'finding_x', category: 'upfront_payment', severity: 'high', confidence: 'high', title: payload,
              explanation: payload, evidence: { quote: payload, start: null, end: null, source: 'user_text' },
              recommended_action: payload, source: 'llm_contextual',
            }],
            extraction: { method: 'direct_text', complete: true, text, truncated: false, notes: [] },
          }),
        }),
    });
    await submitText(page, payload);
    await page.waitForTimeout(MODE === 'mock' ? 800 : 4000);
    if (MODE === 'mock') {
      // prove the hostile string actually reached the DOM as visible text (otherwise the test proves nothing)
      await expect(page.locator('main')).toContainText(payload.slice(0, 15));
    }
    const result = await page.evaluate(() => ({
      flag: (window as unknown as { __xss?: number }).__xss,
      injectedScripts: document.querySelectorAll('main script, [id="root"] script').length,
      injectedImgs: document.querySelectorAll('img[src="x"]').length,
      injectedIframes: document.querySelectorAll('main iframe, #root iframe').length,
      inlineHandlers: document.querySelectorAll('[onerror],[onload],[onclick]').length,
      jsLinks: Array.from(document.querySelectorAll('a[href]')).filter((a) => /^\s*javascript:/i.test(a.getAttribute('href') ?? '')).length,
    }));
    expect(dialogs, 'no alert/confirm/prompt dialog fired').toEqual([]);
    expect(result.flag).toBeUndefined();
    expect(result.injectedScripts).toBe(0);
    expect(result.injectedImgs).toBe(0);
    expect(result.injectedIframes).toBe(0);
    expect(result.inlineHandlers).toBe(0);
    expect(result.jsLinks).toBe(0);
  });
}
