import { lazy, Suspense } from 'react';
import { Route, Routes } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import { InvestigationProvider } from '../features/analysis/InvestigationContext';
import { HomePage } from '../pages/HomePage';

// Non-landing routes are split into their own bundles.
const InvestigatePage = lazy(() =>
  import('../pages/InvestigatePage').then((m) => ({ default: m.InvestigatePage })),
);
const ReportPage = lazy(() => import('../pages/ReportPage').then((m) => ({ default: m.ReportPage })));
const ScenesPage = lazy(() => import('../pages/ScenePages').then((m) => ({ default: m.ScenesPage })));
const SceneDetailPage = lazy(() =>
  import('../pages/ScenePages').then((m) => ({ default: m.SceneDetailPage })),
);
const CoachPage = lazy(() => import('../pages/LearnPages').then((m) => ({ default: m.CoachPage })));
const LabPage = lazy(() => import('../pages/LearnPages').then((m) => ({ default: m.LabPage })));
const RadarPage = lazy(() => import('../pages/LearnPages').then((m) => ({ default: m.RadarPage })));
const AboutPage = lazy(() => import('../pages/StaticPages').then((m) => ({ default: m.AboutPage })));
const PrivacyPage = lazy(() => import('../pages/StaticPages').then((m) => ({ default: m.PrivacyPage })));
const AccessibilityPage = lazy(() =>
  import('../pages/StaticPages').then((m) => ({ default: m.AccessibilityPage })),
);
const NotFoundPage = lazy(() =>
  import('../pages/StaticPages').then((m) => ({ default: m.NotFoundPage })),
);

export function App() {
  return (
    <InvestigationProvider>
      <Suspense fallback={<p role="status" className="container">Loading…</p>}>
        <Routes>
          <Route element={<AppShell />}>
            <Route index element={<HomePage />} />
            <Route path="investigate" element={<InvestigatePage />} />
            <Route path="report" element={<ReportPage />} />
            <Route path="scenes" element={<ScenesPage />} />
            <Route path="scenes/:id" element={<SceneDetailPage />} />
            <Route path="coach" element={<CoachPage />} />
            <Route path="lab" element={<LabPage />} />
            <Route path="radar" element={<RadarPage />} />
            <Route path="about" element={<AboutPage />} />
            <Route path="privacy" element={<PrivacyPage />} />
            <Route path="accessibility" element={<AccessibilityPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </Suspense>
    </InvestigationProvider>
  );
}
