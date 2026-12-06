import { Link, useParams } from 'react-router-dom';
import { Icon, type IconName } from '../components/ui/Icon';
import { Body, PageHead } from '../components/ui/Widgets';
import { getScenario, scenarios } from '../data/scenarios';
import { ScenePlayer } from '../features/scam-scene/ScenePlayer';

const caseIcons: Record<string, IconName> = {
  'upfront-job-fee': 'briefcase',
  'account-suspension-alert': 'bank',
  'delivery-fee-trap': 'package',
};

export function ScenesPage() {
  return (
    <>
      <PageHead eyebrow="ScamScene" title="ScamScene">
        Step into a fictional case file. Inspect the evidence, find the clues, then decide what to
        do. There is no timer and you can replay any case.
      </PageHead>
      <Body>
        <div className="grid grid-3">
          {scenarios.map((s) => (
            <article key={s.id} className="card card-interactive" aria-labelledby={`c-${s.id}`}>
              <div className="card-head">
                <span className="icon-tile amber">
                  <Icon name={caseIcons[s.id] ?? 'folder'} />
                </span>
                <p className="eyebrow" style={{ margin: 0 }}>
                  {s.category}
                </p>
              </div>
              <h2 id={`c-${s.id}`}>{s.title}</h2>
              <p>
                <span className="tag">{s.difficulty}</span>
                <span className="tag">about {s.estimated_minutes} min</span>
                <span className="tag">{s.clues.length} clues</span>
              </p>
              <p className="muted">{s.briefing}</p>
              <div className="push">
                <Link
                  className="btn btn-primary"
                  to={`/scenes/${s.id}`}
                  aria-label={`Open case: ${s.title}`}
                >
                  Open case
                  <Icon name="arrow-right" />
                </Link>
              </div>
            </article>
          ))}
        </div>
        <p className="hint" style={{ marginTop: '1.5rem' }}>
          These cases are stored in your browser and work without a connection.
        </p>
      </Body>
    </>
  );
}

export function SceneDetailPage() {
  const { id } = useParams();
  const scenario = getScenario(id);
  if (!scenario) {
    return (
      <>
        <PageHead eyebrow="ScamScene" title="Case not found" />
        <Body>
          <Link to="/scenes" className="btn btn-primary">
            <Icon name="arrow-right" />
            Back to all cases
          </Link>
        </Body>
      </>
    );
  }
  const index = scenarios.findIndex((s) => s.id === scenario.id);
  const next = scenarios[index + 1];
  return <ScenePlayer key={scenario.id} scenario={scenario} next={next} />;
}
