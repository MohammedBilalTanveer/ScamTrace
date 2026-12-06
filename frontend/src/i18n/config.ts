/**
 * i18n configuration: the UI languages, namespaces and the single localStorage key we use.
 *
 * Three language concepts are kept separate (API contract §8.1):
 * - UI language (this module): navigation, labels, learning pages. Frontend only.
 * - Input language: language of the submitted content (sent as `input_language`).
 * - Report language: language of the analysis text (sent as `response_language`).
 */
import type { Language } from '../types/api';

/** Languages the interface itself is translated into. */
export const uiLanguages = ['en', 'hi', 'kn'] as const;
export type UiLanguage = (typeof uiLanguages)[number];

/** `system` follows the browser; any other value is an explicit user choice. */
export type LanguagePreference = UiLanguage | 'system';

export const fallbackLanguage: UiLanguage = 'en';

/** The only key SCAMTRACE ever writes to browser storage. Never store submitted content. */
export const LOCALE_STORAGE_KEY = 'scamtrace.locale';

export const namespaces = [
  'common',
  'home',
  'investigate',
  'report',
  'coach',
  'practice',
  'legal',
] as const;
export type Namespace = (typeof namespaces)[number];

/**
 * Native names for every product language (contract §3 `Language`). Native names are shown
 * in every selector so a reader can find their language whatever the UI language is.
 */
export const nativeLanguageNames: Record<Language, string> = {
  en: 'English',
  hi: 'हिन्दी',
  kn: 'ಕನ್ನಡ',
  ta: 'தமிழ்',
  te: 'తెలుగు',
  bn: 'বাংলা',
  mr: 'मराठी',
  'hi-Latn': 'Hinglish',
};

/** BCP 47 tag for the `lang` attribute (Hinglish is Hindi in Latin script). */
export function langTag(code: string): string {
  return code === 'hi-Latn' ? 'hi-Latn' : code;
}

/** Translations for hi/kn are AI-drafted and not native-speaker reviewed (audit §8). */
export const reviewedUiLanguages: readonly UiLanguage[] = ['en'];

export function isUiLanguage(value: unknown): value is UiLanguage {
  return typeof value === 'string' && (uiLanguages as readonly string[]).includes(value);
}
