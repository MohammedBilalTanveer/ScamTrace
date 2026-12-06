import { useSyncExternalStore } from 'react';
import { useTranslation } from 'react-i18next';
import { isUiLanguage, fallbackLanguage, type LanguagePreference, type UiLanguage } from './config';
import { readPreference, setLanguagePreference } from './index';

/* A tiny external store so every LanguageSelector (header + mobile menu) shows the same value. */
let preference: LanguagePreference | null = null;
const listeners = new Set<() => void>();

function getPreference(): LanguagePreference {
  if (preference === null) preference = readPreference();
  return preference;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export async function choosePreference(next: LanguagePreference): Promise<void> {
  preference = next;
  listeners.forEach((l) => l());
  await setLanguagePreference(next);
}

/** Test helper: forget the cached preference so it is re-read from storage. */
export function resetPreferenceCache() {
  preference = null;
}

export function useLanguagePreference(): LanguagePreference {
  return useSyncExternalStore(subscribe, getPreference, getPreference);
}

/** The UI language currently rendered (always one of en/hi/kn). */
export function useUiLanguage(): UiLanguage {
  const { i18n } = useTranslation();
  const lng = i18n.resolvedLanguage ?? i18n.language;
  return isUiLanguage(lng) ? lng : fallbackLanguage;
}
