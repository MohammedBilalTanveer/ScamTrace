/**
 * i18n / multilingual specs for the v1.1 upgrade (docs/API_CONTRACT.md section 8).
 *
 * STATUS: PENDING INTEGRATION. Written against the planned UI before the redesigned frontend is merged;
 * they type-check but have NOT been run against a real build. Expect selector adjustments in
 * fixtures/selectors.ts (the single binding point) rather than changes here.
 *
 * ASSUMPTIONS about the new UI (all English accessible-name regexes, see selectors.ts):
 *  A1. A UI-language control is reachable on every page (header, or inside the mobile menu) whose accessible
 *      name contains "language" (or the native word for it); options are labelled in their own script
 *      (English / हिन्दी / ಕನ್ನಡ).
 *  A2. UI locale is stored ONLY in localStorage['scamtrace.locale'] (value starts with the language code);
 *      nothing is written to sessionStorage, cookies or the URL for it.
 *  A3. The Investigate form has two distinct labelled comboboxes: input language (default auto) and report
 *      language (default en). Their values are sent as `input_language` / `response_language`; the UI
 *      language is never sent to the API.
 *  A4. Report shows a visible translation notice when language.translation_status is
 *      unreviewed | partial | fallback | ai_assisted, and none for reviewed.
 *  A5. Home has a "try a sample"-style control that opens a bundled fictional sample WITHOUT calling /analyze/*.
 *  A6. Below the mobile breakpoint the nav is behind a button with aria-expanded; Escape closes it and returns
 *      focus to that button.
 *  A7. English is the default locale for a fresh browser context (no navigator.language sniffing in tests:
 *      Playwright's default locale is en-US).
 */
import { expect, test, type Page } from '@playwright/test';
import {
  MODE, SCAM_TEXT, analysisFor, analyzeBodies, apiCalls, fulfillJson, languageBlock, mockApi,
  type TranslationStatus,
} from '../fixtures/api';
import { SCRIPT_RE, chooseOption, chooseUiLanguage, submitText, ui } from '../fixtures/selectors';

const LOCALE_KEY = 'scamtrace.locale';
const CANARY = 'ZQ-I18N-CANARY-9921';
const CANARY_TEXT = `Your account is blocked. Pay a refundable registration fee of Rs 499 and share OTP 482913. Ref ${CANARY}. Offer valid only today.`;

test.beforeEach(async ({ page }) => {
  apiCalls.length = 0;
  await mockApi(page);
});

const htmlLang = (page: Page) => page.evaluate(() => document.documentElement.lang);
const storageDump = (page: Page) =>
  page.evaluate(() => ({
    local: Object.fromEntries(Object.entries(localStorage)),
    session: Object.fromEntries(Object.entries(sessionStorage)),
    cookie: document.cookie,
  }));

