import { useState } from 'react';
import { labCards, type LabAnswer } from '../data/lab';
import { patterns } from '../data/patterns';
import { SafetyCoach } from '../features/safety-coach/SafetyCoach';

export function CoachPage() {
  return (
    <div className="stack">
      <h1>Safety Coach</h1>
      <p className="lead">
        Tell us what happened and get a short, prioritised plan. No judgement, and nothing you
        choose is stored.
      </p>
      <SafetyCoach />
    </div>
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
    <div className="stack">
      <h1>Awareness Lab</h1>
      <p className="lead">
        Quick practice with fictional messages. No timer, and nothing here is a real message or
        link. The goal is learning, not a grade.
      </p>
      <div role="status" aria-live="polite">
        <strong>
          {done} of {labCards.length} answered
        </strong>
        {done === labCards.length && ` · you matched ${correct} of ${labCards.length}`}
      </div>
      {labCards.map((card, i) => {
        const chosen = answers[card.id];
        return (
          <fieldset key={card.id} className="card" style={{ marginTop: 0 }}>
            <legend className="label">Message {i + 1}</legend>
            <blockquote className="quote">{card.message}</blockquote>
            <div className="grid" style={{ marginTop: '0.8rem' }}>
              {options.map((o) => (
                <label key={o.value} className="choice" style={{ fontWeight: 500 }}>
                  <input
                    type="radio"
                    name={card.id}
                    value={o.value}
                    checked={chosen === o.value}
                    onChange={() => setAnswers((a) => ({ ...a, [card.id]: o.value }))}
                    style={{ marginRight: '0.7rem' }}
                  />
                  {o.label}
                </label>
              ))}
            </div>
            <div role="status" aria-live="polite">
              {chosen && (
                <p className={`notice ${chosen === card.answer ? 'ok' : 'warn'}`}>
                  <strong>{chosen === card.answer ? 'Good call. ' : 'Worth a second look. '}</strong>
                  {card.why}
                </p>
              )}
            </div>
          </fieldset>
        );
      })}
      <button type="button" className="btn btn-secondary" onClick={() => setAnswers({})}>
        Restart
      </button>
    </div>
  );
}

export function RadarPage() {
  return (
    <div className="stack">
      <h1>Scam Radar</h1>
      <p className="notice">
        <strong>Curated training examples.</strong> These are written by us to teach common
        patterns. They are not live reports or statistics from anywhere in the world.
      </p>
      <div className="grid grid-2">
        {patterns.map((p) => (
          <article key={p.id} className="card" style={{ marginTop: 0 }} aria-labelledby={`p-${p.id}`}>
            <p className="eyebrow">Curated training example</p>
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
            <p style={{ marginTop: '0.8rem' }}>
              <strong>Protect yourself:</strong> {p.protect}
            </p>
          </article>
        ))}
      </div>
    </div>
  );
}
