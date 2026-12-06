import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { RiskBadge, ConfidenceLabel } from '../../components/ui/Badges';
import { Icon } from '../../components/ui/Icon';
import { sampleCases, type SampleId } from '../../data/samples';
import { segmentText, validSpans } from '../../lib/text';
import { useUiLanguage } from '../../i18n/useLocale';
import { formatNumber } from '../../i18n/format';
import { useSampleReport } from './useSampleReport';

/**
 * Interactive investigation preview for the home page, built from the same pieces as the real
 * report (code-point spans, evidence markers, verdict badge). It renders a precomputed,
 * clearly labelled fictional example: nothing is sent anywhere.
 */
export function SamplePreview({
  onOpenReport,
  onLoadIntoForm,
}: {
  onOpenReport: (id: SampleId) => void;
  onLoadIntoForm: (id: SampleId) => void;
}) {
  const { t } = useTranslation('home');
  const { t: tc } = useTranslation();
  const ui = useUiLanguage();
  const build = useSampleReport();
  const [sampleId, setSampleId] = useState<SampleId>('kyc');
  const [selected, setSelected] = useState(0);
  const sample = sampleCases.find((s) => s.id === sampleId)!;
  const report = useMemo(() => build(sample), [build, sample]);
  const spans = useMemo(
    () =>
      validSpans(
        report.extraction.text,
        report.findings.map((f) => ({
          quote: f.evidence?.quote ?? '',
          start: f.evidence?.start ?? null,
          end: f.evidence?.end ?? null,
        })),
      ),
    [report],
  );
  const segments = useMemo(() => segmentText(report.extraction.text, spans), [report, spans]);
  const finding = report.findings[selected];

  return (
    <div className="preview" role="group" aria-labelledby="preview-label">
      <div className="preview-bar">
        <span className="preview-dots" aria-hidden="true">
          <i />
          <i />
          <i />
        </span>
        <span id="preview-label" className="preview-label">
          <Icon name="file" />
          {t('preview.label')}
        </span>
        <span className="fiction-tag">{tc('fictional')}</span>
      </div>

      <div className="preview-tabs" role="group" aria-label={t('preview.choose')}>
        {sampleCases.map((s) => (
          <button
            key={s.id}
            type="button"
            className="chip-btn"
            aria-pressed={s.id === sampleId}
            onClick={() => {
              setSampleId(s.id);
              setSelected(0);
            }}
          >
            <Icon name={s.icon} />
            {t(`samples.${s.id}.short`)}
          </button>
        ))}
      </div>

      <div className="preview-body">
        <div className="preview-message">
          <p className="preview-sender">
            <span className="avatar" aria-hidden="true">
              <Icon name={sample.icon} />
            </span>
            {sample.sender}
          </p>
          <p className="preview-text" lang="en">
            {segments.map((seg, i) => {
              const idx = seg.findingIndexes[0];
              if (idx === undefined) return <span key={i}>{seg.text}</span>;
              return (
                <button
                  key={i}
                  type="button"
                  className="marker"
                  data-severity={report.findings[idx]?.severity}
                  aria-pressed={selected === idx}
                  onClick={() => setSelected(idx)}
                >
                  <span className="sr-only" lang={ui}>
                    {t('preview.evidence', { n: idx + 1 })}{' '}
                  </span>
                  {seg.text}
                  <span className="marker-num" aria-hidden="true">
                    {idx + 1}
                  </span>
                </button>
              );
            })}
          </p>
          <p className="hint">{t('preview.tapHint')}</p>
        </div>

        <div className="preview-result">
          <div className="preview-verdict">
            <RiskBadge verdict={report.verdict} />
            <span className="preview-score">
              <strong>{formatNumber(report.risk_score ?? 0, ui)}</strong>
              <span>/100</span>
            </span>
            <ConfidenceLabel value={report.confidence} />
          </div>
          <div aria-live="polite" className="preview-finding">
            {finding && (
              <>
                <p className="detail-kicker">
                  <span className={`sev-chip sev-${finding.severity}`}>
                    {tc(`severity.${finding.severity}`)}
                  </span>
                  {tc(`category.${finding.category}`)}
                </p>
                <p className="preview-finding-title">{finding.title}</p>
                <p className="muted">{finding.explanation}</p>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="preview-actions">
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => onOpenReport(sampleId)}
        >
          <Icon name="eye" />
          {t('preview.open')}
        </button>
        <button
          type="button"
          className="btn btn-quiet btn-sm"
          onClick={() => onLoadIntoForm(sampleId)}
        >
          <Icon name="arrow-right" />
          {t('preview.load')}
        </button>
      </div>
    </div>
  );
}
