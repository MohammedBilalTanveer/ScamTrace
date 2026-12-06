import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import type { Language, TranslationStatus } from '../../types/api';
import { Icon } from './Icon';

export function ErrorState({
  title,
  message,
  onRetry,
  children,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
  children?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="notice danger" role="alert">
      <strong>{title ?? t('errors.title')}</strong>
      <p style={{ margin: '0.3rem 0 0' }}>{message}</p>
      {children}
      {onRetry && (
        <div className="btn-row">
          <button type="button" className="btn btn-secondary" onClick={onRetry}>
            <Icon name="refresh" />
            {t('actions.tryAgain')}
          </button>
        </div>
      )}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="panel-glass empty-state stack">
      <span className="icon-tile" style={{ margin: '0 auto' }}>
        <Icon name="file" />
      </span>
      <h2>{title}</h2>
      {children}
    </div>
  );
}

/**
 * Privacy disclosure shown before anything is submitted (plan §1.3): SCAMTRACE stores nothing,
 * but live AI analysis sends the content to the configured provider.
 */
export function PrivacyNotice({
  lookup = false,
  providerDisclosure,
}: {
  lookup?: boolean;
  /** `privacy.provider_disclosure` from /meta when available (non-null in live mode). */
  providerDisclosure?: string | null;
}) {
  const { t } = useTranslation('investigate');
  return (
    <div className="notice ok privacy-notice" id="privacy-note">
      <p>
        <strong>{t('privacy.title')}</strong> {t('privacy.notStored')}{' '}
        {providerDisclosure ?? t('privacy.provider')} {t('privacy.noSecrets')}
      </p>
      {lookup && <p>{t('privacy.lookup')}</p>}
      <p>
        <Link to="/privacy">{t('privacy.readMore')}</Link>
      </p>
    </div>
  );
}

/** Says when localised learning content is wholly or partly shown in English. */
export function ContentFallbackNotice({ fallback }: { fallback: 'none' | 'partial' | 'full' }) {
  const { t } = useTranslation();
  if (fallback === 'none') return null;
  return (
    <p className="notice warn" role="note">
      {fallback === 'full' ? t('language.contentUnavailable') : t('language.contentFallback')}
    </p>
  );
}

/**
 * Visible notice for any non-reviewed translation status (contract §8.2). Nothing is shown
 * for `reviewed`. `lang` is the language the notice text itself is written in (UI language).
 */
export function TranslationStatusNotice({
  status,
  rendered,
  requested,
}: {
  status: TranslationStatus;
  rendered: Language;
  requested: Language;
}) {
  const { t } = useTranslation();
  if (status === 'reviewed') return null;
  const values = {
    lang: t(`language.names.${rendered}`),
    requested: t(`language.names.${requested}`),
  };
  return (
    <p className="notice warn translation-status" data-status={status} role="note">
      <strong>{t(`translationStatus.label.${status}`)}</strong>{' '}
      {t(`translationStatus.${status}`, values)}
    </p>
  );
}
