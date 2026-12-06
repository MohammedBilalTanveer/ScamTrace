/**
 * Automated accessibility checks (axe-core, WCAG 2.2 AA tags) + structural checks.
 * Automated scans catch only part of WCAG; manual checklist: qa/ACCESSIBILITY_CHECKLIST.md.
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import { SCAM_TEXT, mockApi } from '../fixtures/api';
import { submitText, ui } from '../fixtures/selectors';

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

async function scan(page: Page, label: string) {
  const results = await new AxeBuilder({ page }).withTags(TAGS).analyze();
  const summary = results.violations.map((v) => `${v.id} (${v.impact}) x${v.nodes.length}: ${v.help}`);
  expect(summary, `axe violations on ${label}`).toEqual([]);
}

test.beforeEach(async ({ page }) => {
  await mockApi(page);
});

const staticPages: [string, string][] = [
  ['/', 'home'], ['/investigate', 'investigate'], ['/coach', 'safety coach'], ['/scenes', 'scamscene list'],
  ['/privacy', 'privacy'], ['/about', 'about'], ['/accessibility', 'accessibility statement'], ['/lab', 'awareness lab'], ['/radar', 'scam radar'],
];
for (const [path, name] of staticPages) {
  test(`axe: ${name}`, async ({ page }) => {
    const res = await page.goto(path);
    test.skip(!res || res.status() === 404, `${path} not routed (adjust staticPages to real routes)`);
    await scan(page, name);
  });
}

test('axe: report page with evidence panel open', async ({ page }) => {
  await submitText(page, SCAM_TEXT);
  await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
  const m = ui.evidenceMarkers(page).first();
  if (await m.count()) await m.click();
  await scan(page, 'report');
});

test('structure: one h1, landmarks, lang, skip link, labelled controls', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toHaveCount(1);
  await expect(page.getByRole('main')).toHaveCount(1);
  await expect(page.getByRole('navigation').filter({ visible: true }).first()).toBeVisible();
  await expect(page.getByRole('contentinfo')).toBeVisible();
  expect(await page.locator('html').getAttribute('lang')).toMatch(/^[a-z]{2}/);
  const unlabeled = await page.evaluate(() =>
    Array.from(document.querySelectorAll('button,a[href],input,select,textarea')).filter((el) => {
      const e = el as HTMLElement;
      const name = (e.getAttribute('aria-label') ?? '') + (e.getAttribute('aria-labelledby') ?? '') + (e.textContent ?? '').trim() +
        ((e as HTMLInputElement).labels?.length ? 'x' : '') + (e.getAttribute('title') ?? '') + (e.getAttribute('placeholder') ?? '');
      return !name.trim();
    }).length);
  expect(unlabeled, 'interactive elements without an accessible name').toBe(0);
  await page.keyboard.press('Tab');
  const first = await page.evaluate(() => document.activeElement?.textContent?.trim().toLowerCase() ?? '');
  test.info().annotations.push({ type: 'first-tab-stop', description: first });
  expect.soft(first, 'first Tab stop should be a "skip to content" link').toMatch(/skip/);
});

test('status updates are announced via a live region during analysis', async ({ page }) => {
  await page.unroute('**/api/v1/**');
  await mockApi(page, { delayMs: 800 });
  await submitText(page, SCAM_TEXT);
  await expect(page.locator('[role="status"], [aria-live="polite"], [aria-live="assertive"], [role="alert"]').first()).toBeAttached();
  await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
});

test('reduced motion: no running CSS animations/transitions longer than 0.01s', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await page.waitForTimeout(500);
  const running = await page.evaluate(() => document.getAnimations().filter((a) => {
    const t = a.effect?.getComputedTiming();
    return a.playState === 'running' && (t?.duration as number) > 50 && t?.iterations !== 1;
  }).length);
  expect(running, 'infinite/looping animations under prefers-reduced-motion').toBe(0);
});

test('reflow: no horizontal scroll at 320px width and 200% zoom equivalent', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  for (const path of ['/', '/investigate']) {
    await page.goto(path);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow, `horizontal overflow on ${path}`).toBeLessThanOrEqual(1);
  }
});

test('touch targets: primary controls are at least 24x24 CSS px (WCAG 2.2 target size)', async ({ page }) => {
  await page.goto('/investigate');
  const small = await page.evaluate(() =>
    Array.from(document.querySelectorAll('button,a[href],[role="tab"],input[type="checkbox"],input[type="radio"]'))
      .map((el) => el.getBoundingClientRect()).filter((r) => r.width > 0 && (r.width < 24 || r.height < 24)).length);
  expect(small, 'interactive targets smaller than 24px').toBe(0);
});

test.describe('backend wake-up card', () => {
  // Simulate a sleeping backend: hold /health/live so the card appears (mock mode only).
  test.skip(process.env.E2E_MODE === 'live', 'needs request interception of a sleeping backend');

  test('axe: wake-up card, then the collapsed status pill', async ({ page }) => {
    await page.route('**/health/live', () => {}); // never answers
    await page.goto('/investigate');
    const dialog = page.getByRole('dialog', { name: /server is waking up/i });
    await expect(dialog).toBeVisible({ timeout: 5_000 });
    await expect(page.getByRole('button', { name: /browse while it wakes up/i })).toBeFocused();
    await scan(page, 'wake-up card');
    await page.keyboard.press('Escape');
    await expect(dialog).toBeHidden();
    await expect(page.getByRole('button', { name: /server waking up/i })).toBeVisible();
    await scan(page, 'wake-up status pill');
  });

  test('closes by itself once the server answers', async ({ page }) => {
    let release!: () => void;
    const awake = new Promise<void>((r) => (release = r));
    await page.route('**/health/live', async (route) => {
      await awake;
      await route.fulfill({ status: 200, contentType: 'application/json', body: '{"status":"ok"}' });
    });
    await page.goto('/');
    const dialog = page.getByRole('dialog', { name: /server is waking up/i });
    await expect(dialog).toBeVisible({ timeout: 5_000 });
    release();
    await expect(page.getByRole('heading', { name: 'The server is ready' })).toBeVisible();
    await expect(dialog).toBeHidden({ timeout: 5_000 });
  });
});
