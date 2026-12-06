import { useTranslation } from 'react-i18next';
import { Icon, type IconName } from '../../components/ui/Icon';
import type { Finding, ScamStage, StageName } from '../../types/api';

const order: StageName[] = [
  'lure',
  'trust_building',
  'pressure',
  'requested_action',
  'potential_impact',
];
const stageIcons: Record<StageName, IconName> = {
  lure: 'message',
  trust_building: 'user',
  pressure: 'clock',
  requested_action: 'wallet',
  potential_impact: 'octagon-alert',
};

/**
 * Scam DNA as a narrative path. The ordered list is the primary, screen-reader friendly
 * representation; the compact path above it is decorative. Stages that the evidence did not
 * support are shown as "not identified", never as proof that the step did not happen.
 */
export function ScamTimeline({
  stages,
  findings,
  reportLang,
}: {
  stages: ScamStage[];
  findings: Finding[];
  reportLang?: string;
}) {
  const { t } = useTranslation('report');
  const sorted = [...stages].sort((a, b) => order.indexOf(a.stage) - order.indexOf(b.stage));
  const present = new Set(sorted.map((s) => s.stage));
  const indexOf = (id: string) => findings.findIndex((f) => f.id === id);

  return (
    <section aria-labelledby="dna-h" className="report-section stack">
      <div className="section-head">
        <span className="icon-tile amber">
          <Icon name="layers" />
        </span>
        <div>
          <h2 id="dna-h">{t('dna.title')}</h2>
          <p className="muted">{t('dna.intro')}</p>
        </div>
      </div>
      {sorted.length === 0 ? (
        <p>{t('dna.empty')}</p>
      ) : (
        <>
          <div className="dna-path" aria-hidden="true">
            {order.map((name) => (
              <span key={name} className="dna-node" data-present={present.has(name)}>
                <Icon name={stageIcons[name]} />
                {t(`dna.stages.${name}`)}
              </span>
            ))}
          </div>
          <ol className="timeline">
            {sorted.map((s, i) => (
              <li key={`${s.stage}-${i}`} data-step={i + 1}>
                <div className="stage-card" data-certainty={s.certainty}>
                  <p className="stage-kicker">
                    {t(`dna.stages.${s.stage}`)}
                    <span className={`tag certainty-${s.certainty}`}>
                      <Icon name={s.certainty === 'supported' ? 'check-circle' : 'help'} />
                      {s.certainty === 'supported' ? t('dna.supported') : t('dna.inferred')}
                    </span>
                  </p>
                  <h3 lang={reportLang}>{s.title}</h3>
                  <p lang={reportLang}>{s.description}</p>
                  {s.finding_ids.length > 0 && (
                    <p className="hint stage-links">
                      {t('dna.basedOn')}{' '}
                      {s.finding_ids.map((id) => {
                        const idx = indexOf(id);
                        const f = findings[idx];
                        if (!f) return null;
                        return (
                          <a
                            key={id}
                            href={`#finding-${id}`}
                            className="finding-ref"
                            lang={reportLang}
                          >
                            #{idx + 1} {f.title}
                          </a>
                        );
                      })}
                    </p>
                  )}
                </div>
              </li>
            ))}
          </ol>
          {present.size < order.length && <p className="hint">{t('dna.missingNote')}</p>}
        </>
      )}
    </section>
  );
}
