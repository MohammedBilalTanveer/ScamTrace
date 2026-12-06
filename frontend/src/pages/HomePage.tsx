import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import { Icon, type IconName } from '../components/ui/Icon';
import { getSample, sampleCases, type SampleId } from '../data/samples';
import { useInvestigation } from '../features/analysis/InvestigationContext';
import { SamplePreview } from '../features/samples/SamplePreview';
import { useSampleReport } from '../features/samples/useSampleReport';

type TourKey = 'investigate' | 'understand' | 'reconstruct' | 'recover' | 'learn';
const tour: { key: TourKey; icon: IconName; to: string }[] = [
  { key: 'investigate', icon: 'search', to: '/investigate' },
  { key: 'understand', icon: 'eye', to: '/investigate' },
  { key: 'reconstruct', icon: 'layers', to: '/investigate' },
  { key: 'recover', icon: 'heart', to: '/coach' },
  { key: 'learn', icon: 'lightbulb', to: '/scenes' },
];

const steps = ['s1', 's2', 's3', 's4'] as const;
const privacyItems: {
  key: 'stored' | 'provider' | 'links' | 'lookups' | 'negative';
  icon: IconName;
}[] = [
  { key: 'stored', icon: 'lock' },
  { key: 'provider', icon: 'sparkles' },
  { key: 'links', icon: 'link' },
  { key: 'lookups', icon: 'globe' },
  { key: 'negative', icon: 'alert' },
];

/** Small, decorative fragments of the real UI (same classes as the product screens). */
function TourFragment({ k }: { k: TourKey }) {
  const { t } = useTranslation('home');
  const { t: tc } = useTranslation();
  switch (k) {
    case 'investigate':
      return (
        <div className="tabs segmented mini" aria-hidden="true">
          {(['text', 'url', 'email', 'image'] as const).map((m, i) => (
            <span key={m} className="tab" aria-selected={i === 0}>
              {t(`tour.modes.${m}`)}
            </span>
          ))}
        </div>
      );
    case 'understand':
      return (
        <p className="mini-text" aria-hidden="true" lang="en">
          Your account <span className="marker static">will be blocked today</span>. Share the{' '}
          <span className="marker static" data-severity="critical">
            OTP
          </span>
          .
        </p>
      );
    case 'reconstruct':
      return (
        <div className="dna-path mini" aria-hidden="true">
          {(['lure', 'pressure', 'requested_action'] as const).map((s) => (
            <span key={s} className="dna-node" data-present="true">
              {t(`tour.stages.${s}`)}
            </span>
          ))}
        </div>
      );
    case 'recover':
      return (
        <div className="do-first mini" aria-hidden="true">
          <strong>
            <Icon name="flag" /> {t('tour.doFirst')}
          </strong>
          <span>{t('tour.doFirstText')}</span>
        </div>
      );
    case 'learn':
      return (
        <div className="mini-progress" aria-hidden="true">
          <span className="clue-btn" data-found="true">
            {t('tour.clue')}
          </span>
          <span className="hint">{t('tour.clues')}</span>
          <span className="tag">{tc('fictional')}</span>
        </div>
      );
  }
}

