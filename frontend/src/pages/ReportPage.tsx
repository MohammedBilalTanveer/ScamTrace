import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ConfidenceLabel, RiskBadge } from '../components/ui/Badges';
import { EmptyState } from '../components/ui/Feedback';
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
    <section aria-labelledby="url-h" className="card">
      <h2 id="url-h">Link details</h2>
      <dl className="detail">
        <dt>Address</dt>
        <dd style={{ overflowWrap: 'anywhere' }}>{u.display_url}</dd>
        <dt>Host</dt>
        <dd>{u.host_ascii}</dd>
        <dt>Flags</dt>
        <dd>
          {[u.is_ip_literal && 'IP address', u.is_punycode && 'International characters', u.is_shortener && 'Link shortener']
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
      <p className="hint">We analysed the address only. We never opened it. HTTPS does not mean a site is trustworthy.</p>
    </section>
  );
}

export function ReportPage() {
  const { result, clear } = useInvestigation();
  const navigate = useNavigate();
  const [showCoach, setShowCoach] = useState(false);

  if (!result) {
    return (
      <div className="stack">
        <h1>Investigation report</h1>
        <EmptyState title="No investigation open">
          <p>Reports are never stored, so there is nothing to show here yet.</p>
          <Link to="/investigate" className="btn btn-primary">
            Start an investigation
          </Link>
        </EmptyState>
      </div>
    );
  }

  const intel = result.intelligence;
  const inconclusive = result.verdict === 'inconclusive' || result.risk_score === null;

  return (
    <div className="stack">
      <h1>Investigation report</h1>

      {result.engine.mode === 'degraded_demo' && (
        <p className="notice warn">
          <strong>{result.engine.llm_used ? 'Partial analysis:' : 'Demo / rules-only mode:'}</strong>{' '}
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

      <section className="card" aria-labelledby="verdict-h">
        <h2 id="verdict-h" className="sr-only">
          Verdict
        </h2>
        <div className="report-head">
          <div>
            <RiskBadge verdict={result.verdict} label={result.risk_label} />
            <p style={{ marginTop: '0.8rem' }}>
              <ConfidenceLabel value={result.confidence} />
            </p>
          </div>
          <div>
            <p className="label">Indicator score</p>
            {inconclusive ? (
              <p className="score" aria-label="No score available">
                n/a
              </p>
            ) : (
              <>
                <p className="score">
                  {result.risk_score}
                  <span className="muted" style={{ fontSize: '1.2rem' }}>
                    {' '}
                    / 100
                  </span>
                </p>
                <div className="meter" aria-hidden="true">
                  <span style={{ width: `${result.risk_score}%` }} />
                </div>
              </>
            )}
            <p className="hint">{result.score_disclaimer}</p>
          </div>
          <div>
            <p className="label">Looks most like</p>
            <p>
              <strong>{scamTypeLabels[result.primary_category]}</strong>
            </p>
          </div>
        </div>
        <p style={{ marginTop: '1rem' }}>{result.summary}</p>
        {result.verdict === 'no_strong_indicators' && (
          <p className="notice">
            No strong indicators were detected. This does not prove the sender or link is
            legitimate. If in doubt, verify independently.
          </p>
        )}
      </section>

      <section className="card" aria-labelledby="actions-h">
        <h2 id="actions-h">What to do now</h2>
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

      <div className="card">
        <DecoderLens text={result.extraction.text} findings={result.findings} />
      </div>
      <div className="card">
        <ScamTimeline stages={result.scam_dna} findings={result.findings} />
      </div>
      <UrlDetails result={result} />

      <section className="card" aria-labelledby="src-h">
        <h2 id="src-h">Sources and limits</h2>
        <p>
          Reputation lookup:{' '}
          <strong>
            {{
              not_requested: 'not used',
              checked_no_match: 'checked, no match (this does not mean safe)',
              match: 'match found',
              unavailable: 'unavailable',
              timeout: 'timed out',
              error: 'error',
            }[intel.status]}
          </strong>
          {intel.checked_at && ` · ${new Date(intel.checked_at).toLocaleString()}`}
        </p>
        {intel.disclosure && <p className="hint">{intel.disclosure}</p>}
        <ul>
          {result.limitations.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
      </section>

      <section className="card" aria-labelledby="coach-q">
        <h2 id="coach-q">Did you already click or reply?</h2>
        {showCoach ? (
          <SafetyCoach />
        ) : (
          <button type="button" className="btn btn-secondary" onClick={() => setShowCoach(true)}>
            Get a safety plan
          </button>
        )}
      </section>

      <div className="card">
        <FamilyRelay result={result} />
      </div>

      <div className="btn-row">
        <Link to="/investigate" className="btn btn-secondary">
          Investigate something else
        </Link>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => {
            clear();
            navigate('/investigate');
          }}
        >
          Clear this investigation
        </button>
      </div>
    </div>
  );
}
