import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ContentFallbackNotice } from '../components/ui/Feedback';
import { Icon, type IconName } from '../components/ui/Icon';
import { Body, PageHead, Skeleton } from '../components/ui/Widgets';
import type { LabAnswer, LabCard } from '../data/lab';
import type { Localized } from '../data/localized';
import { patternsReviewedAt } from '../data/patterns';
import { SafetyCoach } from '../features/safety-coach/SafetyCoach';
import { useLearningContent } from '../hooks/useLearningContent';
import { formatDate, formatNumber } from '../i18n/format';
import { useUiLanguage } from '../i18n/useLocale';

export function CoachPage() {
  const { t } = useTranslation('coach');
  return (
    <>
      <PageHead eyebrow={t('eyebrow')} title={t('title')}>
        {t('lead')}
      </PageHead>
      <Body>
        <div className="coach-shell">
          <SafetyCoach />
        </div>
      </Body>
    </>
  );
}

const answers: LabAnswer[] = ['suspicious', 'verify', 'fine'];

function LabQuestion({
  card,
  index,
  chosen,
  onChoose,
}: {
  card: Localized<LabCard>;
  index: number;
  chosen: LabAnswer | undefined;
  onChoose: (a: LabAnswer) => void;
}) {
  const { t } = useTranslation('practice');
  const correct = chosen === card.answer;
  return (
    <fieldset className="lab-card">
      <legend className="label">
        <span className="feature-num">{t('lab.messageN', { n: index + 1 })}</span>
      </legend>
      <blockquote className="quote lab-message" lang={card.lang}>
        {card.message}
      </blockquote>
      <div className="lab-options">
        {answers.map((a) => (
          <label key={a} className="choice">
            <input
              type="radio"
              name={card.id}
              value={a}
              checked={chosen === a}
              onChange={() => onChoose(a)}
            />
            {t(`lab.answers.${a}`)}
          </label>
        ))}
      </div>
      <div role="status" aria-live="polite">
        {chosen && (
          <div className={`notice ${correct ? 'ok' : 'warn'} lab-feedback`}>
            <p>
              <strong>{correct ? t('lab.good') : t('lab.secondLook')}</strong>{' '}
              {t('lab.suggested', { answer: t(`lab.answers.${card.answer}`) })}
            </p>
            <p>
              <strong>{t('lab.why')}</strong> <span lang={card.lang}>{card.why}</span>
            </p>
          </div>
        )}
      </div>
    </fieldset>
  );
}

