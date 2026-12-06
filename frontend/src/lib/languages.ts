/**
 * Option lists for the three language concepts (contract §8). Pure functions: no React, no
 * storage. The UI language never reaches the backend; input/report languages do.
 */
import { uiLanguages, type UiLanguage } from '../i18n/config';
import { languages, type InputLanguage, type Language, type Meta } from '../types/api';

/** Auto-detect first, then every product language. */
export const inputLanguageOptions: InputLanguage[] = ['auto', ...languages];

/**
 * Report languages with a real catalog (`report !== 'fallback'`) according to `/meta`.
 * When meta is unavailable we offer the UI languages, which the v1.1 backend catalogs cover.
 */
export function reportLanguageOptions(meta: Meta | null): Language[] {
  const details = meta?.language_details ?? [];
  if (!details.length) return [...uiLanguages];
  const codes = details.filter((d) => d.report !== 'fallback').map((d) => d.code);
  return codes.includes('en') ? codes : ['en', ...codes];
}

/** Report language defaults to the UI language when it is offered, else English. */
export function defaultReportLanguage(ui: UiLanguage, options: Language[]): Language {
  return options.includes(ui) ? ui : 'en';
}

export interface RelayLanguageOption {
  code: Language;
  /** True when the relay text for this language falls back to English. */
  fallback: boolean;
}

/** Every product language; those without a relay catalog are marked as English fallback. */
export function relayLanguageOptions(meta: Meta | null): RelayLanguageOption[] {
  const details = meta?.language_details ?? [];
  return languages.map((code) => {
    const d = details.find((x) => x.code === code);
    const fallback = d
      ? d.relay === 'fallback'
      : !(uiLanguages as readonly string[]).includes(code);
    return { code, fallback };
  });
}

/** Effective input language for `lang` attributes; undefined when mixed/unknown. */
export function contentLang(code: string | undefined): string | undefined {
  if (!code || code === 'mixed' || code === 'unknown' || code === 'auto') return undefined;
  return code;
}
