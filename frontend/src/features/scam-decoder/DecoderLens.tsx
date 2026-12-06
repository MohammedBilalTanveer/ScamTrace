import { useMemo, useRef, useState } from 'react';
import { Icon } from '../../components/ui/Icon';
import { Switch } from '../../components/ui/Widgets';
import { categoryLabels, severityLabels, sourceLabels } from '../../lib/labels';
import { segmentText, validSpans } from '../../lib/text';
import type { Finding } from '../../types/api';

interface Props {
  text: string;
  findings: Finding[];
}

/**
 * Renders the analysed text as plain text (React escapes it; no HTML injection) and marks only
 * evidence whose offsets exactly reproduce the quote. Findings without a verifiable span are
 * still reachable from the list below, so nothing relies on a possibly wrong highlight.
 */
export function DecoderLens({ text, findings }: Props) {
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
  const unmarked = findings.length - new Set(spans.map((s) => s.findingIndex)).size;

  const current = selected !== null ? findings[selected] : undefined;

  function choose(i: number) {
    setSelected(i);
    // On narrow screens the detail panel sits below the list: bring it into view.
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
    <section aria-labelledby="lens-h" className="stack">
      <div className="card-head">
        <span className="icon-tile">
          <Icon name="search" />
        </span>
        <h2 id="lens-h">Scam Decoder Lens</h2>
      </div>
      <p className="muted">
        Highlighted phrases are the exact words behind each finding. Select one to see why it
        matters.
      </p>

      <div className="lens-layout">
        <div className="stack">
          <Switch
            label="Highlight evidence in the text"
            checked={highlight}
            onChange={setHighlight}
          />
          <div
            className="lens-text"
            lang="und"
            role="region"
            aria-label="Submitted text with highlights"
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
                  aria-pressed={selected === idx}
                  onClick={() => choose(idx)}
                >
                  <span className="sr-only">Evidence {idx + 1}: </span>
                  {seg.text}
                  <span className="marker-num" aria-hidden="true">
                    {idx + 1}
                  </span>
                </button>
              );
            })}
          </div>

          {unmarked > 0 && (
            <p className="notice" role="note">
              {unmarked} finding{unmarked === 1 ? '' : 's'} could not be highlighted in the text
              (for example, link structure checks). They are listed below.
            </p>
          )}

          <div className="btn-row" style={{ marginTop: 0 }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => step(-1)}
              disabled={!findings.length}
            >
              <Icon name="arrow-up" />
              Previous finding
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => step(1)}
              disabled={!findings.length}
            >
              <Icon name="chevron-down" />
              Next finding
            </button>
          </div>

          <h3 id="findings-h">All findings ({findings.length})</h3>
          {findings.length === 0 ? (
            <p>No specific evidence was found. That does not prove the message is legitimate.</p>
          ) : (
            <ul className="finding-list" aria-labelledby="findings-h">
              {findings.map((f, i) => (
                <li key={f.id}>
                  <button
                    type="button"
                    className="finding-btn"
                    aria-pressed={selected === i}
                    onClick={() => choose(i)}
                  >
                    <span className="sev" aria-hidden="true">
                      {i + 1}
                    </span>
                    <span>
                      <strong>
                        {i + 1}. {f.title}
                      </strong>{' '}
                      <span className="muted">
                        — {categoryLabels[f.category]}, {severityLabels[f.severity].toLowerCase()}{' '}
                        severity
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="lens-aside" ref={panelRef} aria-live="polite" aria-atomic="true">
          {current ? (
            <div
              className="detail-panel"
              role="group"
              aria-label={`Evidence ${selected! + 1} details`}
            >
              <h3>
                {selected! + 1}. {current.title}
              </h3>
              <dl className="detail">
                <dt>Category</dt>
                <dd>{categoryLabels[current.category]}</dd>
                <dt>Severity</dt>
                <dd>{severityLabels[current.severity]}</dd>
                <dt>Confidence</dt>
                <dd>{current.confidence}</dd>
                <dt>Source</dt>
                <dd>{sourceLabels[current.source] ?? current.source}</dd>
                {current.evidence && (
                  <>
                    <dt>Evidence</dt>
                    <dd>
                      <blockquote className="quote">{current.evidence.quote}</blockquote>
                      {current.evidence.component && (
                        <span className="muted">
                          Part of the link: {current.evidence.component}
                        </span>
                      )}
                    </dd>
                  </>
                )}
                <dt>Why it matters</dt>
                <dd>{current.explanation}</dd>
                <dt>Safer step</dt>
                <dd>{current.recommended_action}</dd>
              </dl>
            </div>
          ) : (
            <p className="detail-empty">
              <Icon name="eye" /> Select a highlighted phrase or a finding to see the evidence, why
              it matters, and the safer step.
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
