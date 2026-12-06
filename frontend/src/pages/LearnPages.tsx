import { useState } from 'react';
import { Icon, type IconName } from '../components/ui/Icon';
import { Body, PageHead } from '../components/ui/Widgets';
import { labCards, type LabAnswer } from '../data/lab';
import { patterns } from '../data/patterns';
import { SafetyCoach } from '../features/safety-coach/SafetyCoach';

export function CoachPage() {
  return (
    <>
      <PageHead eyebrow="Safety Coach" title="Safety Coach">
        Tell us what happened and get a short, prioritised plan. No judgement, and nothing you
        choose is stored.
      </PageHead>
      <Body>
        <SafetyCoach />
      </Body>
    </>
  );
}

const options: { value: LabAnswer; label: string }[] = [
  { value: 'suspicious', label: 'Looks like a scam' },
  { value: 'verify', label: 'Could be real. I would verify first' },
  { value: 'fine', label: 'Looks fine' },
];

export function LabPage() {
  const [answers, setAnswers] = useState<Record<string, LabAnswer>>({});
  const done = Object.keys(answers).length;
  const correct = labCards.filter((c) => answers[c.id] === c.answer).length;

  return (
    <>
      <PageHead eyebrow="Awareness Lab" title="Awareness Lab">
        Quick practice with fictional messages. No timer, and nothing here is a real message or
        link. The goal is learning, not a grade.
      </PageHead>
      <Body>
        <div
          className="card card-hi progress"
          role="status"
          aria-live="polite"
          style={{ marginBottom: '1rem' }}
        >
          <strong>
            {done} of {labCards.length} answered
          </strong>
          <progress max={labCards.length} value={done} aria-label="Messages answered" />
          {done === labCards.length && (
            <span>
              You matched {correct} of {labCards.length}
            </span>
          )}
        </div>
        <div className="stack">
          {labCards.map((card, i) => {
            const chosen = answers[card.id];
            return (
              <fieldset key={card.id} className="card">
                <legend className="label">
                  <span className="feature-num">MESSAGE {i + 1}</span>
                </legend>
                <blockquote className="quote">{card.message}</blockquote>
                <div className="grid" style={{ marginTop: '0.9rem' }}>
                  {options.map((o) => (
                    <label key={o.value} className="choice" style={{ fontWeight: 500, margin: 0 }}>
                      <input
                        type="radio"
                        name={card.id}
                        value={o.value}
                        checked={chosen === o.value}
                        onChange={() => setAnswers((a) => ({ ...a, [card.id]: o.value }))}
                      />
                      {o.label}
                    </label>
                  ))}
                </div>
                <div role="status" aria-live="polite">
                  {chosen && (
                    <p
                      className={`notice ${chosen === card.answer ? 'ok' : 'warn'}`}
                      style={{ marginTop: '0.9rem' }}
                    >
                      <strong>
                        {chosen === card.answer ? 'Good call. ' : 'Worth a second look. '}
                      </strong>
                      {card.why}
                    </p>
                  )}
                </div>
              </fieldset>
            );
          })}
        </div>
        <div className="btn-row">
          <button type="button" className="btn btn-secondary" onClick={() => setAnswers({})}>
            <Icon name="refresh" />
            Restart
          </button>
        </div>
      </Body>
    </>
  );
}

const patternIcons: Record<string, IconName> = {
  kyc: 'bank',
  job: 'briefcase',
  delivery: 'package',
  investment: 'wallet',
  authority: 'flag',
  remote: 'phone',
};

export function RadarPage() {
  return (
    <>
      <PageHead eyebrow="Scam Radar" title="Scam Radar" />
      <Body>
        <p className="notice" style={{ marginBottom: '1.5rem' }}>
          <strong>Curated training examples.</strong> These are written by us to teach common
          patterns. They are not live reports or statistics from anywhere in the world.
        </p>
        <div className="grid grid-2">
          {patterns.map((p) => (
            <article key={p.id} className="card card-interactive" aria-labelledby={`p-${p.id}`}>
              <div className="card-head">
                <span className="icon-tile">
                  <Icon name={patternIcons[p.id] ?? 'radar'} />
                </span>
                <p className="eyebrow" style={{ margin: 0 }}>
                  Curated training example
                </p>
              </div>
              <h2 id={`p-${p.id}`}>{p.title}</h2>
              <p className="label">Common tactics</p>
              <p>
                {p.tactics.map((t) => (
                  <span key={t} className="tag">
                    {t}
                  </span>
                ))}
              </p>
              <blockquote className="quote">{p.example}</blockquote>
              <p className="push" style={{ marginTop: '0.9rem' }}>
                <strong>Protect yourself:</strong> {p.protect}
              </p>
            </article>
          ))}
        </div>
      </Body>
    </>
  );
}
