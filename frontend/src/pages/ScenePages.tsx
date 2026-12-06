import { useTranslation } from 'react-i18next';
import { Link, useParams } from 'react-router-dom';
import { ContentFallbackNotice } from '../components/ui/Feedback';
import { Icon, type IconName } from '../components/ui/Icon';
import { Body, PageHead, Skeleton } from '../components/ui/Widgets';
import { ScenePlayer } from '../features/scam-scene/ScenePlayer';
import { useLearningContent } from '../hooks/useLearningContent';

const caseIcons: Record<string, IconName> = {
  'upfront-job-fee': 'briefcase',
  'account-suspension-alert': 'bank',
  'delivery-fee-trap': 'package',
};

export function ScenesPage() {
  const { t } = useTranslation('practice');
  const { t: tc } = useTranslation();
  const { content, loading } = useLearningContent();
  return (
    <>
      <PageHead eyebrow={t('scenes.eyebrow')} title={t('scenes.title')}>
        {t('scenes.lead')}
      </PageHead>
      <Body>
        <ContentFallbackNotice fallback={content.fallback} />
        {loading ? (
          <Skeleton lines={4} />
        ) : (
          <div className="grid grid-3 case-grid">
            {content.scenarios.map((s) => (
              <article key={s.id} className="case-card" aria-labelledby={`c-${s.id}`} lang={s.lang}>
                <div className="case-card-tab" aria-hidden="true" />
                <div className="card-head">
                  <span className="icon-tile amber">
                    <Icon name={caseIcons[s.id] ?? 'folder'} />
                  </span>
                  <p className="eyebrow" style={{ margin: 0 }}>
                    {s.category}
                  </p>
                </div>
                <h2 id={`c-${s.id}`}>{s.title}</h2>
                <p className="case-card-tags">
                  <span className="tag">{t(`difficulty.${s.difficulty}`)}</span>
                  <span className="tag">{t('scene.minutes', { count: s.estimated_minutes })}</span>
                  <span className="tag">{t('scenes.clues', { count: s.clues.length })}</span>
                </p>
                <p className="muted">{s.briefing}</p>
                <div className="push">
                  <span className="fiction-tag">{tc('fictional')}</span>
                  <Link
                    className="btn btn-primary btn-sm"
                    to={`/scenes/${s.id}`}
                    aria-label={t('scenes.openLabel', { title: s.title })}
                  >
                    {t('scenes.open')}
                    <Icon name="arrow-right" />
                  </Link>
                </div>
              </article>
            ))}
          </div>
        )}
        <p className="hint" style={{ marginTop: '1.5rem' }}>
          {t('scenes.offline')}
        </p>
      </Body>
    </>
  );
}

export function SceneDetailPage() {
  const { t } = useTranslation('practice');
  const { id } = useParams();
  const { content, loading } = useLearningContent();
  const list = content.scenarios;
  const index = list.findIndex((s) => s.id === id);
  const scenario = list[index];
  if (loading) {
    return (
      <Body>
        <div role="status" aria-label={t('scenes.loading')}>
          <Skeleton lines={6} />
        </div>
      </Body>
    );
  }
  if (!scenario) {
    return (
      <>
        <PageHead eyebrow={t('scenes.eyebrow')} title={t('scenes.notFound')} />
        <Body>
          <Link to="/scenes" className="btn btn-primary">
            <Icon name="arrow-right" />
            {t('scenes.back')}
          </Link>
        </Body>
      </>
    );
  }
  return (
    <>
      {scenario.lang !== content.language && (
        <div className="container" style={{ paddingTop: '1rem' }}>
          <ContentFallbackNotice fallback="full" />
        </div>
      )}
      <ScenePlayer
        key={`${scenario.id}-${scenario.lang}`}
        scenario={scenario}
        next={list[index + 1]}
        lang={scenario.lang}
      />
    </>
  );
}
