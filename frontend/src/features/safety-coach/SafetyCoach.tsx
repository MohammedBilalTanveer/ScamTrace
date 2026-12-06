import { useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ContentFallbackNotice, TranslationStatusNotice } from '../../components/ui/Feedback';
import { Icon } from '../../components/ui/Icon';
import { ReadAloud } from '../../components/ui/ReadAloud';
import { Skeleton } from '../../components/ui/Widgets';
import type { CoachPlanText } from '../../data/localized';
import { useLearningContent } from '../../hooks/useLearningContent';
import { langTag } from '../../i18n/config';
import { formatDate } from '../../i18n/format';
import { useUiLanguage } from '../../i18n/useLocale';
import { api } from '../../lib/api-client';
import {
  situations,
  type Language,
  type Resource,
  type Situation,
  type TranslationStatus,
} from '../../types/api';

type Region = 'IN' | 'generic';

interface ShownPlan extends CoachPlanText {
  resources: Resource[];
  disclaimer: string;
  /** Language the plan text is in. */
  lang: string;
  status: TranslationStatus;
  rendered: Language;
  offline: boolean;
}

export function SafetyCoach({ initial }: { initial?: Situation }) {
  const { t } = useTranslation('coach');
  const ui = useUiLanguage();
  const { content } = useLearningContent();
  const [situation, setSituation] = useState<Situation | null>(initial ?? null);
  const [region, setRegion] = useState<Region>('IN');
  const [plan, setPlan] = useState<ShownPlan | null>(null);
  const [loading, setLoading] = useState(false);
  const resultRef = useRef<HTMLDivElement>(null);
  const regionId = useId();
  const coach = content.coach;

  useEffect(() => {
    if (!situation) return;
    const ctl = new AbortController();
    setLoading(true);
    api
      .coachPlan({ situation, region, response_language: ui }, ctl.signal)
      .then((p) => {
        setPlan({
          urgent_first: p.urgent_first,
          steps: p.steps,
          do_not: p.do_not,
          preserve_evidence: p.preserve_evidence,
          resources: p.resources,
          disclaimer: p.disclaimer,
          lang: langTag(p.language),
          status: p.translation_status,
          rendered: p.language,
          offline: false,
        });
      })
      .catch(() => {
        if (ctl.signal.aborted) return;
        const local = coach.plans[situation];
        setPlan({
          ...local,
          resources: [],
          disclaimer: coach.disclaimer.text,
          lang: local.lang,
          status: local.lang === 'en' ? (ui === 'en' ? 'reviewed' : 'fallback') : 'unreviewed',
          rendered: local.lang,
          offline: true,
        });
      })
      .finally(() => {
        if (!ctl.signal.aborted) {
          setLoading(false);
          resultRef.current?.focus();
        }
      });
    return () => ctl.abort();
  }, [situation, region, ui, coach]);

  return (
    <section aria-labelledby="coach-h" className="coach stack">
      <h2 id="coach-h">{t('whatHappened')}</h2>
      <p className="notice warn">{t('neverType')}</p>
      <ContentFallbackNotice fallback={content.fallback} />
      <fieldset>
        <legend className="label">{t('chooseClosest')}</legend>
        <div className="situation-grid">
          {situations.map((s) => (
            <label key={s} className="choice situation-tile" lang={coach.situationLabels[s].lang}>
              <input
                type="radio"
                name="situation"
                value={s}
                checked={situation === s}
                onChange={() => setSituation(s)}
              />
              <span>{coach.situationLabels[s].text}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className="field-narrow">
        <label htmlFor={regionId}>{t('region.label')}</label>
        <select
          id={regionId}
          value={region}
          onChange={(e) => setRegion(e.target.value as Region)}
          aria-describedby={`${regionId}-hint`}
        >
          <option value="IN">{t('region.IN')}</option>
          <option value="generic">{t('region.generic')}</option>
        </select>
        <p className="hint" id={`${regionId}-hint`}>
          {t('region.hint')}
        </p>
      </div>

      <div role="status" aria-live="polite" className="hint">
        {loading && (
          <>
            {t('preparing')}
            <Skeleton lines={3} />
          </>
        )}
      </div>

      <div ref={resultRef} tabIndex={-1}>
        {plan && !loading && (
          <div className="plan-card stack" aria-label={t('planLabel')}>
            {plan.offline && <p className="notice warn">{t('offline')}</p>}
            <TranslationStatusNotice status={plan.status} rendered={plan.rendered} requested={ui} />
            <ReadAloud
              label={t('readAloud')}
              language={plan.lang}
              text={[
                plan.urgent_first,
                ...plan.steps.map((step) => `${step.title}. ${step.description}`),
                ...plan.do_not,
                ...plan.preserve_evidence,
                plan.disclaimer,
              ].join('\n')}
            />
            <div className="do-first">
              <h3>
                <Icon name="flag" /> {t('doFirst')}
              </h3>
              <p lang={plan.lang}>{plan.urgent_first}</p>
            </div>
            <p className="muted">{t('notYourFault')}</p>
            <h3>{t('nextSteps')}</h3>
            <ol className="plan-steps" lang={plan.lang}>
              {plan.steps.map((s, i) => (
                <li key={i} data-priority={s.priority}>
                  <span className={`prio prio-${s.priority}`} lang={ui}>
                    {t(`priority.${s.priority}`)}
                  </span>
                  <strong>{s.title}.</strong> {s.description}
                </li>
              ))}
            </ol>
            <div className="plan-cols">
              <div>
                <h3>{t('doNot')}</h3>
                <ul lang={plan.lang}>
                  {plan.do_not.map((d) => (
                    <li key={d}>{d}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3>{t('evidence')}</h3>
                <ul lang={plan.lang}>
                  {plan.preserve_evidence.map((d) => (
                    <li key={d}>{d}</li>
                  ))}
                </ul>
              </div>
            </div>
            <h3>
              <Icon name="globe" /> {t('officialHelp')}
            </h3>
            {region === 'generic' && <p className="notice">{t('region.unavailable')}</p>}
            {plan.resources.length ? (
              <ul>
                {plan.resources.map((r) => (
                  <li key={r.name}>
                    <strong>{r.name}</strong>: {r.description}{' '}
                    {r.contact && <span>{t('contact', { contact: r.contact })} </span>}
                    <span className="hint">
                      {t('source')}{' '}
                      <a href={r.source_url} rel="noopener noreferrer" target="_blank">
                        {r.source_url}
                      </a>
                      {', '}
                      {t('verified', { date: formatDate(r.last_verified_at, ui) })}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p>{t('noResources')}</p>
            )}
            <p className="hint" lang={plan.lang}>
              {plan.disclaimer}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
