import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ConfidenceLabel, RiskBadge } from '../components/ui/Badges';
import { EmptyState } from '../components/ui/Feedback';
import { Icon } from '../components/ui/Icon';
import { RiskGauge } from '../components/ui/RiskGauge';
import { Accordion, Body, Drawer, PageHead, Tip, useToast } from '../components/ui/Widgets';
import { useInvestigation } from '../features/analysis/InvestigationContext';
import { FamilyRelay } from '../features/family-relay/FamilyRelay';
import { SafetyCoach } from '../features/safety-coach/SafetyCoach';
import { DecoderLens } from '../features/scam-decoder/DecoderLens';
import { ScamTimeline } from '../features/scam-dna/ScamTimeline';
import { scamTypeLabels } from '../lib/labels';
import type { AnalysisResponse } from '../types/api';

function UrlDetails({ result }: { result: AnalysisResponse }) {
  const u = result.url_assessment;
  if (!u) return null;
  return (
    <section aria-labelledby="url-h" className="block">
      <div className="card-head">
        <span className="icon-tile">
          <Icon name="link" />
        </span>
        <h2 id="url-h">Link details</h2>
      </div>
      <dl className="detail">
        <dt>Address</dt>
        <dd>{u.display_url}</dd>
        <dt>Host</dt>
        <dd>{u.host_ascii}</dd>
        <dt>Flags</dt>
        <dd>
          {[
            u.is_ip_literal && 'IP address',
            u.is_punycode && 'International characters',
            u.is_shortener && 'Link shortener',
          ]
            .filter(Boolean)
            .join(', ') || 'None of the structural flags'}
        </dd>
      </dl>
      {u.indicators.length > 0 && (
        <ul>
          {u.indicators.map((i) => (
            <li key={i}>{i}</li>
          ))}
        </ul>
      )}
      <p className="hint">
        We analysed the address only. We never opened it. HTTPS does not mean a site is trustworthy.
      </p>
    </section>
  );
}

const intelText = {
  not_requested: 'not used',
  checked_no_match: 'checked, no match (this does not mean safe)',
  match: 'match found',
  unavailable: 'unavailable',
  timeout: 'timed out',
  error: 'error',
} as const;

