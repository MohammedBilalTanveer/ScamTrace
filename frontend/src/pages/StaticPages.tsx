import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { Icon, type IconName } from '../components/ui/Icon';
import { Accordion, Body, PageHead } from '../components/ui/Widgets';
import { LOCALE_STORAGE_KEY } from '../i18n/config';

const methods: { key: 'rules' | 'ai' | 'reputation'; icon: IconName }[] = [
  { key: 'rules', icon: 'list' },
  { key: 'ai', icon: 'sparkles' },
  { key: 'reputation', icon: 'globe' },
];

export function AboutPage() {
  const { t } = useTranslation('legal');
  return (
    <>
      <PageHead eyebrow={t('about.eyebrow')} title={t('about.title')}>
        {t('about.lead')}
      </PageHead>
      <Body>
        <div className="grid grid-3">
          {methods.map((m) => (
            <article key={m.key} className="panel-glass">
              <span className="icon-tile">
                <Icon name={m.icon} />
              </span>
              <h2 className="h3">{t(`about.methods.${m.key}.title`)}</h2>
              <p className="muted">{t(`about.methods.${m.key}.body`)}</p>
            </article>
          ))}
        </div>
        <div className="section-sm stack">
          <Accordion title={t('about.faq.score.q')} defaultOpen>
            <p>{t('about.faq.score.a')}</p>
          </Accordion>
          <Accordion title={t('about.faq.limits.q')}>
            <p>{t('about.faq.limits.a')}</p>
          </Accordion>
          <Accordion title={t('about.faq.links.q')}>
            <p>{t('about.faq.links.a')}</p>
          </Accordion>
          <Accordion title={t('about.faq.languages.q')}>
            <p>{t('about.faq.languages.a')}</p>
          </Accordion>
        </div>
      </Body>
    </>
  );
}

const privacyPoints = [
  'account',
  'notStored',
  'provider',
  'browser',
  'lookup',
  'clear',
  'secrets',
] as const;

export function PrivacyPage() {
  const { t } = useTranslation('legal');
  return (
    <>
      <PageHead eyebrow={t('privacy.eyebrow')} title={t('privacy.title')}>
        {t('privacy.lead')}
      </PageHead>
      <Body>
        <div className="panel-glass prose">
          <div className="card-head">
            <span className="icon-tile">
              <Icon name="lock" />
            </span>
            <h2>{t('privacy.heading')}</h2>
          </div>
          <ul className="tick-list">
            {privacyPoints.map((p) => (
              <li key={p}>{t(`privacy.points.${p}`, { key: LOCALE_STORAGE_KEY })}</li>
            ))}
          </ul>
        </div>
      </Body>
    </>
  );
}

export function AccessibilityPage() {
  const { t } = useTranslation('legal');
  return (
    <>
      <PageHead eyebrow={t('accessibility.eyebrow')} title={t('accessibility.title')} />
      <Body>
        <div className="panel-glass prose">
          <div className="card-head">
            <span className="icon-tile">
              <Icon name="eye" />
            </span>
            <h2>{t('accessibility.heading')}</h2>
          </div>
          <p>{t('accessibility.p1')}</p>
          <p>{t('accessibility.p2')}</p>
          <p>{t('accessibility.p3')}</p>
        </div>
      </Body>
    </>
  );
}

export function NotFoundPage() {
  const { t } = useTranslation('legal');
  const { t: tc } = useTranslation();
  return (
    <>
      <PageHead eyebrow="404" title={t('notFound.title')}>
        {t('notFound.lead')}
      </PageHead>
      <Body>
        <div className="empty-state">
          <span className="icon-tile amber" style={{ margin: '0 auto 1rem' }}>
            <Icon name="search" />
          </span>
          <p className="muted">{t('notFound.body')}</p>
          <Link to="/" className="btn btn-primary">
            <Icon name="arrow-right" />
            {tc('actions.goHome')}
          </Link>
        </div>
      </Body>
    </>
  );
}
