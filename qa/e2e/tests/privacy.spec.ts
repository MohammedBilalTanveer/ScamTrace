/** Privacy: submitted content must not leak into URL, storage, console, or third-party requests. */
import { expect, test } from '@playwright/test';
import { MODE, mockApi } from '../fixtures/api';
import { submitText, ui } from '../fixtures/selectors';

const SECRET = 'ZQ-PRIVACY-CANARY-4417';
const TEXT = `Your account is blocked. Pay a refundable registration fee of Rs 499 and share OTP 482913. Ref ${SECRET}. Offer valid only today.`;

test('submitted text never appears in URL, storage, console, or non-API requests', async ({ page }) => {
  await mockApi(page);
  const consoleLines: string[] = [];
  const foreign: string[] = [];
  page.on('console', (m) => consoleLines.push(m.text()));
  page.on('request', (r) => {
    const u = new URL(r.url());
    const apiHost = new URL(process.env.E2E_API_URL ?? 'http://localhost:8000').host;
    const own = new URL(page.url() === 'about:blank' ? (process.env.E2E_BASE_URL ?? 'http://localhost:5173') : page.url()).host;
    if (u.host !== own && u.host !== apiHost && u.protocol.startsWith('http')) foreign.push(r.url());
    if (!u.pathname.includes('/api/v1/') && (r.postData() ?? '').includes(SECRET)) foreign.push(`body leak -> ${r.url()}`);
    if (r.url().includes(SECRET) || r.url().includes('482913')) foreign.push(`url leak -> ${r.url()}`);
  });

  await submitText(page, TEXT);
  await expect(ui.verdict(page).or(ui.alert(page))).toBeVisible({ timeout: 45_000 });

  expect(page.url()).not.toContain(SECRET);
  expect(decodeURIComponent(page.url())).not.toContain('registration fee');
  const stored = await page.evaluate(async () => {
    const dbs = (indexedDB as unknown as { databases?: () => Promise<{ name?: string }[]> }).databases;
    return JSON.stringify({ l: { ...localStorage }, s: { ...sessionStorage }, cookies: document.cookie, idb: dbs ? await dbs.call(indexedDB) : [] });
  });
  expect(stored).not.toContain(SECRET);
  expect(stored).not.toContain('482913');
  expect(consoleLines.join('\n')).not.toContain(SECRET);
  expect(foreign, 'no requests to third-party hosts (analytics etc.)').toEqual([]);
  test.info().annotations.push({ type: 'mode', description: MODE });
});

test('reload after analysis does not restore submitted content', async ({ page }) => {
  await mockApi(page);
  await submitText(page, TEXT);
  await expect(ui.verdict(page).or(ui.alert(page))).toBeVisible({ timeout: 45_000 });
  await page.reload();
  await expect(page.getByText(SECRET)).toHaveCount(0);
});
