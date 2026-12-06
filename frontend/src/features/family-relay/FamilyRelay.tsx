import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { TFunction } from 'i18next';
import { TranslationStatusNotice } from '../../components/ui/Feedback';
import { Icon } from '../../components/ui/Icon';
import { useToast } from '../../components/ui/Widgets';
import { useMeta } from '../../hooks/useMeta';
import { i18n } from '../../i18n';
import { isUiLanguage, langTag, nativeLanguageNames } from '../../i18n/config';
import { useUiLanguage } from '../../i18n/useLocale';
import { api } from '../../lib/api-client';
import { relayLanguageOptions } from '../../lib/languages';
import { maskSensitive } from '../../lib/privacy';
import type { AnalysisResponse, Language, TranslationStatus } from '../../types/api';

/**
 * Local, privacy-safe draft used when the backend cannot be reached. Built from category
 * labels only (never the submitted text) and masked again for defence in depth.
 */
export function buildLocalSummary(
  result: AnalysisResponse,
  t: TFunction<['report', 'common']>,
): string {
  const kinds = result.secondary_categories
    .slice(0, 3)
    .map((c) => t(`common:category.${c}`).toLowerCase());
  const lines = [
    t('report:relay.local.headline'),
    kinds.length
      ? t('report:relay.local.signs', { kinds: kinds.join(', ') })
      : t('report:relay.local.someSigns'),
    t('report:relay.local.safest'),
    t('report:relay.local.footer'),
  ];
  return maskSensitive(lines.join('\n'));
}

/** The local draft in `language` when we have that UI catalog loaded, else English. */
function localSummary(result: AnalysisResponse, language: Language) {
  const usable = isUiLanguage(language) && i18n.hasResourceBundle(language, 'report');
  const lng = usable ? language : 'en';
  return {
    text: buildLocalSummary(result, i18n.getFixedT(lng, ['report', 'common'])),
    language: lng as Language,
  };
}

/**
 * `localOnly` keeps the summary in the browser (used for fictional sample reports, which must
 * make no network call); otherwise the backend is asked for a translated, masked summary.
 */
export function FamilyRelay({
  result,
  localOnly = false,
}: {
  result: AnalysisResponse;
  localOnly?: boolean;
}) {
  const { t } = useTranslation('report');
  const { t: tc } = useTranslation();
  const ui = useUiLanguage();
  const { meta } = useMeta();
  const [language, setLanguage] = useState<Language>(ui);
  const [text, setText] = useState(() => localSummary(result, ui).text);
  const [rendered, setRendered] = useState<Language>(ui);
  const [status, setStatus] = useState<TranslationStatus>('reviewed');
  const [note, setNote] = useState<string | null>(null);
  const toast = useToast();
  const [announcement, setAnnouncement] = useState('');
  const say = (msg: string, warn = false) => {
    setAnnouncement(msg);
    toast(msg, warn ? 'warn' : 'ok');
  };
  const options = relayLanguageOptions(meta);

  useEffect(() => {
    const ctl = new AbortController();
    const local = localSummary(result, language);
    setNote(null);
    const applyLocal = () => {
      setText(local.text);
      setRendered(local.language);
      // Local drafts are authored English or AI-drafted hi/kn: only English counts as reviewed.
      setStatus(
        local.language !== language
          ? 'fallback'
          : local.language === 'en'
            ? 'reviewed'
            : 'unreviewed',
      );
      setNote(local.language === language ? null : t('relay.offlineFallback'));
    };
    if (localOnly) {
      applyLocal();
      return;
    }
    api
      .familySummary(
        {
          summary: localSummary(result, 'en').text,
          findings_categories: result.secondary_categories,
          language,
          analysis_id: result.analysis_id,
        },
        ctl.signal,
      )
      .then((r) => {
        setText(maskSensitive(r.text));
        setRendered(r.language);
        setStatus(r.translation_status);
        setNote(r.translation_note ?? null);
      })
      .catch(() => {
        if (!ctl.signal.aborted) applyLocal();
      });
    return () => ctl.abort();
  }, [language, result, t, localOnly]);

  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      say(t('relay.copied'));
    } catch {
      say(t('relay.copyFailed'), true);
    }
  }

  async function share() {
    if (!navigator.share) {
      say(t('relay.shareUnsupported'), true);
      return;
    }
    try {
      await navigator.share({ title: t('relay.shareTitle'), text });
      say(t('relay.shared'));
    } catch {
      say(t('relay.shareFailed'), true);
    }
  }

  function download() {
    const url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'scam-warning.txt';
    a.click();
    URL.revokeObjectURL(url);
    say(t('relay.downloaded'));
  }

  return (
    <section aria-labelledby="relay-h" className="report-section stack">
      <div className="section-head">
        <span className="icon-tile">
          <Icon name="users" />
        </span>
        <div>
          <h2 id="relay-h">{t('relay.title')}</h2>
          <p className="muted">{t('relay.intro')}</p>
        </div>
      </div>
      <div className="field-narrow">
        <label htmlFor="relay-lang">{t('relay.language')}</label>
        <select
          id="relay-lang"
          value={language}
          onChange={(e) => setLanguage(e.target.value as Language)}
        >
          {options.map((o) => (
            <option key={o.code} value={o.code} lang={langTag(o.code)}>
              {o.fallback
                ? tc('language.englishFallback', { name: nativeLanguageNames[o.code] })
                : nativeLanguageNames[o.code]}
            </option>
          ))}
        </select>
      </div>
      <TranslationStatusNotice status={status} rendered={rendered} requested={language} />
      {note && <p className="notice warn">{note}</p>}
      <div>
        <label htmlFor="relay-preview">{t('relay.preview')}</label>
        <textarea
          id="relay-preview"
          value={text}
          onChange={(e) => setText(e.target.value)}
          lang={langTag(rendered)}
          style={{ minHeight: 160 }}
        />
      </div>
      <p className="hint">{t('relay.reviewHint')}</p>
      <div className="btn-row">
        <button type="button" className="btn btn-secondary" onClick={() => void share()}>
          <Icon name="share" />
          {t('relay.share')}
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => void copy()}>
          <Icon name="copy" />
          {t('relay.copy')}
        </button>
        <button type="button" className="btn btn-secondary" onClick={download}>
          <Icon name="download" />
          {t('relay.download')}
        </button>
      </div>
      {/* Toasts already announce politely; this keeps the last message reachable in the DOM. */}
      <p className="sr-only">{announcement}</p>
    </section>
  );
}
