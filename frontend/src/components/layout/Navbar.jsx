import React, { useState } from 'react';
import { useLocation, useNavigate, Link } from 'react-router-dom';
import {
  Menu,
  RefreshCw,
  Layers,
  Search,
  Map as MapIcon,
  Sparkles,
  Activity
} from 'lucide-react';

export default function Navbar({ onToggleSidebar }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [quickSearch, setQuickSearch] = useState('');

  const titleMap = {
    '/': {
      title: 'Command Center',
      subtitle: 'Real-time transit network overview, AI predictions & fleet health',
      badge: 'Overview'
    },
    '/map': {
      title: 'Live GIS Route Map',
      subtitle: 'Interactive city map with crowded, balanced & underutilized corridors',
      badge: 'GIS Map'
    },
    '/upload': {
      title: 'Upload Bus Data',
      subtitle: 'Validate and ingest standard GTFS timetable files',
      badge: 'Ingestion'
    },
    '/clustering': {
      title: 'Route Groups & Patterns',
      subtitle: 'Unsupervised K-Means & DBSCAN route segmentation',
      badge: 'Clustering'
    },
    '/predictions': {
      title: 'Route Performance Check',
      subtitle: 'Random Forest & XGBoost route status classifications',
      badge: 'AI Models'
    },
    '/optimization': {
      title: 'Route Improvement Suggestions',
      subtitle: 'Actionable merge, split & frequency adjustments',
      badge: 'Optimizer'
    },
    '/scenario': {
      title: 'Before & After Comparison',
      subtitle: 'Simulated network impact of proposed schedule changes',
      badge: 'Simulation'
    },
    '/reports': {
      title: 'Download Reports',
      subtitle: 'Export model predictions, clusters & optimization CSVs',
      badge: 'Exports'
    }
  };

  const current = titleMap[location.pathname] || {
    title: 'RouteRanker Dashboard',
    subtitle: 'Public Transit Route Analysis',
    badge: 'System'
  };

  const handleQuickSearch = (e) => {
    e.preventDefault();
    if (!quickSearch.trim()) return;
    navigate(`/map?search=${encodeURIComponent(quickSearch.trim())}`);
    setQuickSearch('');
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 w-full items-center justify-between border-b border-slate-800/80 bg-slate-950/80 px-4 sm:px-6 backdrop-blur-xl shadow-lg shadow-black/20">
      {/* Left: Mobile Menu + Page Title */}
      <div className="flex items-center gap-3.5 min-w-0">
        <button
          onClick={onToggleSidebar}
          className="rounded-xl border border-slate-800 bg-slate-900/80 p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white lg:hidden"
          aria-label="Toggle Menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-2.5">
            <h2 className="truncate text-base font-bold tracking-tight text-white">
              {current.title}
            </h2>
            <span className="hidden sm:inline-flex items-center rounded-md border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-indigo-300">
              {current.badge}
            </span>
          </div>
          <p className="hidden truncate text-xs text-slate-400 md:block">
            {current.subtitle}
          </p>
        </div>
      </div>

      {/* Right: Quick Route Jump + Network Pill + Actions */}
      <div className="flex items-center gap-2.5">
        {/* Quick Route Search Jump */}
        {location.pathname !== '/map' && (
          <form onSubmit={handleQuickSearch} className="relative hidden xl:block">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={quickSearch}
              onChange={(e) => setQuickSearch(e.target.value)}
              placeholder="Find route on map (e.g. 219)..."
              className="w-56 rounded-xl border border-slate-800 bg-slate-900/80 py-1.5 pl-8 pr-3 text-xs text-slate-200 placeholder-slate-500 transition-all focus:w-64 focus:border-indigo-500 focus:bg-slate-900 focus:outline-none"
            />
          </form>
        )}

        {/* Quick Live Map Button */}
        {location.pathname !== '/map' && (
          <Link
            to="/map"
            className="hidden sm:inline-flex items-center gap-1.5 rounded-xl border border-indigo-500/30 bg-indigo-600/15 px-3 py-1.5 text-xs font-semibold text-indigo-300 transition hover:bg-indigo-600 hover:text-white"
          >
            <MapIcon className="h-3.5 w-3.5" />
            <span>Live Map</span>
          </Link>
        )}

        {/* Active Network Status Pill */}
        <div className="hidden items-center gap-2 rounded-xl border border-slate-800 bg-slate-900/90 px-3 py-1.5 md:flex">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>
          <span className="text-xs font-medium text-slate-200">Hyderabad TGSRTC</span>
          <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
            GTFS
          </span>
        </div>

        {/* Refresh Button */}
        <button
          onClick={() => window.location.reload()}
          title="Refresh Data"
          className="flex items-center justify-center rounded-xl border border-slate-800 bg-slate-900/80 p-2 text-slate-400 transition hover:border-slate-700 hover:bg-slate-800 hover:text-white"
        >
          <RefreshCw className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