export function HomePage() {
  const { t } = useTranslation('home');
  const { t: tc } = useTranslation();
  const navigate = useNavigate();
  const { loadSample } = useInvestigation();
  const build = useSampleReport();

  function openSample(id: SampleId) {
    const sample = getSample(id);
    if (!sample) return;
    loadSample(build(sample));
    navigate('/report');
  }

  function loadIntoForm(id: SampleId) {
    // Only the id travels in router state; the text comes from bundled sample data.
    navigate('/investigate', { state: { sampleId: id } });
  }

  return (
    <>
      <section className="hero" aria-labelledby="home-h">
        <div className="hero-aurora" aria-hidden="true" />
        <div className="container hero-grid">
          <div className="hero-copy">
            <p className="eyebrow">{t('hero.eyebrow')}</p>
            <h1 id="home-h">
              {t('hero.titleStart')} <span className="grad">{t('hero.titleAccent')}</span>
            </h1>
            <p className="lead">{t('hero.lead')}</p>
            <div className="btn-row">
              <Link to="/investigate" className="btn btn-primary btn-lg">
                <Icon name="search" />
                {t('hero.ctaInvestigate')}
              </Link>
              <button
                type="button"
                className="btn btn-secondary btn-lg"
                onClick={() => openSample('kyc')}
              >
                <Icon name="file" />
                {t('hero.ctaSample')}
              </button>
            </div>
            <ul className="trust-row">
              <li>
                <Icon name="user" />
                {tc('privacy.noAccount')}
              </li>
              <li>
                <Icon name="shield-check" />
                {tc('privacy.notStored')}
              </li>
              <li>
                <Icon name="link" />
                {tc('privacy.linksNotOpened')}
              </li>
            </ul>
            <p className="hero-note">
              <Icon name="info" />
              {t('hero.providerNote')}
            </p>
          </div>
          <SamplePreview onOpenReport={openSample} onLoadIntoForm={loadIntoForm} />
        </div>
      </section>

      <section className="section" aria-labelledby="try-h">
        <div className="container">
          <div className="section-intro">
            <p className="eyebrow">{t('try.eyebrow')}</p>
            <h2 id="try-h">{t('try.title')}</h2>
            <p className="muted">{t('try.lead')}</p>
          </div>
          <ul className="sample-strip">
            {sampleCases.map((s) => (
              <li key={s.id} className="sample-card">
                <div className="sample-card-head">
                  <span className="icon-tile">
                    <Icon name={s.icon} />
                  </span>
                  <div>
                    <h3>{t(`samples.${s.id}.title`)}</h3>
                    <span className="fiction-tag">{tc('fictional')}</span>
                  </div>
                </div>
                <p className="sample-excerpt" lang="en">
                  {s.text}
                </p>
                <div className="sample-actions">
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => openSample(s.id)}
                    aria-label={t('try.openLabel', { title: t(`samples.${s.id}.title`) })}
                  >
                    {t('try.open')}
                  </button>
                  <button
                    type="button"
                    className="btn btn-quiet btn-sm"
                    onClick={() => loadIntoForm(s.id)}
                    aria-label={t('try.loadLabel', { title: t(`samples.${s.id}.title`) })}
                  >
                    {t('try.load')}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="section" aria-labelledby="tour-h">
        <div className="container">
          <div className="section-intro">
            <p className="eyebrow">{t('tour.eyebrow')}</p>
            <h2 id="tour-h">{t('tour.title')}</h2>
          </div>
          <ul className="tour">
            {tour.map((item) => (
              <li key={item.key} className="tour-card">
                <div className="tour-head">
                  <span className="icon-tile">
                    <Icon name={item.icon} />
                  </span>
                  <h3>{t(`tour.${item.key}.title`)}</h3>
                </div>
                <p className="muted">{t(`tour.${item.key}.body`)}</p>
                <div className="tour-fragment">
                  <TourFragment k={item.key} />
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="section" aria-labelledby="how-h">
        <div className="container">
          <div className="section-intro">
            <h2 id="how-h">{t('how.title')}</h2>
          </div>
          <ol className="how">
            {steps.map((s, i) => (
              <li key={s}>
                <span className="num" aria-hidden="true">
                  {i + 1}
                </span>
                <h3>
                  <span className="sr-only">{t('how.stepN', { n: i + 1 })} </span>
                  {t(`how.${s}.title`)}
                </h3>
                <p className="muted">{t(`how.${s}.body`)}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="section" aria-labelledby="privacy-h">
        <div className="container">
          <div className="privacy-panel">
            <div>
              <p className="eyebrow">{t('privacy.eyebrow')}</p>
              <h2 id="privacy-h">{t('privacy.title')}</h2>
              <p className="muted">{t('privacy.lead')}</p>
              <Link to="/privacy" className="btn btn-quiet btn-sm">
                {t('privacy.more')}
                <Icon name="arrow-right" />
              </Link>
            </div>
            <ul className="privacy-list">
              {privacyItems.map((p) => (
                <li key={p.key}>
                  <Icon name={p.icon} />
                  <div>
                    <strong>{t(`privacy.items.${p.key}.title`)}</strong>
                    <p>{t(`privacy.items.${p.key}.body`)}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="section closing" aria-labelledby="cta-h">
        <div className="container closing-inner">
          <div>
            <h2 id="cta-h">{t('closing.title')}</h2>
            <p className="muted">{t('closing.body')}</p>
          </div>
          <div className="btn-row">
            <Link to="/investigate" className="btn btn-primary">
              <Icon name="search" />
              {t('closing.investigate')}
            </Link>
            <Link to="/scenes" className="btn btn-secondary">
              <Icon name="target" />
              {t('closing.practise')}
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