test.describe('UI language', () => {
  test('selector switches document.documentElement.lang en -> hi -> kn', async ({ page }) => {
    await page.goto('/');
    await expect.poll(() => htmlLang(page)).toMatch(/^en/);
    await chooseUiLanguage(page, 'hi');
    await expect.poll(() => htmlLang(page)).toMatch(/^hi/);
    await chooseUiLanguage(page, 'kn');
    await expect.poll(() => htmlLang(page)).toMatch(/^kn/);
    await chooseUiLanguage(page, 'en');
    await expect.poll(() => htmlLang(page)).toMatch(/^en/);
  });

  test('persists only localStorage[scamtrace.locale]; survives reload; no other storage or URL state', async ({ page }) => {
    await page.goto('/');
    await chooseUiLanguage(page, 'kn');
    await expect.poll(() => htmlLang(page)).toMatch(/^kn/);
    const dump = await storageDump(page);
    expect(Object.keys(dump.local)).toEqual([LOCALE_KEY]);
    expect(dump.local[LOCALE_KEY]).toMatch(/^"?kn/);
    expect(dump.session).toEqual({});
    expect(dump.cookie).toBe('');
    expect(page.url()).not.toMatch(/kn|lang|locale/i);
    await page.reload();
    await expect.poll(() => htmlLang(page)).toMatch(/^kn/);
  });

  for (const lang of ['hi', 'kn'] as const) {
    test(`${lang} UI renders native script in headings and navigation, with no raw translation keys`, async ({ page }) => {
      await page.goto('/');
      await chooseUiLanguage(page, lang);
      await expect.poll(() => htmlLang(page)).toMatch(new RegExp(`^${lang}`));
      const h1 = page.getByRole('heading', { level: 1 }).first();
      await expect(h1).toHaveText(SCRIPT_RE[lang]);
      await expect(ui.navigation(page)).toContainText(SCRIPT_RE[lang]);
      // missing-key guard: i18next prints the key (e.g. "home.hero.title") when a string is absent
      const body = await page.locator('body').innerText();
      expect(body).not.toMatch(/\b(?:nav|home|common|report|investigate|lab|footer|coach|relay|privacy)\.[a-z][A-Za-z_]*(?:\.[a-z][A-Za-z_]*)*\b/);
    });
  }
});

test.describe('input / report language', () => {
  test('input and report language selectors are distinct and independent; UI language is never sent', async ({ page }) => {
    await page.goto('/investigate');
    const input = ui.inputLanguage(page);
    const report = ui.reportLanguage(page);
    await expect(input).toBeVisible();
    await expect(report).toBeVisible();
    const [inName, repName] = await Promise.all([input.getAttribute('aria-label'), report.getAttribute('aria-label')]);
    expect(await input.evaluate((el) => el.id || el.getAttribute('name') || '')).not.toBe(
      await report.evaluate((el) => el.id || el.getAttribute('name') || ''));
    if (inName && repName) expect(inName).not.toBe(repName);

    await chooseOption(page, input, 'hi', /hindi|हिन्दी/i);
    await chooseOption(page, report, 'kn', /kannada|ಕನ್ನಡ/i);
    // changing one must not move the other
    await expect(input).toHaveValue(/hi/);
    await expect(report).toHaveValue(/kn/);
    await chooseUiLanguage(page, 'hi'); // UI language is a third, independent concept
    await expect(input).toHaveValue(/hi/);
    await expect(report).toHaveValue(/kn/);

    await ui.textInput(page).fill(SCAM_TEXT);
    await ui.analyseButton(page).click();
    await expect(ui.verdict(page).or(ui.alert(page))).toBeVisible({ timeout: 30_000 });
    if (MODE === 'mock') {
      const bodies = analyzeBodies();
      expect(bodies).toHaveLength(1);
      expect(bodies[0]).toMatchObject({ input_language: 'hi', response_language: 'kn' });
      for (const k of Object.keys(bodies[0])) expect(k).not.toMatch(/ui_?lang|locale/i);
    }
  });

  test('defaults are input=auto, report=en', async ({ page }) => {
    await page.goto('/investigate');
    await expect(ui.inputLanguage(page)).toHaveValue(/auto/);
    await expect(ui.reportLanguage(page)).toHaveValue(/en/);
  });
});

test.describe('translation notice (v1.1 language block)', () => {
  const cases: { status: TranslationStatus; requested: 'hi' | 'kn'; rendered: 'hi' | 'kn' | 'en'; notice: boolean }[] = [
    { status: 'unreviewed', requested: 'hi', rendered: 'hi', notice: true },
    { status: 'ai_assisted', requested: 'kn', rendered: 'kn', notice: true },
    { status: 'partial', requested: 'kn', rendered: 'kn', notice: true },
    { status: 'fallback', requested: 'hi', rendered: 'en', notice: true },
  ];
  for (const c of cases) {
    test(`shows a notice for translation_status=${c.status} (requested ${c.requested}, rendered ${c.rendered})`, async ({ page }) => {
      test.skip(MODE !== 'mock', 'needs a controlled translation_status');
      await page.unroute('**/api/v1/**');
      await mockApi(page, {
        analyze: (route, text) => fulfillJson(route, 200, analysisFor(text, {
          language: languageBlock({ response_language: c.requested, rendered_language: c.rendered, translation_status: c.status,
            notes: ['Some text is shown in English.'] }),
        })),
      });
      await page.goto('/investigate');
      await chooseOption(page, ui.reportLanguage(page), c.requested, c.requested === 'hi' ? /hindi|हिन्दी/i : /kannada|ಕನ್ನಡ/i);
      await ui.textInput(page).fill(SCAM_TEXT);
      await ui.analyseButton(page).click();
      await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
      await expect(ui.translationNotice(page)).toBeVisible();
    });
  }

  test('no notice for reviewed English reports', async ({ page }) => {
    test.skip(MODE !== 'mock', 'needs a controlled translation_status');
    await submitText(page, SCAM_TEXT);
    await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
    await expect(ui.translationNotice(page)).toHaveCount(0);
  });

  test('evidence quotes stay verbatim (untranslated) in a Hindi report', async ({ page }) => {
    test.skip(MODE !== 'mock', 'fixture-specific quote');
    await page.goto('/investigate');
    await chooseOption(page, ui.reportLanguage(page), 'hi', /hindi|हिन्दी/i);
    await ui.textInput(page).fill(SCAM_TEXT);
    await ui.analyseButton(page).click();
    await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
    await ui.evidenceMarkers(page).first().click();
    await expect(page.getByText(/Pay a refundable registration fee of Rs 499/).first()).toBeVisible();
  });
});

test.describe('privacy with locale', () => {
  test('after an analysis in Hindi no submitted text is in localStorage, sessionStorage or the URL', async ({ page }) => {
    await page.goto('/');
    await chooseUiLanguage(page, 'hi');
    await submitText(page, CANARY_TEXT);
    await expect(ui.verdict(page).or(ui.alert(page))).toBeVisible({ timeout: 45_000 });
    const dump = JSON.stringify(await storageDump(page));
    expect(dump).not.toContain(CANARY);
    expect(dump).not.toContain('482913');
    expect(dump).not.toContain('registration fee');
    const { local, session } = await storageDump(page);
    expect(Object.keys(local)).toEqual([LOCALE_KEY]);
    expect(Object.keys(session)).toEqual([]);
    expect(decodeURIComponent(page.url())).not.toContain(CANARY);
    expect(decodeURIComponent(page.url())).not.toContain('registration fee');
    await page.reload();
    await expect(page.getByText(CANARY)).toHaveCount(0);
  });

  test('switching UI language while an analysis is pending keeps the result and does not leak or error', async ({ page }) => {
    test.skip(MODE !== 'mock', 'needs a delayed response');
    await page.unroute('**/api/v1/**');
    await mockApi(page, { delayMs: 1500 });
    await submitText(page, CANARY_TEXT);
    await chooseUiLanguage(page, 'hi'); // locale switch mid-request
    await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
    await expect.poll(() => htmlLang(page)).toMatch(/^hi/);
    await expect(ui.alert(page)).toHaveCount(0);
    expect(JSON.stringify(await storageDump(page))).not.toContain(CANARY);
  });
});

test.describe('home sample', () => {
  test('opens a fictional sample without any /api/v1/analyze request', async ({ page }) => {
    await page.goto('/');
    await expect(ui.homeSample(page)).toBeVisible();
    await ui.homeSample(page).click();
    await expect(ui.fictionalMarker(page)).toBeVisible();
    // the sample is bundled; a click must never reach the analysis endpoints
    await page.waitForTimeout(500);
    expect(apiCalls.filter((c) => c.url.includes('/analyze/'))).toHaveLength(0);
    await expect(ui.verdict(page).or(page.getByText(/fictional/i)).first()).toBeVisible();
  });
});

test.describe('mobile menu keyboard behaviour', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test('opens with Enter, closes with Escape and returns focus to the toggle', async ({ page }) => {
    await page.goto('/');
    const toggle = ui.menuButton(page);
    await expect(toggle).toBeVisible();
    await expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await toggle.focus();
    await page.keyboard.press('Enter');
    await expect(toggle).toHaveAttribute('aria-expanded', 'true');
    await expect(ui.navigation(page).getByRole('link').first()).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await expect(toggle).toBeFocused();
    await expect(ui.navigation(page).getByRole('link').first()).toBeHidden();
  });

  test('menu can also be toggled by click/tap and closes after choosing a link', async ({ page }) => {
    await page.goto('/');
    const toggle = ui.menuButton(page);
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-expanded', 'true');
    await ui.navigation(page).getByRole('link').first().click();
    await expect(toggle).toHaveAttribute('aria-expanded', 'false');
  });
});

