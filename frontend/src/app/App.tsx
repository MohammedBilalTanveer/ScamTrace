import { lazy, Suspense, type ComponentType } from 'react';
import { useTranslation } from 'react-i18next';
import { Route, Routes } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import { Skeleton, ToastProvider } from '../components/ui/Widgets';
import { InvestigationProvider } from '../features/analysis/InvestigationContext';
import { HomePage } from '../pages/HomePage';

// Non-landing routes are split into their own bundles.
const InvestigatePage = lazy(() =>
  import('../pages/InvestigatePage').then((m) => ({ default: m.InvestigatePage })),
);
const ReportPage = lazy(() =>
  import('../pages/ReportPage').then((m) => ({ default: m.ReportPage })),
);
const ScenesPage = lazy(() =>
  import('../pages/ScenePages').then((m) => ({ default: m.ScenesPage })),
);
const SceneDetailPage = lazy(() =>
  import('../pages/ScenePages').then((m) => ({ default: m.SceneDetailPage })),
);
const CoachPage = lazy(() => import('../pages/LearnPages').then((m) => ({ default: m.CoachPage })));
const LabPage = lazy(() => import('../pages/LearnPages').then((m) => ({ default: m.LabPage })));
const RadarPage = lazy(() => import('../pages/LearnPages').then((m) => ({ default: m.RadarPage })));
const AboutPage = lazy(() =>
  import('../pages/StaticPages').then((m) => ({ default: m.AboutPage })),
);
const PrivacyPage = lazy(() =>
  import('../pages/StaticPages').then((m) => ({ default: m.PrivacyPage })),
);
const AccessibilityPage = lazy(() =>
  import('../pages/StaticPages').then((m) => ({ default: m.AccessibilityPage })),
);
const NotFoundPage = lazy(() =>
  import('../pages/StaticPages').then((m) => ({ default: m.NotFoundPage })),
);

/** Shown in the content area while a route chunk loads (header/footer stay put: no layout jump). */
function RouteFallback() {
  const { t } = useTranslation();
  return (
    <div role="status" aria-label={t('actions.loadingPage')} style={{ minHeight: '50vh' }}>
      <Skeleton lines={5} />
      <span className="sr-only">{t('actions.loading')}</span>
    </div>
  );
}

export function App() {
  return (
    <ToastProvider>
      <InvestigationProvider>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<HomePage />} />
            {[
              ['investigate', InvestigatePage],
              ['report', ReportPage],
              ['scenes', ScenesPage],
              ['scenes/:id', SceneDetailPage],
              ['coach', CoachPage],
              ['lab', LabPage],
              ['radar', RadarPage],
              ['about', AboutPage],
              ['privacy', PrivacyPage],
              ['accessibility', AccessibilityPage],
              ['*', NotFoundPage],
            ].map(([path, Page]) => {
              const Comp = Page as ComponentType;
              return (
                <Route
                  key={path as string}
                  path={path as string}
                  element={
                    <Suspense fallback={<RouteFallback />}>
                      <Comp />
                    </Suspense>
                  }
                />
              );
            })}
          </Route>
        </Routes>
      </InvestigationProvider>
    </ToastProvider>
  );
}
