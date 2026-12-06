import { useEffect, useRef, useState } from 'react';
import { offlinePlan, situationOptions } from '../../data/coach';
import { Icon } from '../../components/ui/Icon';
import { Skeleton } from '../../components/ui/Widgets';
import { api } from '../../lib/api-client';
import type { SafetyPlan, Situation } from '../../types/api';

export function SafetyCoach({ initial }: { initial?: Situation }) {
  const [situation, setSituation] = useState<Situation | null>(initial ?? null);
  const [plan, setPlan] = useState<SafetyPlan | null>(null);
  const [offline, setOffline] = useState(false);
  const [loading, setLoading] = useState(false);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!situation) return;
    const ctl = new AbortController();
    setLoading(true);
    setOffline(false);
    api
      .coachPlan({ situation, region: 'IN', language: 'en' }, ctl.signal)
      .then((p) => {
        setPlan(p);
      })
      .catch(() => {
        if (ctl.signal.aborted) return;
        setPlan(offlinePlan(situation));
        setOffline(true);
      })
      .finally(() => {
        if (!ctl.signal.aborted) {
          setLoading(false);
          resultRef.current?.focus();
        }
      });
    return () => ctl.abort();
  }, [situation]);

  return (
    <section aria-labelledby="coach-h" className="stack">
      <h2 id="coach-h">What happened?</h2>
      <p className="notice warn">
        Never type an OTP, password or card number here. We will never ask for them.
      </p>
      <fieldset style={{ border: 0, padding: 0, margin: 0 }}>
        <legend className="label">Choose the closest match</legend>
        <div className="grid">
          {situationOptions.map((o) => (
            <label key={o.value} className="choice" style={{ fontWeight: 500 }}>
              <input
                type="radio"
                name="situation"
                value={o.value}
                checked={situation === o.value}
                onChange={() => setSituation(o.value)}
                style={{ marginRight: '0.7rem' }}
              />
              {o.label}
            </label>
          ))}
        </div>
      </fieldset>

      <div role="status" aria-live="polite" className="hint">
        {loading && (
          <>
            Preparing your plan…
            <Skeleton lines={3} />
          </>
        )}
      </div>

      <div ref={resultRef} tabIndex={-1}>
        {plan && !loading && (
          <div className="card card-hi stack" aria-label="Your safety plan">
            {offline && (
              <p className="notice warn">
                You appear to be offline from our service. This is built-in general guidance
                without regional resources.
              </p>
            )}
            <h3>
              <Icon name="flag" /> Do this first
            </h3>
            <p className="notice warn" style={{ fontSize: '1.15rem', fontWeight: 700 }}>
              {plan.urgent_first}
            </p>
            <p className="muted">This is not your fault. Scammers are good at this.</p>
            <h3>Next steps</h3>
            <ol>
              {plan.steps.map((s, i) => (
                <li key={i}>
                  <strong>{s.title}.</strong> {s.description}
                </li>
              ))}
            </ol>
            <h3>What not to do</h3>
            <ul>
              {plan.do_not.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
            <h3>Keep as evidence</h3>
            <ul>
              {plan.preserve_evidence.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
            <h3>
              <Icon name="globe" /> Official help
            </h3>
            {plan.resources.length ? (
              <ul>
                {plan.resources.map((r) => (
                  <li key={r.name}>
                    <strong>{r.name}</strong>: {r.description}{' '}
                    {r.contact && <span>Contact: {r.contact}. </span>}
                    <span className="hint">
                      Source:{' '}
                      <a href={r.source_url} rel="noopener noreferrer" target="_blank">
                        {r.source_url}
                      </a>
                      , verified {new Date(r.last_verified_at).toLocaleDateString()}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p>
                We have no verified regional contact list to show right now. Use your bank&apos;s
                official app or the contact details on your card, and your country&apos;s official
                reporting service.
              </p>
            )}
            <p className="hint">{plan.disclaimer}</p>
          </div>
        )}
      </div>
    </section>
  );
}
