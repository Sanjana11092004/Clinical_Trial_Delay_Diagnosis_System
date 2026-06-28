
import { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { DataProvider } from '@/context/DataContext';
import { MainLayout } from '@/components/layout/MainLayout';
import { LoadingState } from '@/components/shared/StateDisplay';

const DashboardOverview = lazy(() => import('@/pages/DashboardOverview'));
const AnalyticsPage = lazy(() => import('@/pages/AnalyticsPage'));
const RCAPage = lazy(() => import('@/pages/RCAPage'));
const AIInsightsPage = lazy(() => import('@/pages/AIInsightsPage'));
const RecommendationsPage = lazy(() => import('@/pages/RecommendationsPage'));
const UploadPage = lazy(() => import('@/pages/UploadPage'));

function App() {
  return (
    <DataProvider>
      <BrowserRouter>
        <Suspense fallback={<LoadingState message="Loading page..." />}>
          <Routes>
            <Route path="/" element={<MainLayout />}>
              <Route index element={<DashboardOverview />} />
              <Route path="analytics" element={<AnalyticsPage />} />
              <Route path="rca" element={<RCAPage />} />
              <Route path="insights" element={<AIInsightsPage />} />
              <Route path="recommendations" element={<RecommendationsPage />} />
              <Route path="upload" element={<UploadPage />} />
            </Route>
          </Routes>
        </Suspense>
      </BrowserRouter>
    </DataProvider>
  );
}

export default App;
