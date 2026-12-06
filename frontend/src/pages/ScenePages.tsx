import { Link, useParams } from 'react-router-dom';
import { getScenario, scenarios } from '../data/scenarios';
import { ScenePlayer } from '../features/scam-scene/ScenePlayer';

export function ScenesPage() {
  return (
    <div className="stack">
      <h1>ScamScene</h1>
      <p className="lead">
        Step into a fictional case file. Inspect the evidence, find the clues, then decide what to
        do. There is no timer and you can replay any case.
      </p>
      <div className="grid grid-2">
        {scenarios.map((s) => (
          <article key={s.id} className="card" style={{ marginTop: 0 }} aria-labelledby={`c-${s.id}`}>
            <p className="eyebrow">{s.category}</p>
            <h2 id={`c-${s.id}`}>{s.title}</h2>
            <p>
              <span className="tag">{s.difficulty}</span>
              <span className="tag">about {s.estimated_minutes} min</span>
            </p>
            <p className="muted">{s.briefing}</p>
            <Link className="btn btn-primary" to={`/scenes/${s.id}`} aria-label={`Open case: ${s.title}`}>
              Open case
            </Link>
          </article>
        ))}
      </div>
      <p className="hint">These cases are stored in your browser and work without a connection.</p>
    </div>
  );
}

export function SceneDetailPage() {
  const { id } = useParams();
  const scenario = getScenario(id);
  if (!scenario) {
    return (
      <div className="stack">
        <h1>Case not found</h1>
        <Link to="/scenes" className="btn btn-primary">
          Back to all cases
        </Link>
      </div>
    );
  }
  const index = scenarios.findIndex((s) => s.id === scenario.id);
  const next = scenarios[index + 1];
  return <ScenePlayer key={scenario.id} scenario={scenario} next={next} />;
}
