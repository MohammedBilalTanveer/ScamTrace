import { useReducer, useRef, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Icon, type IconName } from '../../components/ui/Icon';
import { Steps } from '../../components/ui/Widgets';
import { categoryLabels } from '../../lib/labels';
import type { Scenario } from '../../types/scenarios';
import { initialScene, missedClues, sceneReducer, splitContent } from './sceneState';

const caseSteps: { label: string; icon: IconName }[] = [
  { label: 'Briefing', icon: 'file' },
  { label: 'Inspect evidence', icon: 'search' },
  { label: 'Decide', icon: 'target' },
  { label: 'Debrief', icon: 'check' },
];

export function ScenePlayer({ scenario, next }: { scenario: Scenario; next?: Scenario }) {
  const [state, dispatch] = useReducer(sceneReducer, initialScene);
  const debriefRef = useRef<HTMLHeadingElement>(null);
  const total = scenario.clues.length;
  const found = state.foundClues.length;
  const chosen = scenario.choices.find((c) => c.id === state.choiceId);

  useEffect(() => {
    if (state.resolved) debriefRef.current?.focus();
  }, [state.resolved]);

  return (
    <article aria-labelledby="case-h">
      <header className="case-head">
        <div className="container stack">
          <p className="eyebrow">Case file · {scenario.category}</p>
          <h1 id="case-h">{scenario.title}</h1>
          <p>
            <span className="case-stamp">
              <Icon name="folder" />
              CASE{' '}
              {scenario.id
                .split('-')
                .map((w) => w[0])
                .join('')
                .toUpperCase()}
              -001
            </span>
          </p>
          <p>
            <span className="tag">{scenario.difficulty}</span>
            <span className="tag">about {scenario.estimated_minutes} min</span>
            <span className="tag">no time limit</span>
          </p>
          <Steps
            className="stepper"
            label="Case progress"
            steps={caseSteps}
            current={state.resolved ? 4 : state.choiceId ? 2 : found > 0 ? 1 : 0}
          />
          <p className="notice">{scenario.fictional_disclaimer}</p>
        </div>
      </header>

      <div className="container page-body stack-lg">
        <section aria-labelledby="brief-h" className="block">
          <div className="card-head">
            <span className="icon-tile amber">
              <Icon name="file" />
            </span>
            <h2 id="brief-h">Briefing</h2>
          </div>
          <p>{scenario.briefing}</p>
          <p className="label">What you will practise</p>
          <ul>
            {scenario.learning_objectives.map((o) => (
              <li key={o}>{o}</li>
            ))}
          </ul>
        </section>

        <section aria-labelledby="ev-h" className="block stack">
          <h2 id="ev-h">Evidence</h2>
          <div className="progress" role="status" aria-live="polite">
            <strong>
              {found} of {total} clues found
            </strong>
            <progress max={total} value={found} aria-label="Clues found" />
          </div>
          <p className="muted">
            Select the highlighted phrases in each card to inspect them. You can decide at any time.
          </p>
          <div className="evidence-grid">
            {scenario.evidence_items.map((item) => {
              const clues = scenario.clues.filter((c) => c.evidence_id === item.id);
              return (
                <div key={item.id} className="dossier">
                  <h3>
                    <Icon name="paperclip" />
                    {item.title} <span className="tag">{item.type.replace('_', ' ')}</span>
                  </h3>
                  <p className="doc-body">
                    {splitContent(item.content, clues).map((part, i) =>
                      part.clueId ? (
                        <button
                          key={i}
                          type="button"
                          className="clue-btn"
                          data-found={state.foundClues.includes(part.clueId)}
                          onClick={() => dispatch({ type: 'inspect', clueId: part.clueId! })}
                        >
                          {part.text}
                          <span className="sr-only">
                            {state.foundClues.includes(part.clueId)
                              ? ' (clue found)'
                              : ' (possible clue, select to inspect)'}
                          </span>
                        </button>
                      ) : (
                        <span key={i}>{part.text}</span>
                      ),
                    )}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        <section aria-labelledby="board-h" className="block">
          <div className="card-head">
            <span className="icon-tile">
              <Icon name="layers" />
            </span>
            <h2 id="board-h">Evidence board</h2>
          </div>
          {found === 0 ? (
            <p className="muted">No clues yet. Inspect the evidence above.</p>
          ) : (
            <ul className="board">
              {scenario.clues
                .filter((c) => state.foundClues.includes(c.id))
                .map((c) => (
                  <li key={c.id}>
                    <strong>{c.title}</strong>{' '}
                    <span className="tag">{categoryLabels[c.category]}</span>
                    <blockquote className="quote">{c.excerpt}</blockquote>
                    <p>{c.explanation}</p>
                  </li>
                ))}
            </ul>
          )}
          <div className="btn-row">
            <button
              type="button"
              className="btn btn-secondary"
              disabled={state.hintsShown >= scenario.hints.length}
              onClick={() => dispatch({ type: 'hint', max: scenario.hints.length })}
            >
              <Icon name="lightbulb" />
              Show a hint ({state.hintsShown}/{scenario.hints.length})
            </button>
          </div>
          {state.hintsShown > 0 && (
            <ul aria-label="Hints">
              {scenario.hints.slice(0, state.hintsShown).map((h) => (
                <li key={h}>{h}</li>
              ))}
            </ul>
          )}
        </section>

        {!state.resolved && (
          <section aria-labelledby="decide-h" className="block stack">
            <h2 id="decide-h">What do you do?</h2>
            <div className="grid">
              {scenario.choices.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  className="choice"
                  aria-pressed={state.choiceId === c.id}
                  onClick={() => dispatch({ type: 'choose', choice: c })}
                >
                  <Icon name="arrow-right" />
                  {c.label}
                </button>
              ))}
            </div>
            <div role="status" aria-live="polite">
              {chosen && (
                <div className={`notice ${chosen.classification === 'unsafe' ? 'danger' : 'warn'}`}>
                  <strong>
                    {chosen.classification === 'unsafe'
                      ? 'Risky choice. '
                      : 'Not the safest choice. '}
                  </strong>
                  {chosen.feedback}
                  <div className="btn-row">
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => dispatch({ type: 'retry' })}
                    >
                      Choose again
                    </button>
                  </div>
                </div>
              )}
            </div>
          </section>
        )}

        {state.resolved && chosen && (
          <section aria-labelledby="debrief-h" className="block stack">
            <h2 id="debrief-h" ref={debriefRef} tabIndex={-1}>
              Debrief
            </h2>
            <p className="notice ok">
              <strong>Safe choice. </strong>
              {chosen.feedback}
            </p>
            <div className="card">
              <h3>How the scam worked</h3>
              <p>{scenario.final_debrief.explanation}</p>
              <ol className="timeline">
                {scenario.stages.map((s, i) => (
                  <li key={s.stage + i} data-step={i + 1}>
                    <strong>{s.title}.</strong> {s.description}
                  </li>
                ))}
              </ol>
            </div>
            {missedClues(scenario, state).length > 0 && (
              <div className="card">
                <h3>Clues you did not inspect</h3>
                <ul>
                  {missedClues(scenario, state).map((c) => (
                    <li key={c.id}>
                      <strong>{c.title}:</strong> {c.explanation}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="card">
              <h3>Safest actions</h3>
              <ul>
                {scenario.final_debrief.safest_actions.map((a) => (
                  <li key={a}>{a}</li>
                ))}
              </ul>
              <p>
                <strong>Takeaway:</strong> {scenario.final_debrief.takeaway}
              </p>
            </div>
            <div className="btn-row">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => dispatch({ type: 'reset' })}
              >
                <Icon name="refresh" />
                Replay this case
              </button>
              {next ? (
                <Link className="btn btn-primary" to={`/scenes/${next.id}`}>
                  Next case: {next.title}
                </Link>
              ) : (
                <Link className="btn btn-primary" to="/scenes">
                  All cases
                </Link>
              )}
            </div>
          </section>
        )}
      </div>
    </article>
  );
}
