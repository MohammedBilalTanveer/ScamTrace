import { useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Icon } from '../../components/ui/Icon';
import { Switch } from '../../components/ui/Widgets';
import { segmentText, validSpans } from '../../lib/text';
import type { Finding } from '../../types/api';

interface Props {
  text: string;
  findings: Finding[];
  /** BCP 47 tag of the analysed text (effective input language), when known. */
  textLang?: string;
  /** Language the finding titles/explanations are written in (report rendered language). */
  reportLang?: string;
}

/**
 * Renders the analysed text as plain text (React escapes it; no HTML injection) and marks only
 * evidence whose offsets exactly reproduce the quote. Findings without a verifiable span are
 * listed separately with the reason, so nothing relies on a possibly wrong highlight.
 */
export function DecoderLens({ text, findings, textLang, reportLang }: Props) {
  const { t } = useTranslation('report');
  const { t: tc } = useTranslation();
  const [selected, setSelected] = useState<number | null>(null);
  const [highlight, setHighlight] = useState(true);
  const panelRef = useRef<HTMLDivElement>(null);

  const spans = useMemo(
    () =>
      validSpans(
        text,
        findings.map((f) => ({
          quote: f.evidence?.quote ?? '',
          start: f.evidence?.start ?? null,
          end: f.evidence?.end ?? null,
        })),
      ),
    [text, findings],
  );
  const segments = useMemo(() => segmentText(text, spans), [text, spans]);
  const marked = useMemo(() => new Set(spans.map((s) => s.findingIndex)), [spans]);
  const unmarked = findings.map((f, i) => ({ f, i })).filter(({ i }) => !marked.has(i));

  const current = selected !== null ? findings[selected] : undefined;

  function choose(i: number) {
    setSelected(i);
    // On narrow screens the detail panel sits below the text: bring it into view.
    if (window.matchMedia?.('(max-width: 1000px)').matches) {
      requestAnimationFrame(() => panelRef.current?.scrollIntoView({ block: 'nearest' }));
    }
  }

  function step(delta: number) {
    if (!findings.length) return;
    choose(
      selected === null
        ? delta > 0
          ? 0
          : findings.length - 1
        : (selected + delta + findings.length) % findings.length,
    );
  }

  return (
    <section aria-labelledby="lens-h" className="report-section stack">
      <div className="section-head">
        <span className="icon-tile">
          <Icon name="search" />
        </span>
        <div>
          <h2 id="lens-h">{t('lens.title')}</h2>
          <p className="muted">{t('lens.intro')}</p>
        </div>
      </div>

      <div className="lens-layout">
        <div className="lens-main stack">
          <div className="lens-toolbar">
            <Switch label={t('lens.highlight')} checked={highlight} onChange={setHighlight} />
            <div className="lens-stepper" role="group" aria-label={t('lens.stepper')}>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => step(-1)}
                disabled={!findings.length}
              >
                <Icon name="arrow-up" />
                {t('lens.previous')}
              </button>
              <span className="hint" aria-live="polite">
                {selected === null
                  ? t('lens.count', { count: findings.length })
                  : t('lens.position', { current: selected + 1, total: findings.length })}
              </span>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => step(1)}
                disabled={!findings.length}
              >
                <Icon name="chevron-down" />
                {t('lens.next')}
              </button>
            </div>
          </div>
          <div
            className="lens-text"
            lang={textLang ?? 'und'}
            role="region"
            aria-label={t('lens.textLabel')}
            tabIndex={0}
          >
            {segments.map((seg, i) => {
              const idx = seg.findingIndexes[0];
              if (idx === undefined || !highlight) return <span key={i}>{seg.text}</span>;
              return (
                <button
                  key={i}
                  type="button"
                  className="marker"
                  data-severity={findings[idx]?.severity}
                  aria-pressed={selected === idx}
                  onClick={() => choose(idx)}
                >
                  <span className="sr-only" lang={reportLang}>
                    {t('lens.evidenceN', { n: idx + 1 })}{' '}
                  </span>
                  {seg.text}
                  <span className="marker-num" aria-hidden="true">
                    {idx + 1}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div
          className="lens-aside"
          ref={panelRef}
          role="region"
          aria-label={t('lens.detailsLabel')}
          aria-live="polite"
          aria-atomic="true"
        >
          {current ? (
            <div
              className="detail-panel"
              role="group"
              aria-label={t('lens.detailsN', { n: selected! + 1 })}
            >
              <p className="detail-kicker">
                <span className={`sev-chip sev-${current.severity}`}>
                  {tc(`severity.${current.severity}`)}
                </span>
                {tc(`category.${current.category}`)}
              </p>
              <h3 lang={reportLang}>
                {selected! + 1}. {current.title}
              </h3>
              {current.evidence && (
                <blockquote className="quote" lang={textLang}>
                  {current.evidence.quote}
                </blockquote>
              )}
              {current.evidence?.component && (
                <p className="hint">{t('lens.component', { part: current.evidence.component })}</p>
              )}
              <h4>{t('lens.why')}</h4>
              <p lang={reportLang}>{current.explanation}</p>
              <h4>{t('lens.safer')}</h4>
              <p className="safer-step" lang={reportLang}>
                <Icon name="shield-check" />
                <span>{current.recommended_action}</span>
              </p>
              <dl className="detail detail-compact">
                <dt>{t('lens.confidence')}</dt>
                <dd>{tc(`confidence.${current.confidence}`)}</dd>
                <dt>{t('lens.source')}</dt>
                <dd>{tc(`source.${current.source}`)}</dd>
              </dl>
            </div>
          ) : (
            <p className="detail-empty">
              <Icon name="eye" /> {t('lens.empty')}
            </p>
          )}
        </div>
      </div>

      <h3 id="findings-h">{t('lens.all', { count: findings.length })}</h3>
      {findings.length === 0 ? (
        <p>{t('lens.none')}</p>
      ) : (
        <ul className="finding-list" aria-labelledby="findings-h">
          {findings.map((f, i) => (
            <li key={f.id} id={`finding-${f.id}`}>
              <button
                type="button"
                className="finding-btn"
                aria-pressed={selected === i}
                onClick={() => choose(i)}
              >
                <span className="sev" data-severity={f.severity} aria-hidden="true">
                  {i + 1}
                </span>
                <span>
                  <strong lang={reportLang}>
                    {i + 1}. {f.title}
                  </strong>{' '}
                  <span className="muted">
                    {t('lens.meta', {
                      category: tc(`category.${f.category}`),
                      severity: tc(`severity.${f.severity}`),
                    })}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}

      {unmarked.length > 0 && (
        <div className="unmarked" role="note">
          <p className="notice">{t('lens.unmarked', { count: unmarked.length })}</p>
          <ul>
            {unmarked.map(({ f, i }) => (
              <li key={f.id}>
                <strong lang={reportLang}>
                  {i + 1}. {f.title}
                </strong>{' '}
                <span className="muted">
                  —{' '}
                  {f.evidence?.start == null
                    ? t('lens.reasonStructural')
                    : t('lens.reasonUnverified')}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