export function ReportPage() {
  const { result, clear } = useInvestigation();
  const navigate = useNavigate();
  const toast = useToast();
  const [showCoach, setShowCoach] = useState(false);
  const [help, setHelp] = useState(false);

  if (!result) {
    return (
      <>
        <PageHead eyebrow="Report" title="Investigation report" />
        <Body>
          <EmptyState title="No investigation open">
            <p>Reports are never stored, so there is nothing to show here yet.</p>
            <div>
              <Link to="/investigate" className="btn btn-primary">
                <Icon name="search" />
                Start an investigation
              </Link>
            </div>
          </EmptyState>
        </Body>
      </>
    );
  }

  const intel = result.intelligence;
  const inconclusive = result.verdict === 'inconclusive' || result.risk_score === null;

  return (
    <>
      <PageHead eyebrow="Report" title="Investigation report" />

      <div className="container stack" style={{ marginTop: '1.5rem' }}>
        {result.engine.mode === 'degraded_demo' && (
          <p className="notice warn">
            <strong>
              {result.engine.llm_used ? 'Partial analysis:' : 'Demo / rules-only mode:'}
            </strong>{' '}
            {result.engine.llm_used
              ? 'Some components were unavailable.'
              : 'No live AI was used for this result. Rule checks only.'}
          </p>
        )}
        {result.status === 'partial' && (
          <p className="notice warn" role="status">
            This is a partial result. Some checks could not be completed; see the limitations below.
          </p>
        )}
      </div>

      <section className={`verdict verdict--${result.verdict}`} aria-labelledby="verdict-h">
        <h2 id="verdict-h" className="sr-only">
          Verdict
        </h2>
        <div className="container verdict-grid">
          <div>
            <RiskGauge score={result.risk_score} />
            <p className="hint" style={{ textAlign: 'center' }}>
              {result.score_disclaimer}
            </p>
          </div>
          <div>
            <div className="verdict-title">
              <RiskBadge verdict={result.verdict} label={result.risk_label} />
              <ConfidenceLabel value={result.confidence} />
            </div>
            <p style={{ fontSize: 'var(--t-lg)' }}>{result.summary}</p>
            <div className="stat-row">
              <div className="stat">
                <p className="label">
                  Indicator score{' '}
                  <Tip label="What does the indicator score mean?">
                    It counts the warning signs found, weighted by how serious they are.
                  </Tip>
                </p>
                <strong>{inconclusive ? 'Not available' : `${result.risk_score} / 100`}</strong>
              </div>
              <div className="stat">
                <p className="label">Looks most like</p>
                <strong>{scamTypeLabels[result.primary_category]}</strong>
              </div>
            </div>
            {result.verdict === 'no_strong_indicators' && (
              <p className="notice" style={{ marginTop: '1rem' }}>
                No strong indicators were detected. This does not prove the sender or link is
                legitimate. If in doubt, verify independently.
              </p>
            )}
            <div className="btn-row">
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setHelp(true)}
              >
                <Icon name="book" />
                How to read this report
              </button>
            </div>
          </div>
        </div>
      </section>

      <div className="container page-body" style={{ paddingTop: 0 }}>
        <nav className="jump" aria-label="Report sections">
          <a href="#sec-actions">Next steps</a>
          <a href="#sec-lens">Decoder Lens</a>
          <a href="#sec-dna">Scam DNA</a>
          <a href="#sec-sources">Sources</a>
          <a href="#sec-coach">Safety plan</a>
          <a href="#sec-share">Share</a>
        </nav>

        <section id="sec-actions" className="block" aria-labelledby="actions-h">
          <div className="card-head">
            <span className="icon-tile amber">
              <Icon name="flag" />
            </span>
            <h2 id="actions-h">What to do now</h2>
          </div>
          <ol>
            {result.recommended_actions.map((a, i) => (
              <li key={i}>
                <strong>{a.title}.</strong> {a.description}
              </li>
            ))}
          </ol>
        </section>

        {result.extraction.truncated && (
          <p className="notice warn">The text was too long and was shortened before analysis.</p>
        )}
        {!result.extraction.complete && (
          <p className="notice warn">
            The text could not be read completely. Pasting the text, or a clearer image, will give a
            better result.
          </p>
        )}

        <div id="sec-lens" className="block">
          <DecoderLens text={result.extraction.text} findings={result.findings} />
        </div>
        <div id="sec-dna" className="block">
          <ScamTimeline stages={result.scam_dna} findings={result.findings} />
        </div>
        <div className="report-cols block">
          <UrlDetails result={result} />

          <section id="sec-sources" className="block" aria-labelledby="src-h">
            <div className="card-head">
              <span className="icon-tile">
                <Icon name="globe" />
              </span>
              <h2 id="src-h">Sources and limits</h2>
            </div>
            <p>
              Reputation lookup: <strong>{intelText[intel.status]}</strong>
              {intel.checked_at && ` · ${new Date(intel.checked_at).toLocaleString()}`}
            </p>
            {intel.disclosure && <p className="hint">{intel.disclosure}</p>}
            <ul>
              {result.limitations.map((l) => (
                <li key={l}>{l}</li>
              ))}
            </ul>
            <Accordion title="Technical details">
              <dl className="detail">
                <dt>Engine mode</dt>
                <dd>{result.engine.mode === 'live' ? 'Live' : 'Demo / rules-only'}</dd>
                <dt>AI used</dt>
                <dd>{result.engine.llm_used ? 'Yes' : 'No'}</dd>
                <dt>Rules version</dt>
                <dd>{result.engine.rules_version}</dd>
                <dt>Text read by</dt>
                <dd>{result.extraction.method.replace(/_/g, ' ')}</dd>
              </dl>
              {result.engine.notes.length > 0 && (
                <ul>
                  {result.engine.notes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              )}
            </Accordion>
          </section>
        </div>

        <div className="report-cols block">
          <section id="sec-coach" className="block" aria-labelledby="coach-q">
            <div className="card-head">
              <span className="icon-tile amber">
                <Icon name="heart" />
              </span>
              <h2 id="coach-q">Did you already click or reply?</h2>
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
                Get a safety plan
              </button>
            )}
          </section>

          <div id="sec-share">
            <FamilyRelay result={result} />
          </div>
        </div>

        <div className="btn-row">
          <Link to="/investigate" className="btn btn-secondary">
            <Icon name="search" />
            Investigate something else
          </Link>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              clear();
              toast('Investigation cleared from this page.');
              navigate('/investigate');
            }}
          >
            <Icon name="trash" />
            Clear this investigation
          </button>
        </div>

        <Drawer open={help} onClose={() => setHelp(false)} title="How to read this report">
          <div className="stack">
            <p>
              <strong>Indicator score.</strong> A count of the warning signs found, weighted by
              seriousness. It is an indicator, not the probability that something is a scam.
            </p>
            <p>
              <strong>Confidence.</strong> How complete and well-supported the evidence was. A
              result can be serious but have low confidence if the message was cut short.
            </p>
            <p>
              <strong>Highlights.</strong> Each highlighted phrase is the exact text behind a
              finding. We drop any evidence we cannot match to your original text.
            </p>
            <p>
              <strong>No strong indicators.</strong> This never means safe. Always verify through
              contact details you already trust.
            </p>
          </div>
        </Drawer>
      </div>
    </>
  );
}