export function LabPage() {
  const { t } = useTranslation('practice');
  const ui = useUiLanguage();
  const { content, loading } = useLearningContent();
  const cards = content.labCards;
  const [picked, setPicked] = useState<Record<string, LabAnswer>>({});
  const [view, setView] = useState<'all' | 'one'>('all');
  const [current, setCurrent] = useState(0);
  const done = Object.keys(picked).length;
  const correct = cards.filter((c) => picked[c.id] === c.answer).length;
  const choose = (id: string) => (a: LabAnswer) => setPicked((p) => ({ ...p, [id]: a }));
  const card = cards[Math.min(current, cards.length - 1)];

  return (
    <>
      <PageHead eyebrow={t('lab.eyebrow')} title={t('lab.title')}>
        {t('lab.lead')}
      </PageHead>
      <Body>
        <ContentFallbackNotice fallback={content.fallback} />
        <div className="lab-toolbar">
          <div className="progress" role="status" aria-live="polite">
            <strong>
              {t('lab.answered', {
                done: formatNumber(done, ui),
                total: formatNumber(cards.length, ui),
              })}
            </strong>
            <progress max={cards.length} value={done} aria-label={t('lab.progressLabel')} />
            {done === cards.length && (
              <span>
                {t('lab.matched', {
                  correct: formatNumber(correct, ui),
                  total: formatNumber(cards.length, ui),
                })}
              </span>
            )}
          </div>
          <fieldset className="view-toggle">
            <legend className="sr-only">{t('lab.viewLabel')}</legend>
            {(['all', 'one'] as const).map((v) => (
              <label key={v} className="seg-option">
                <input
                  type="radio"
                  name="lab-view"
                  value={v}
                  checked={view === v}
                  onChange={() => setView(v)}
                />
                <span>{t(`lab.view.${v}`)}</span>
              </label>
            ))}
          </fieldset>
        </div>

        {loading ? (
          <Skeleton lines={5} />
        ) : view === 'all' ? (
          <div className="stack">
            {cards.map((c, i) => (
              <LabQuestion
                key={c.id}
                card={c}
                index={i}
                chosen={picked[c.id]}
                onChoose={choose(c.id)}
              />
            ))}
          </div>
        ) : (
          card && (
            <div className="stack">
              <LabQuestion
                key={card.id}
                card={card}
                index={current}
                chosen={picked[card.id]}
                onChoose={choose(card.id)}
              />
              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={current === 0}
                  onClick={() => setCurrent((n) => Math.max(0, n - 1))}
                >
                  {t('lab.previous')}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={current >= cards.length - 1}
                  onClick={() => setCurrent((n) => Math.min(cards.length - 1, n + 1))}
                >
                  {t('lab.next')}
                  <Icon name="arrow-right" />
                </button>
              </div>
            </div>
          )
        )}
        <div className="btn-row">
          <button
            type="button"
            className="btn btn-quiet"
            onClick={() => {
              setPicked({});
              setCurrent(0);
            }}
          >
            <Icon name="refresh" />
            {t('lab.restart')}
          </button>
        </div>
      </Body>
    </>
  );
}

const patternIcons: Record<string, IconName> = {
  kyc: 'bank',
  job: 'briefcase',
  delivery: 'package',
  investment: 'wallet',
  authority: 'flag',
  remote: 'phone',
};

export function RadarPage() {
  const { t } = useTranslation('practice');
  const ui = useUiLanguage();
  const { content, loading } = useLearningContent();
  return (
    <>
      <PageHead eyebrow={t('radar.eyebrow')} title={t('radar.title')}>
        {t('radar.lead')}
      </PageHead>
      <Body>
        <p className="notice" style={{ marginBottom: '1.5rem' }}>
          <strong>{t('radar.noticeTitle')}</strong> {t('radar.notice')}
        </p>
        <ContentFallbackNotice fallback={content.fallback} />
        {loading ? (
          <Skeleton lines={5} />
        ) : (
          <div className="grid grid-2">
            {content.patterns.map((p) => (
              <article key={p.id} className="pattern-card" aria-labelledby={`p-${p.id}`}>
                <div className="card-head">
                  <span className="icon-tile">
                    <Icon name={patternIcons[p.id] ?? 'radar'} />
                  </span>
                  <div>
                    <p className="pattern-label">{t('radar.label')}</p>
                    <p className="hint" style={{ margin: 0 }}>
                      {t('radar.reviewed', { date: formatDate(patternsReviewedAt, ui) })}
                    </p>
                  </div>
                </div>
                <h2 id={`p-${p.id}`} lang={p.lang}>
                  {p.title}
                </h2>
                <p className="label">{t('radar.tactics')}</p>
                <p lang={p.lang}>
                  {p.tactics.map((tactic) => (
                    <span key={tactic} className="tag">
                      {tactic}
                    </span>
                  ))}
                </p>
                <p className="label">{t('radar.example')}</p>
                <blockquote className="quote" lang={p.lang}>
                  {p.example}
                </blockquote>
                <p className="push protect">
                  <Icon name="shield-check" />
                  <span>
                    <strong>{t('radar.protect')}</strong> <span lang={p.lang}>{p.protect}</span>
                  </span>
                </p>
              </article>
            ))}
          </div>
        )}
      </Body>
    </>
  );
}
