import { useEffect, useReducer, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { Icon, type IconName } from '../../components/ui/Icon';
import { Steps } from '../../components/ui/Widgets';
import type { Scenario } from '../../types/scenarios';
import { initialScene, missedClues, sceneReducer, splitContent } from './sceneState';

const evidenceIcons: Record<Scenario['evidence_items'][number]['type'], IconName> = {
  message: 'message',
  profile: 'user',
  payment_request: 'wallet',
  website: 'globe',
  email_header: 'mail',
  offer: 'briefcase',
};

export function ScenePlayer({
  scenario,
  next,
  lang,
}: {
  scenario: Scenario;
  next?: Scenario;
  /** Language the scenario text is written in (may be English when a translation is missing). */
  lang?: string;
}) {
  const { t } = useTranslation('practice');
  const { t: tc } = useTranslation();
  const [state, dispatch] = useReducer(sceneReducer, initialScene);
  const debriefRef = useRef<HTMLHeadingElement>(null);
  const total = scenario.clues.length;
  const found = state.foundClues.length;
  const chosen = scenario.choices.find((c) => c.id === state.choiceId);
  const missed = missedClues(scenario, state);

  useEffect(() => {
    if (state.resolved) debriefRef.current?.focus();
  }, [state.resolved]);

  const caseSteps: { label: string; icon: IconName }[] = [
    { label: t('scene.steps.briefing'), icon: 'file' },
    { label: t('scene.steps.inspect'), icon: 'search' },
    { label: t('scene.steps.decide'), icon: 'target' },
    { label: t('scene.steps.debrief'), icon: 'check' },
  ];
  const caseCode = scenario.id
    .split('-')
    .map((w) => w[0])
    .join('')
    .toUpperCase();

  return (
    <article aria-labelledby="case-h">
      <header className="case-head">
        <div className="container case-head-grid">
          <div className="stack">
            <p className="eyebrow">
              {t('scene.caseFile')} · <span lang={lang}>{scenario.category}</span>
            </p>
            <h1 id="case-h" lang={lang}>
              {scenario.title}
            </h1>
            <p className="case-meta">
              <span className="case-stamp">
                <Icon name="folder" />
                CASE {caseCode}-001
              </span>
              <span className="tag">{t(`difficulty.${scenario.difficulty}`)}</span>
              <span className="tag">
                {t('scene.minutes', { count: scenario.estimated_minutes })}
              </span>
              <span className="tag">{t('scene.noTimer')}</span>
            </p>
          </div>
          <div className="case-progress">
            <Steps
              className="stepper"
              label={t('scene.progressLabel')}
              steps={caseSteps}
              current={state.resolved ? 4 : state.choiceId ? 2 : found > 0 ? 1 : 0}
              doneText={tc('done')}
            />
            <p className="notice" lang={lang}>
              {scenario.fictional_disclaimer}
            </p>
          </div>
        </div>
      </header>

      <div className="container page-body case-body">
        <div className="case-main stack-lg">
          <section aria-labelledby="brief-h" className="panel-glass">
            <div className="card-head">
              <span className="icon-tile amber">
                <Icon name="file" />
              </span>
              <h2 id="brief-h">{t('scene.briefing')}</h2>
            </div>
            <p lang={lang}>{scenario.briefing}</p>
            <p className="label">{t('scene.objectives')}</p>
            <ul lang={lang}>
              {scenario.learning_objectives.map((o) => (
                <li key={o}>{o}</li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="ev-h" className="stack">
            <div className="section-row">
              <h2 id="ev-h">{t('scene.evidence')}</h2>
              <div className="progress" role="status" aria-live="polite">
                <strong>{t('scene.cluesFound', { found, total })}</strong>
                <progress max={total} value={found} aria-label={t('scene.cluesLabel')} />
              </div>
            </div>
            <p className="muted">{t('scene.inspectHint')}</p>
            <div className="evidence-grid">
              {scenario.evidence_items.map((item) => {
                const clues = scenario.clues.filter((c) => c.evidence_id === item.id);
                return (
                  <div key={item.id} className="dossier" data-type={item.type}>
                    <h3>
                      <Icon name={evidenceIcons[item.type]} />
                      <span lang={lang}>{item.title}</span>{' '}
                      <span className="tag">{t(`evidenceType.${item.type}`)}</span>
                    </h3>
                    <p className="doc-body" lang={lang}>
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
                              {' '}
                              {state.foundClues.includes(part.clueId)
                                ? t('scene.clueFoundSr')
                                : t('scene.clueSr')}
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

          {!state.resolved && (
            <section aria-labelledby="decide-h" className="panel-glass stack">
              <h2 id="decide-h">{t('scene.decide')}</h2>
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
                    <span lang={lang}>{c.label}</span>
                  </button>
                ))}
              </div>
              <div role="status" aria-live="polite">
                {chosen && (
                  <div
                    className={`notice ${chosen.classification === 'unsafe' ? 'danger' : 'warn'}`}
                  >
                    <strong>
                      {chosen.classification === 'unsafe'
                        ? t('scene.risky')
                        : t('scene.notSafest')}{' '}
                    </strong>
                    <span lang={lang}>{chosen.feedback}</span>
                    <div className="btn-row">
                      <button
                        type="button"
                        className="btn btn-secondary"
                        onClick={() => dispatch({ type: 'retry' })}
                      >
                        {t('scene.chooseAgain')}
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </section>
          )}

          {state.resolved && chosen && (
            <section aria-labelledby="debrief-h" className="stack">
              <h2 id="debrief-h" ref={debriefRef} tabIndex={-1}>
                {t('scene.debrief')}
              </h2>
              <p className="notice ok">
                <strong>{t('scene.safe')} </strong>
                <span lang={lang}>{chosen.feedback}</span>
              </p>
              <div className="panel-glass" lang={lang}>
                <h3>{t('scene.howItWorked')}</h3>
                <p>{scenario.final_debrief.explanation}</p>
                <ol className="timeline">
                  {scenario.stages.map((s, i) => (
                    <li key={s.stage + i} data-step={i + 1}>
                      <strong>{s.title}.</strong> {s.description}
                    </li>
                  ))}
                </ol>
              </div>
              {missed.length > 0 && (
                <div className="panel-glass">
                  <h3>{t('scene.missed')}</h3>
                  <ul lang={lang}>
                    {missed.map((c) => (
                      <li key={c.id}>
                        <strong>{c.title}:</strong> {c.explanation}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="panel-glass">
                <h3>{t('scene.safest')}</h3>
                <ul lang={lang}>
                  {scenario.final_debrief.safest_actions.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
                <p>
                  <strong>{t('scene.takeaway')}</strong>{' '}
                  <span lang={lang}>{scenario.final_debrief.takeaway}</span>
                </p>
              </div>
              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => dispatch({ type: 'reset' })}
                >
                  <Icon name="refresh" />
                  {t('scene.replay')}
                </button>
                {next ? (
                  <Link className="btn btn-primary" to={`/scenes/${next.id}`}>
                    {t('scene.nextCase')} <span lang={lang}>{next.title}</span>
                  </Link>
                ) : (
                  <Link className="btn btn-primary" to="/scenes">
                    {t('scene.allCases')}
                  </Link>
                )}
              </div>
            </section>
          )}
        </div>

        <aside className="case-aside" aria-labelledby="board-h">
          <div className="panel-glass board-panel">
            <div className="card-head">
              <span className="icon-tile">
                <Icon name="layers" />
              </span>
              <h2 id="board-h">{t('scene.board')}</h2>
            </div>
            {found === 0 ? (
              <p className="muted">{t('scene.noClues')}</p>
            ) : (
              <ul className="board">
                {scenario.clues
                  .filter((c) => state.foundClues.includes(c.id))
                  .map((c) => (
                    <li key={c.id}>
                      <strong lang={lang}>{c.title}</strong>{' '}
                      <span className="tag">{tc(`category.${c.category}`)}</span>
                      <blockquote className="quote" lang={lang}>
                        {c.excerpt}
                      </blockquote>
                      <p lang={lang}>{c.explanation}</p>
                    </li>
                  ))}
              </ul>
            )}
            <div className="btn-row">
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={state.hintsShown >= scenario.hints.length}
                onClick={() => dispatch({ type: 'hint', max: scenario.hints.length })}
              >
                <Icon name="lightbulb" />
                {t('scene.hint', { shown: state.hintsShown, total: scenario.hints.length })}
              </button>
            </div>
            {state.hintsShown > 0 && (
              <ul aria-label={t('scene.hints')} lang={lang}>
                {scenario.hints.slice(0, state.hintsShown).map((h) => (
                  <li key={h}>{h}</li>
                ))}
              </ul>
            )}
          </div>
        </aside>
      </div>
    </article>
  );
}
