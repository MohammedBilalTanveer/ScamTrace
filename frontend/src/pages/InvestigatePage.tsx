import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useLocation, useNavigate } from 'react-router-dom';
import { Icon } from '../components/ui/Icon';
import { Body, PageHead } from '../components/ui/Widgets';
import { getSample, sampleCases } from '../data/samples';
import { InvestigationForm, type Mode } from '../features/analysis/InvestigationForm';

/** Router state used by the home page to prefill a fictional sample (an id, never content). */
interface InvestigateState {
  sampleId?: string;
}

export function InvestigatePage() {
  const { t } = useTranslation('investigate');
  const { t: tc } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState<Mode>('text');
  const routeSample = (location.state as InvestigateState | null)?.sampleId;
  const [sampleId, setSampleId] = useState(() => getSample(routeSample)?.id);
  // Remount the form when a sample is loaded from the aside so the textarea is prefilled.
  const [formKey, setFormKey] = useState(0);

  function loadSample() {
    const next =
      sampleCases[(sampleCases.findIndex((s) => s.id === sampleId) + 1) % sampleCases.length]!;
    setSampleId(next.id);
    setMode('text');
    setFormKey((k) => k + 1);
  }

  return (
    <>
      <PageHead eyebrow={t('eyebrow')} title={t('title')}>
        {t('lead')}
      </PageHead>
      <Body>
        <div className="invest-layout">
          <div className="panel-glass panel-main">
            {sampleId && (
              <p className="notice sample-notice" role="status">
                <strong>{tc('fictional')}.</strong> {t('sampleLoaded')}
              </p>
            )}
            <InvestigationForm
              key={formKey}
              onDone={() => navigate('/report')}
              initialSampleId={sampleId}
              onModeChange={setMode}
            />
          </div>
          <aside className="invest-aside" aria-label={t('aside.checksTitle')}>
            <section className="panel-glass" aria-labelledby="checks-h">
              <div className="card-head">
                <span className="icon-tile">
                  <Icon name="target" />
                </span>
                <h2 id="checks-h">{t('aside.checksTitle')}</h2>
              </div>
              <p>{t(`aside.checks.${mode}`)}</p>
              <ul className="tick-list">
                <li>{t('aside.tips.t1')}</li>
                <li>{t('aside.tips.t2')}</li>
                <li>{t('aside.tips.t3')}</li>
              </ul>
            </section>
            <section className="panel-glass" aria-labelledby="links-h">
              <div className="card-head">
                <span className="icon-tile amber">
                  <Icon name="shield-check" />
                </span>
                <h2 id="links-h">{t('aside.linksTitle')}</h2>
              </div>
              <p className="muted">{t('aside.linksBody')}</p>
            </section>
            <section className="panel-glass" aria-labelledby="sample-h">
              <h2 id="sample-h">{t('aside.sampleTitle')}</h2>
              <p className="muted">{t('aside.sampleBody')}</p>
              <button type="button" className="btn btn-secondary btn-sm" onClick={loadSample}>
                <Icon name="file" />
                {t('aside.sampleButton')}
              </button>
            </section>
          </aside>
        </div>
      </Body>
    </>
  );
}
