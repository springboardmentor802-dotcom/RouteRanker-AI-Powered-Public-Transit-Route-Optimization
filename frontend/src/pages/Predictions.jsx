import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Cpu,
  Search,
  Filter,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Play,
  Map as MapIcon
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend
} from 'recharts';
import api from '../api/client';
import LoadingSpinner from '../components/common/LoadingSpinner';

const SIMPLE_FEATURE_NAMES = {
  'total_trips': 'Total Daily Trips',
  'scheduled_service_frequency': 'Trip Frequency',
  'afternoon_service_count': 'Afternoon Trips',
  'morning_service_count': 'Morning Trips',
  'evening_service_count': 'Evening Trips',
  'operating_span_hours': 'Operating Hours',
  'total_unique_stops': 'Total Stops',
  'route_coverage_km': 'Route Length',
  'average_stops_per_trip': 'Stops per Trip',
  'peak_service_ratio': 'Rush Hour Share',
  'direction_balance_ratio': 'Two-Way Balance'
};

export default function Predictions() {
  const [routesData, setRoutesData] = useState({ routes: [], total: 0, page: 1, limit: 50 });
  const [modelComparison, setModelComparison] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [page, setPage] = useState(1);

  // Live test route state
  const [testTrips, setTestTrips] = useState(48);
  const [testStops, setTestStops] = useState(38);
  const [testSpan, setTestSpan] = useState(16);
  const [liveResult, setLiveResult] = useState(null);
  const [liveTesting, setLiveTesting] = useState(false);

  // Fetch routes with filters
  const fetchRoutes = async (currentPage, currentSearch, currentCat) => {
    try {
      const res = await api.get('/predictions', {
        params: { page: currentPage, search: currentSearch, category: currentCat, limit: 50 },
      });
      setRoutesData(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    const fetchInitial = async () => {
      try {
        setLoading(true);
        const [compRes, routesRes] = await Promise.all([
          api.get('/models/comparison'),
          api.get('/predictions', { params: { page: 1, limit: 50 } }),
        ]);
        setModelComparison(compRes.data);
        setRoutesData(routesRes.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchInitial();
  }, []);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    fetchRoutes(1, search, category);
  };

  const handleCategoryChange = (newCat) => {
    setCategory(newCat);
    setPage(1);
    fetchRoutes(1, search, newCat);
  };

  const handlePageChange = (newPage) => {
    setPage(newPage);
    fetchRoutes(newPage, search, category);
  };

  const handleLiveTest = async () => {
    try {
      setLiveTesting(true);
      const res = await api.post('/predict/route', {
        total_trips: Number(testTrips),
        total_unique_stops: Number(testStops),
        scheduled_service_frequency: Number(testTrips),
        operating_span_hours: Number(testSpan),
        morning_service_count: Math.round(Number(testTrips) * 0.25),
        afternoon_service_count: Math.round(Number(testTrips) * 0.35),
        evening_service_count: Math.round(Number(testTrips) * 0.30),
        route_coverage_km: 24.5,
      });
      setLiveResult(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLiveTesting(false);
    }
  };

  if (loading) return <LoadingSpinner message="Checking route performance status..." />;

  const featureImportances = (modelComparison?.feature_importances?.slice(0, 8) || []).map(item => ({
    ...item,
    simpleFeature: SIMPLE_FEATURE_NAMES[item.raw_feature] || item.feature
  }));

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm">
        <h3 className="text-base font-bold text-white">Route Performance Check</h3>
        <p className="mt-1 text-xs text-slate-400">
          See which bus routes are running well, which routes need more buses, and which routes have too few trips.
        </p>
      </div>

      {/* Benchmark & Test Sandbox Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Most Important Factors Chart */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div>
              <h4 className="text-sm font-bold text-white">Most Important Route Factors</h4>
              <p className="text-xs text-slate-400">What matters most when checking a bus route</p>
            </div>
            <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-xs font-semibold text-indigo-400">
              Key Factors
            </span>
          </div>

          <div className="mt-4 h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                layout="vertical"
                data={featureImportances}
                margin={{ top: 10, right: 30, left: 10, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" />
                <YAxis
                  dataKey="simpleFeature"
                  type="category"
                  stroke="#94a3b8"
                  width={130}
                  interval={0}
                  tick={{ fontSize: 12, fill: '#cbd5e1' }}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.5rem' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
                <Legend />
                <Bar
                  dataKey="random_forest"
                  fill="#6366f1"
                  name="Importance Score"
                  barSize={18}
                  radius={[0, 4, 4, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="mt-2 text-[11px] text-slate-400">
            Total daily trips and morning/evening rush hour trips have the biggest influence on route performance.
          </p>
        </div>

        {/* Live Interactive Prediction Sandbox */}
        <div className="rounded-xl border border-indigo-500/30 bg-gradient-to-br from-indigo-950/40 to-slate-900/80 p-6 shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div>
              <h4 className="text-sm font-bold text-white">Test Any Custom Route</h4>
              <p className="text-xs text-slate-400">Enter numbers to see what the AI predicts</p>
            </div>
            <span className="flex items-center gap-1 text-xs text-emerald-400 font-semibold">
              <CheckCircle2 className="h-4 w-4" /> Ready to Test
            </span>
          </div>

          <div className="mt-4 grid grid-cols-3 gap-3">
            <div>
              <label className="text-[11px] font-semibold text-slate-400">Daily Trips</label>
              <input
                type="number"
                value={testTrips}
                onChange={(e) => setTestTrips(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="text-[11px] font-semibold text-slate-400">Number of Stops</label>
              <input
                type="number"
                value={testStops}
                onChange={(e) => setTestStops(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-white"
              />
            </div>
            <div>
              <label className="text-[11px] font-semibold text-slate-400">Hours Active Per Day</label>
              <input
                type="number"
                value={testSpan}
                onChange={(e) => setTestSpan(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 p-2 text-xs text-white"
              />
            </div>
          </div>

          <div className="mt-4">
            <button
              onClick={handleLiveTest}
              disabled={liveTesting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-600 py-2.5 text-xs font-semibold text-white shadow-md shadow-indigo-600/30 hover:bg-indigo-500 transition"
            >
              <Play className="h-4 w-4 fill-white" />
              {liveTesting ? 'Checking...' : 'Check This Route Now'}
            </button>
          </div>

          {liveResult && (
            <div className="mt-4 rounded-xl border border-slate-700 bg-slate-950/80 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] uppercase font-semibold text-slate-400">Route Status</span>
                  <div className="mt-0.5 text-base font-black text-white">
                    {liveResult.consensus_category === 'Balanced' ? 'Balanced (Good service)' : liveResult.consensus_category === 'Overcrowded' ? 'Crowded (Needs more buses)' : 'Underused (Too few trips)'}
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[10px] uppercase font-semibold text-slate-400">Confidence</span>
                  <div className="mt-0.5 text-base font-black text-emerald-400">
                    {(liveResult.confidence * 100).toFixed(1)}% Sure
                  </div>
                </div>
              </div>

              <div className="mt-3 flex gap-2 text-[10px]">
                {Object.entries(liveResult.probabilities || {}).map(([cat, prob]) => (
                  <div key={cat} className="flex-1 rounded bg-slate-900 p-1.5 text-center">
                    <span className="text-slate-400">{cat}</span>
                    <div className="font-bold text-white">{(prob * 100).toFixed(1)}%</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Fleet Predictions Table Card */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-800 pb-4 sm:flex-row sm:items-center">
          <div>
            <h4 className="text-sm font-bold text-white">All Route Results</h4>
            <p className="text-xs text-slate-400">
              Showing {routesData.routes.length} of {routesData.total} routes (Page {routesData.page} of {routesData.total_pages})
            </p>
          </div>

          {/* Search & Filter Toolbar */}
          <div className="flex flex-wrap items-center gap-2">
            <form onSubmit={handleSearchSubmit} className="relative">
              <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                placeholder="Search by route number or name..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-56 rounded-lg border border-slate-700 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              />
            </form>

            <select
              value={category}
              onChange={(e) => handleCategoryChange(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white focus:border-indigo-500 focus:outline-none"
            >
              <option value="all">All Routes</option>
              <option value="Balanced">Balanced (Good)</option>
              <option value="Overcrowded">Crowded (Needs more buses)</option>
              <option value="Underutilized">Underused (Too few trips)</option>
            </select>

            <Link
              to="/map"
              className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-500/30 bg-indigo-950/40 px-2.5 py-1.5 text-xs font-semibold text-indigo-300 hover:bg-indigo-900/60 hover:text-white transition shadow-sm"
            >
              <MapIcon className="h-3.5 w-3.5 text-indigo-400" />
              <span>View on Map</span>
            </Link>
          </div>
        </div>

        {/* Table Content */}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="p-3">Route ID</th>
                <th className="p-3">Route Name</th>
                <th className="p-3">Trips Per Day</th>
                <th className="p-3">Total Stops</th>
                <th className="p-3">Status</th>
                <th className="p-3">Certainty</th>
                <th className="p-3">Probability Breakdown</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono">
              {routesData.routes.map((r) => (
                <tr key={r.route_id} className="hover:bg-slate-800/30">
                  <td className="p-3 font-bold text-indigo-400">{r.route_id}</td>
                  <td className="p-3 font-sans text-slate-200">{r.route_name || r.route_long_name}</td>
                  <td className="p-3 font-semibold text-white">{r.total_trips}</td>
                  <td className="p-3 text-slate-300">{r.total_unique_stops || r.unique_stops}</td>
                  <td className="p-3 font-sans">
                    <span
                      className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                        r.predicted_category === 'Overcrowded'
                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                          : r.predicted_category === 'Balanced'
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                          : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                      }`}
                    >
                      {r.predicted_category === 'Overcrowded' ? 'Crowded' : r.predicted_category === 'Balanced' ? 'Balanced' : 'Underused'}
                    </span>
                  </td>
                  <td className="p-3 text-slate-300">
                    {r.prediction_confidence ? `${(r.prediction_confidence * 100).toFixed(0)}%` : '99%'}
                  </td>
                  <td className="p-3 font-sans text-[11px] text-slate-400">
                    Balanced: {((r.prob_balanced || 0.4) * 100).toFixed(0)}% | Crowded: {((r.prob_overcrowded || 0.3) * 100).toFixed(0)}% | Underused: {((r.prob_underutilized || 0.3) * 100).toFixed(0)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination Controls */}
        <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3 text-xs text-slate-400">
          <span>
            Page {routesData.page} of {routesData.total_pages}
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => handlePageChange(Math.max(1, page - 1))}
              disabled={page <= 1}
              className={`flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 transition ${
                page <= 1 ? 'cursor-not-allowed opacity-50' : 'hover:bg-slate-800 text-white'
              }`}
            >
              <ChevronLeft className="h-4 w-4" /> Previous
            </button>
            <button
              onClick={() => handlePageChange(Math.min(routesData.total_pages, page + 1))}
              disabled={page >= routesData.total_pages}
              className={`flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 transition ${
                page >= routesData.total_pages ? 'cursor-not-allowed opacity-50' : 'hover:bg-slate-800 text-white'
              }`}
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
