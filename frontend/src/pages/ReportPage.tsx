import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import { ConfidenceLabel, RiskBadge } from '../components/ui/Badges';
import { EmptyState, TranslationStatusNotice } from '../components/ui/Feedback';
import { Icon } from '../components/ui/Icon';
import { ReadAloud } from '../components/ui/ReadAloud';
import { RiskGauge } from '../components/ui/RiskGauge';
import { Accordion, Body, Drawer, PageHead, Tip, useToast } from '../components/ui/Widgets';
import { useInvestigation } from '../features/analysis/InvestigationContext';
import { FamilyRelay } from '../features/family-relay/FamilyRelay';
import { SafetyCoach } from '../features/safety-coach/SafetyCoach';
import { DecoderLens } from '../features/scam-decoder/DecoderLens';
import { ScamTimeline } from '../features/scam-dna/ScamTimeline';
import { langTag } from '../i18n/config';
import { formatDateTime, formatNumber } from '../i18n/format';
import { useUiLanguage } from '../i18n/useLocale';
import { contentLang } from '../lib/languages';
import type { AnalysisResponse } from '../types/api';

const sections = [
  'summary',
  'actions',
  'lens',
  'dna',
  'details',
  'sources',
  'coach',
  'share',
] as const;

function DetailsSection({ result, reportLang }: { result: AnalysisResponse; reportLang: string }) {
  const { t } = useTranslation('report');
  const u = result.url_assessment;
  const x = result.extraction;
  return (
    <section id="sec-details" aria-labelledby="details-h" className="report-section stack">
      <div className="section-head">
        <span className="icon-tile">
          <Icon name={u ? 'link' : result.extraction.method === 'email_parse' ? 'mail' : 'file'} />
        </span>
        <h2 id="details-h">{u ? t('details.linkTitle') : t('details.inputTitle')}</h2>
      </div>
      {u && (
        <>
          <dl className="detail">
            <dt>{t('details.address')}</dt>
            <dd className="mono">{u.display_url}</dd>
            <dt>{t('details.host')}</dt>
            <dd className="mono">{u.host_ascii}</dd>
            <dt>{t('details.flags')}</dt>
            <dd>
              {[
                u.is_ip_literal && t('details.ip'),
                u.is_punycode && t('details.punycode'),
                u.is_shortener && t('details.shortener'),
              ]
                .filter(Boolean)
                .join(', ') || t('details.noFlags')}
            </dd>
          </dl>
          {u.indicators.length > 0 && (
            <ul lang={reportLang}>
              {u.indicators.map((i) => (
                <li key={i}>{i}</li>
              ))}
            </ul>
          )}
          <p className="hint">{t('details.neverOpened')}</p>
        </>
      )}
      <dl className="detail">
        <dt>{t('details.readBy')}</dt>
        <dd>{t(`details.method.${x.method}`)}</dd>
        <dt>{t('details.complete')}</dt>
        <dd>{x.complete ? t('details.yes') : t('details.no')}</dd>
      </dl>
      {x.truncated && <p className="notice warn">{t('details.truncated')}</p>}
      {!x.complete && <p className="notice warn">{t('details.incomplete')}</p>}
      {x.notes.length > 0 && (
        <ul className="hint" lang={reportLang}>
          {x.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      )}
    </section>
  );
}

export function ReportPage() {
  const { t } = useTranslation('report');
  const { t: tc } = useTranslation();
  const { t: tCoach } = useTranslation('coach');
  const ui = useUiLanguage();
  const { result, isSample, clear } = useInvestigation();
  const navigate = useNavigate();
  const toast = useToast();
  const [showCoach, setShowCoach] = useState(false);
  const [help, setHelp] = useState(false);

  if (!result) {
    return (
      <>
        <PageHead eyebrow={t('eyebrow')} title={t('title')} />
        <Body>
          <EmptyState title={t('empty.title')}>
            <p>{t('empty.body')}</p>
            <div>
              <Link to="/investigate" className="btn btn-primary">
                <Icon name="search" />
                {t('empty.cta')}
              </Link>
            </div>
          </EmptyState>
        </Body>
      </>
    );
  }

  const lang = result.language;
  const reportLang = langTag(lang.rendered_language);
  const textLang = contentLang(lang.effective_input_language);
  const intel = result.intelligence;
  const inconclusive = result.verdict === 'inconclusive' || result.risk_score === null;
  const firstAction =
    result.recommended_actions.find((a) => a.priority === 'now') ?? result.recommended_actions[0];
  const live = result.engine.mode === 'live';

  return (
    <>
      <PageHead eyebrow={isSample ? tc('fictional') : t('eyebrow')} title={t('title')} />

      <div className="container report-top stack">
        {isSample && (
          <p className="notice warn sample-banner" role="note">
            <strong>{t('sample.title')}</strong> {t('sample.body')}
          </p>
        )}
        {!isSample && result.engine.mode === 'degraded_demo' && (
          <p className="notice warn">
            <strong>
              {result.engine.llm_used ? t('engine.partialTitle') : t('engine.demoTitle')}
            </strong>{' '}
            {result.engine.llm_used ? t('engine.partialBody') : t('engine.demoBody')}
          </p>
        )}
        {result.status === 'partial' && (
          <p className="notice warn" role="status">
            {t('partial')}
          </p>
        )}
        <TranslationStatusNotice
          status={lang.translation_status}
          rendered={lang.rendered_language}
          requested={lang.response_language}
        />
        {lang.notes.length > 0 && (
          <ul className="hint lang-notes" lang={reportLang}>
            {lang.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        )}

        <section className={`verdict-panel verdict--${result.verdict}`} aria-labelledby="verdict-h">
          <div className="verdict-main">
            <h2 id="verdict-h" className="sr-only">
              {t('verdict.heading')}
            </h2>
            <div className="verdict-title">
              <RiskBadge verdict={result.verdict} />
              <ConfidenceLabel value={result.confidence} />
            </div>
            <p className="verdict-type">
              <span className="label-sm">{t('verdict.looksLike')}</span>{' '}
              <strong>{tc(`scamType.${result.primary_category}`)}</strong>
            </p>
            <div className="verdict-metrics">
              <div className="verdict-gauge">
                <RiskGauge score={result.risk_score} />
              </div>
              <div className="stat-row">
                <div className="stat">
                  <p className="label">
                    {t('verdict.score')}{' '}
                    <Tip label={t('verdict.scoreHelp')}>{t('verdict.scoreTip')}</Tip>
                  </p>
                  <strong>
                    {inconclusive
                      ? t('verdict.notAvailable')
                      : t('verdict.scoreValue', {
                          score: formatNumber(result.risk_score ?? 0, ui),
                        })}
                  </strong>
                  <p className="hint">{t('verdict.notProbability')}</p>
                </div>
                <div className="stat">
                  <p className="label">{t('verdict.engine')}</p>
                  <p className="chips">
                    <span className={`chip ${live ? 'chip-ok' : 'chip-warn'}`}>
                      <Icon name={live ? 'check-circle' : 'alert'} />
                      {live ? t('engine.live') : t('engine.rulesOnly')}
                    </span>
                    <span className="chip">
                      <Icon name="sparkles" />
                      {result.engine.llm_used ? t('engine.aiUsed') : t('engine.aiNotUsed')}
                    </span>
                  </p>
                </div>
                <div className="stat">
                  <p className="label">{t('verdict.languages')}</p>
                  <p className="chips">
                    <span className="chip">
                      {t('language.detected', {
                        name: tc(`language.names.${lang.detected}`),
                      })}
                    </span>
                    <span className="chip">
                      {t('language.rendered', {
                        name: tc(`language.names.${lang.rendered_language}`),
                      })}
                    </span>
                  </p>
                </div>
              </div>
            </div>
            <button type="button" className="btn btn-quiet btn-sm" onClick={() => setHelp(true)}>
              <Icon name="book" />
              {t('help.button')}
            </button>
          </div>
          {firstAction && (
            <aside className="do-now" aria-labelledby="do-now-h">
              <p className="eyebrow" id="do-now-h">
                {t('doNow.title')}
              </p>
              <p className="do-now-title" lang={reportLang}>
                {firstAction.title}
              </p>
              <p lang={reportLang}>{firstAction.description}</p>
              <a href="#sec-actions" className="btn btn-secondary btn-sm">
                {t('doNow.all')}
                <Icon name="arrow-right" />
              </a>
            </aside>
          )}
        </section>
      </div>

      <div className="container report-layout">
        <nav className="section-nav" aria-label={t('nav.label')}>
          <ol>
            {sections.map((s) => (
              <li key={s}>
                <a href={`#sec-${s}`}>{t(`nav.${s}`)}</a>
              </li>
            ))}
          </ol>
        </nav>

        <div className="report-body">
          <section id="sec-summary" aria-labelledby="summary-h" className="report-section">
            <h2 id="summary-h">{t('summary.title')}</h2>
            <ReadAloud
              label={t('speech.readSummary')}
              language={reportLang}
              text={result.summary}
            />
            <p className="summary-text" lang={reportLang}>
              {result.summary}
            </p>
            {result.verdict === 'no_strong_indicators' && (
              <p className="notice">
                <strong>{t('summary.noStrongTitle')}</strong> {t('summary.noStrongBody')}
              </p>
            )}
            {result.verdict === 'inconclusive' && (
              <p className="notice warn">{t('summary.inconclusive')}</p>
            )}
            <p className="hint">{result.score_disclaimer}</p>
          </section>

          <section id="sec-actions" className="report-section" aria-labelledby="actions-h">
            <div className="section-head">
              <span className="icon-tile amber">
                <Icon name="flag" />
              </span>
              <h2 id="actions-h">{t('actions.title')}</h2>
            </div>
            <ReadAloud
              label={t('speech.readActions')}
              language={reportLang}
              text={result.recommended_actions
                .map((action) => `${action.title}. ${action.description}`)
                .join('\n')}
            />
            <ol className="plan-steps" lang={reportLang}>
              {result.recommended_actions.map((a, i) => (
                <li key={i} data-priority={a.priority}>
                  <span className={`prio prio-${a.priority}`} lang={ui}>
                    {t(`actions.priority.${a.priority}`)}
                  </span>
                  <strong>{a.title}.</strong> {a.description}
                </li>
              ))}
            </ol>
          </section>

          <div id="sec-lens">
            <DecoderLens
              text={result.extraction.text}
              findings={result.findings}
              textLang={textLang}
              reportLang={reportLang}
            />
          </div>
          <div id="sec-dna">
            <ScamTimeline
              stages={result.scam_dna}
              findings={result.findings}
              reportLang={reportLang}
            />
          </div>

          <DetailsSection result={result} reportLang={reportLang} />

          <section id="sec-sources" className="report-section" aria-labelledby="src-h">
            <div className="section-head">
              <span className="icon-tile">
                <Icon name="globe" />
              </span>
              <h2 id="src-h">{t('sources.title')}</h2>
            </div>
            <p>
              {t('sources.lookup')} <strong>{t(`sources.intel.${intel.status}`)}</strong>
              {intel.checked_at && ` · ${formatDateTime(intel.checked_at, ui)}`}
            </p>
            {intel.disclosure && <p className="hint">{intel.disclosure}</p>}
            <h3>{t('sources.limits')}</h3>
            <ul lang={reportLang}>
              {result.limitations.map((l) => (
                <li key={l}>{l}</li>
              ))}
            </ul>
            <Accordion title={t('sources.technical')}>
              <dl className="detail">
                <dt>{t('sources.engineMode')}</dt>
                <dd>{live ? t('engine.live') : t('engine.rulesOnly')}</dd>
                <dt>{t('sources.aiUsed')}</dt>
                <dd>{result.engine.llm_used ? t('details.yes') : t('details.no')}</dd>
                <dt>{t('sources.rules')}</dt>
                <dd className="mono">{result.engine.rules_version}</dd>
                <dt>{t('sources.detected')}</dt>
                <dd>
                  {tc(`language.names.${lang.detected}`)} (
                  {tc(`confidence.${lang.detection_confidence}`)})
                </dd>
                <dt>{t('sources.reportId')}</dt>
                <dd className="mono">{result.analysis_id}</dd>
              </dl>
              {result.engine.notes.length > 0 && (
                <ul lang={reportLang}>
                  {result.engine.notes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              )}
            </Accordion>
          </section>

          <section id="sec-coach" className="report-section" aria-labelledby="coach-q">
            <div className="section-head">
              <span className="icon-tile amber">
                <Icon name="heart" />
              </span>
              <h2 id="coach-q">{tCoach('entryTitle')}</h2>
            </div>
            {showCoach ? (
              <SafetyCoach />
            ) : (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setShowCoach(true)}
              >
                <Icon name="shield-check" />
                {tCoach('entryButton')}
              </button>
            )}
          </section>

          <div id="sec-share">
            <FamilyRelay result={result} localOnly={isSample} />
          </div>

          <div className="btn-row">
            <Link to="/investigate" className="btn btn-secondary">
              <Icon name="search" />
              {t('end.another')}
            </Link>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => {
                clear();
                toast(tc('toast.cleared'));
                navigate('/investigate');
              }}
            >
              <Icon name="trash" />
              {t('end.clear')}
            </button>
          </div>
        </div>
      </div>

      <Drawer open={help} onClose={() => setHelp(false)} title={t('help.title')}>
        <div className="stack">
          <p>
            <strong>{t('help.scoreTitle')}</strong> {t('help.score')}
          </p>
          <p>
            <strong>{t('help.confidenceTitle')}</strong> {t('help.confidence')}
          </p>
          <p>
            <strong>{t('help.highlightsTitle')}</strong> {t('help.highlights')}
          </p>
          <p>
            <strong>{t('help.noStrongTitle')}</strong> {t('help.noStrong')}
          </p>
          <p>
            <strong>{t('help.languagesTitle')}</strong> {t('help.languages')}
          </p>
        </div>
      </Drawer>
    </>
  );
}
