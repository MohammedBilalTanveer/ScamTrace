import { useId, useState, type ChangeEvent } from 'react';
import { useTranslation } from 'react-i18next';
import {
  isUiLanguage,
  langTag,
  nativeLanguageNames,
  uiLanguages,
  type LanguagePreference,
} from '../../i18n/config';
import { systemLanguage } from '../../i18n';
import { choosePreference, useLanguagePreference } from '../../i18n/useLocale';
import { Icon } from '../ui/Icon';

/**
 * Interface-language selector. A native <select> keeps full keyboard and screen-reader support
 * on every platform, and because the element is never re-mounted on change, focus stays on it
 * while the new language loads. Only `localStorage['scamtrace.locale']` is written.
 */
export function LanguageSelector({ compact = false }: { compact?: boolean }) {
  const { t } = useTranslation();
  const preference = useLanguagePreference();
  const id = useId();
  const [failed, setFailed] = useState(false);

  async function onChange(e: ChangeEvent<HTMLSelectElement>) {
    const value = e.target.value;
    const next: LanguagePreference = isUiLanguage(value) ? value : 'system';
    setFailed(false);
    try {
      await choosePreference(next);
    } catch {
      setFailed(true);
    }
  }

  return (
    <div className={`lang-select${compact ? ' lang-select--compact' : ''}`}>
      <label htmlFor={id} className={compact ? 'sr-only' : 'label'}>
        {t('language.selectorLabel')}
      </label>
      <span className="lang-select-field">
        <Icon name="globe" />
        <select id={id} value={preference} onChange={(e) => void onChange(e)}>
          <option value="system">
            {t(compact ? 'language.systemShort' : 'language.systemWith', {
              name: nativeLanguageNames[systemLanguage()],
            })}
          </option>
          {uiLanguages.map((code) => (
            <option key={code} value={code} lang={langTag(code)}>
              {nativeLanguageNames[code]}
            </option>
          ))}
        </select>
      </span>
      <span role="status" className={failed ? 'field-error' : 'sr-only'}>
        {failed ? t('language.loadFailed') : ''}
      </span>
    </div>
  );
}