test.describe('320px reflow (WCAG 1.4.10)', () => {
  test.use({ viewport: { width: 320, height: 640 } });

  for (const lang of ['en', 'hi', 'kn'] as const) {
    for (const route of ['/', '/investigate']) {
      test(`no horizontal scroll at 320px on ${route} in ${lang}`, async ({ page }) => {
        await page.goto('/');
        if (lang !== 'en') {
          // on a 320px viewport the language control may sit inside the collapsed menu
          const toggle = ui.menuButton(page);
          if (await toggle.isVisible() && (await ui.uiLanguage(page).count()) === 0) await toggle.click();
          await chooseUiLanguage(page, lang);
          await expect.poll(() => htmlLang(page)).toMatch(new RegExp(`^${lang}`));
        }
        await page.goto(route);
        await expect.poll(() => htmlLang(page)).toMatch(new RegExp(`^${lang}`));
        await page.waitForLoadState('networkidle');
        const { scrollWidth, clientWidth } = await page.evaluate(() => ({
          scrollWidth: document.documentElement.scrollWidth, clientWidth: document.documentElement.clientWidth,
        }));
        expect(scrollWidth, `scrollWidth ${scrollWidth} > clientWidth ${clientWidth}`).toBeLessThanOrEqual(clientWidth + 1);
      });
    }
  }

  test('report at 320px in Kannada has no horizontal scroll (long words, evidence quote)', async ({ page }) => {
    test.skip(MODE !== 'mock', 'needs fixture report');
    await page.goto('/');
    const toggle = ui.menuButton(page);
    if (await toggle.isVisible() && (await ui.uiLanguage(page).count()) === 0) await toggle.click();
    await chooseUiLanguage(page, 'kn');
    await submitText(page, SCAM_TEXT);
    await expect(ui.verdict(page)).toBeVisible({ timeout: 30_000 });
    const { scrollWidth, clientWidth, offenders } = await page.evaluate(() => {
      const cw = document.documentElement.clientWidth;
      const offenders = [...document.querySelectorAll('body *')]
        .filter((el) => el.getBoundingClientRect().right > cw + 1)
        .filter((el) => {
          // content clipped by a scrolling/hidden-overflow ancestor does not widen the page
          for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
            if (getComputedStyle(a).overflowX !== 'visible') return false;
          }
          return true;
        })
        .slice(0, 8)
        .map((el) => `${el.tagName.toLowerCase()}.${String(el.className).split(' ').join('.')} → ${Math.round(el.getBoundingClientRect().right)}px`);
      return { scrollWidth: document.documentElement.scrollWidth, clientWidth: cw, offenders };
    });
    expect(scrollWidth, `elements past the viewport: ${offenders.join('; ')}`).toBeLessThanOrEqual(clientWidth + 1);
  });
});
