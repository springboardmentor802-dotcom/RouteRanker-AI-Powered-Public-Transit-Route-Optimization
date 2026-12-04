import React, { useState, Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Sidebar from './components/layout/Sidebar';
import Navbar from './components/layout/Navbar';
import LoadingSpinner from './components/common/LoadingSpinner';

// Route-based code splitting for fast initial load
const Overview = lazy(() => import('./pages/Overview'));
const Upload = lazy(() => import('./pages/Upload'));
const NetworkMap = lazy(() => import('./pages/NetworkMap'));
const Clustering = lazy(() => import('./pages/Clustering'));
const Predictions = lazy(() => import('./pages/Predictions'));
const Optimization = lazy(() => import('./pages/Optimization'));
const ScenarioComparison = lazy(() => import('./pages/ScenarioComparison'));
const Reports = lazy(() => import('./pages/Reports'));

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <Router>
      <div className="flex min-h-screen bg-slate-950 text-slate-100">
        {/* Responsive Sidebar */}
        <Sidebar isOpen={sidebarOpen} setIsOpen={setSidebarOpen} />

        {/* Main Content Area */}
        <div className="flex flex-1 flex-col overflow-hidden">
          <Navbar onToggleSidebar={() => setSidebarOpen(!sidebarOpen)} />
          <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
            <div className="mx-auto max-w-7xl">
              <Suspense fallback={<LoadingSpinner message="Loading module..." />}>
                <Routes>
                  <Route path="/" element={<Overview />} />
                  <Route path="/upload" element={<Upload />} />
                  <Route path="/map" element={<NetworkMap />} />
                  <Route path="/clustering" element={<Clustering />} />
                  <Route path="/predictions" element={<Predictions />} />
                  <Route path="/optimization" element={<Optimization />} />
                  <Route path="/scenario" element={<ScenarioComparison />} />
                  <Route path="/reports" element={<Reports />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </Suspense>
            </div>
          </main>
        </div>
      </div>
    </Router>
  );
}
