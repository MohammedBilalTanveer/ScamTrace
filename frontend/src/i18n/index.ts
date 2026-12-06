/**
 * i18n bootstrap (i18next + react-i18next).
 *
 * - English is bundled (it is the fallback and the source of truth).
 * - Hindi and Kannada are code-split: each namespace file is its own lazy chunk, fetched only
 *   when that language is selected, so the initial bundle carries no non-English strings.
 * - Only the language preference is persisted (`localStorage['scamtrace.locale']`).
 * - Missing keys are reported in development by key name only; user content is never logged.
 */
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import {
  fallbackLanguage,
  isUiLanguage,
  LOCALE_STORAGE_KEY,
  namespaces,
  type LanguagePreference,
  type UiLanguage,
} from './config';
import enCommon from './resources/en/common.json';
import enHome from './resources/en/home.json';
import enInvestigate from './resources/en/investigate.json';
import enReport from './resources/en/report.json';
import enCoach from './resources/en/coach.json';
import enPractice from './resources/en/practice.json';
import enLegal from './resources/en/legal.json';

export const enResources = {
  common: enCommon,
  home: enHome,
  investigate: enInvestigate,
  report: enReport,
  coach: enCoach,
  practice: enPractice,
  legal: enLegal,
} as const;

type Bundle = Record<string, unknown>;
/** Lazy loaders for every non-English namespace file (one chunk per file). */
const lazyBundles = import.meta.glob<Bundle>(['./resources/*/*.json', '!./resources/en/*.json'], {
  import: 'default',
});

const isDev = import.meta.env.DEV;

void i18n.use(initReactI18next).init({
  lng: fallbackLanguage,
  fallbackLng: fallbackLanguage,
  supportedLngs: ['en', 'hi', 'kn'],
  ns: [...namespaces],
  defaultNS: 'common',
  resources: { en: enResources },
  partialBundledLanguages: true,
  initAsync: false,
  returnNull: false,
  interpolation: {
    // React escapes every text node and SCAMTRACE never renders translations as HTML
    // (no dangerouslySetInnerHTML, no <Trans> markup), so i18next's own HTML escaping would
    // only double-escape characters such as "&" or "'". See i18n.test.tsx for the guarantee.
    escapeValue: false,
  },
  saveMissing: isDev,
  missingKeyHandler: (lngs, ns, key) => {
    // Key names only: translation values and user content are never logged.
    // eslint-disable-next-line no-console -- dev-only diagnostics, key names only
    if (isDev) console.warn(`[i18n] missing key "${ns}:${key}" (${lngs.join(', ')})`);
  },
  // Visible marker in development so an untranslated key is never mistaken for copy.
  parseMissingKeyHandler: (key) => (isDev ? `⟦${key}⟧` : key),
  react: { useSuspense: false },
});

const loaded = new Set<string>([fallbackLanguage]);

/** Loads every namespace of a UI language (no-op for English or when already loaded). */
export async function loadLanguage(lng: UiLanguage): Promise<void> {
  if (loaded.has(lng)) return;
  await Promise.all(
    namespaces.map(async (ns) => {
      const loader = lazyBundles[`./resources/${lng}/${ns}.json`];
      if (!loader) return; // falls back to English key by key
      const bundle = await loader();
      i18n.addResourceBundle(lng, ns, bundle, true, true);
    }),
  );
  loaded.add(lng);
  if (isDev) reportCoverage(lng);
}

/** Development aid: lists keys that exist in English but not in `lng` (key names only). */
function reportCoverage(lng: UiLanguage) {
  const missing = missingKeys(lng);
  if (!missing.length) return;
  // eslint-disable-next-line no-console -- dev-only diagnostics, key names only
  console.warn(`[i18n] ${lng}: ${missing.length} keys fall back to English`, missing);
}

function flatKeys(obj: unknown, prefix = ''): string[] {
  if (obj === null || typeof obj !== 'object') return [prefix];
  return Object.entries(obj as Record<string, unknown>).flatMap(([k, v]) =>
    flatKeys(v, prefix ? `${prefix}.${k}` : k),
  );
}

/** Keys present in English but absent for `lng` (used by tests and the dev coverage log). */
export function missingKeys(lng: UiLanguage): string[] {
  return namespaces.flatMap((ns) => {
    const bundle = i18n.getResourceBundle(lng, ns) as unknown;
    return flatKeys(enResources[ns])
      .filter((key) => {
        let node: unknown = bundle;
        for (const part of key.split('.')) {
          node =
            node && typeof node === 'object' ? (node as Record<string, unknown>)[part] : undefined;
        }
        return typeof node !== 'string' || node.length === 0;
      })
      .map((key) => `${ns}:${key}`);
  });
}

/* ---------- preference ---------- */

export function readPreference(): LanguagePreference {
  try {
    const stored = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    return isUiLanguage(stored) ? stored : 'system';
  } catch {
    return 'system'; // storage disabled: behave as "system default"
  }
}

function writePreference(pref: LanguagePreference) {
  try {
    if (pref === 'system') window.localStorage.removeItem(LOCALE_STORAGE_KEY);
    else window.localStorage.setItem(LOCALE_STORAGE_KEY, pref);
  } catch {
    /* storage disabled: the choice still applies for this page view */
  }
}

/** First browser language we have a UI for, else English. */
export function systemLanguage(): UiLanguage {
  const list =
    typeof navigator !== 'undefined' ? (navigator.languages ?? [navigator.language]) : [];
  for (const tag of list) {
    const base = tag?.toLowerCase().split('-')[0];
    if (isUiLanguage(base)) return base;
  }
  return fallbackLanguage;
}

export function resolvePreference(pref: LanguagePreference): UiLanguage {
  return pref === 'system' ? systemLanguage() : pref;
}

/** Applies and persists a preference. Resolves once the new strings are in place. */
export async function setLanguagePreference(pref: LanguagePreference): Promise<void> {
  writePreference(pref);
  const lng = resolvePreference(pref);
  await loadLanguage(lng);
  await i18n.changeLanguage(lng);
}

/** Called once before the first render so a returning Hindi/Kannada user sees no English flash. */
export async function applyInitialLanguage(): Promise<void> {
  const lng = resolvePreference(readPreference());
  try {
    await loadLanguage(lng);
    await i18n.changeLanguage(lng);
  } catch {
    await i18n.changeLanguage(fallbackLanguage); // chunk failed to load: stay in English
  }
}

function syncDocumentLanguage(lng: string) {
  if (typeof document === 'undefined') return;
  document.documentElement.lang = lng;
  document.documentElement.dir = 'ltr';
}
i18n.on('languageChanged', syncDocumentLanguage);
syncDocumentLanguage(i18n.language);

export { i18n };
export default i18n;
