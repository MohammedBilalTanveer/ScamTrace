import { Icon } from '../../components/ui/Icon';
import type { Finding, ScamStage } from '../../types/api';

const stageNames: Record<ScamStage['stage'], string> = {
  lure: 'Lure',
  trust_building: 'Trust-building',
  pressure: 'Pressure',
  requested_action: 'Requested action',
  potential_impact: 'Potential impact',
};

/** Accessible ordered list; works as the text alternative to any future graph view. */
export function ScamTimeline({ stages, findings }: { stages: ScamStage[]; findings: Finding[] }) {
  return (
    <section aria-labelledby="dna-h" className="stack">
      <div className="card-head">
        <span className="icon-tile amber">
          <Icon name="layers" />
        </span>
        <h2 id="dna-h">Scam DNA</h2>
      </div>
      {stages.length === 0 ? (
        <p>
          Not enough evidence to reconstruct an attack sequence. We only show stages that the
          evidence supports.
        </p>
      ) : (
        <>
          <p className="muted">
            The likely sequence of this attempt, built only from the evidence found.
          </p>
          <ol className="timeline">
            {stages.map((s, i) => (
              <li key={`${s.stage}-${i}`} data-step={i + 1}>
                <div className="stage-card">
                  <h3>
                    {stageNames[s.stage]}: {s.title}
                  </h3>
                  <p>{s.description}</p>
                  <p className="hint" style={{ marginBottom: 0 }}>
                    <span className="tag">
                      {s.certainty === 'supported'
                        ? 'Supported by evidence'
                        : 'Inferred, not confirmed'}
                    </span>
                    {s.finding_ids.length > 0 && (
                      <>
                        {'Based on: '}
                        {s.finding_ids
                          .map((id) => findings.find((f) => f.id === id)?.title)
                          .filter(Boolean)
                          .join(', ')}
                      </>
                    )}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  );
}
