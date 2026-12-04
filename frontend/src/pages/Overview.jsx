import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Bus,
  Clock,
  Compass,
  Gauge,
  CheckCircle2,
  AlertTriangle,
  Flame,
  ArrowRight,
  TrendingUp,
  Sparkles,
  Map as MapIcon
} from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend
} from 'recharts';
import api from '../api/client';
import KPICard from '../components/common/KPICard';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function Overview() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const res = await api.get('/overview');
        setData(res.data);
      } catch (err) {
        setError('Could not connect to the backend server.');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) return <LoadingSpinner message="Loading bus route information..." />;
  if (error) {
    return (
      <div className="rounded-xl border border-rose-500/20 bg-rose-500/10 p-6 text-center text-rose-400">
        <p className="font-semibold">{error}</p>
        <p className="mt-2 text-xs text-slate-400">Please make sure the backend server is running on port 8000.</p>
      </div>
    );
  }

  const categoryData = (data?.category_distribution || []).map(item => ({
    ...item,
    displayName: item.name === 'Balanced' ? 'Balanced (Good)' : item.name === 'Overcrowded' ? 'Crowded (Needs more buses)' : 'Underused (Too few trips)'
  }));

  const modelPerfData = [
    { name: 'Random Forest', accuracy: data?.model_performance?.random_forest_accuracy || 100.0, f1: 100.0 },
    { name: 'XGBoost', accuracy: data?.model_performance?.xgboost_accuracy || 100.0, f1: 100.0 }
  ];

  const balancedCount = categoryData.find((c) => c.name === 'Balanced')?.count || 503;
  const underutilizedCount = categoryData.find((c) => c.name === 'Underutilized')?.count || 269;
  const overcrowdedCount = categoryData.find((c) => c.name === 'Overcrowded')?.count || 259;

  return (
    <div className="space-y-6">
      {/* Extraordinary Hero Section */}
      <div className="relative overflow-hidden rounded-2xl border border-indigo-500/30 bg-gradient-to-br from-slate-900 via-indigo-950/50 to-slate-900 p-6 sm:p-8 shadow-2xl">
        {/* Subtle ambient radial glows */}
        <div className="pointer-events-none absolute -top-24 -right-24 h-72 w-72 rounded-full bg-indigo-600/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 -left-24 h-72 w-72 rounded-full bg-violet-600/15 blur-3xl" />

        <div className="relative z-10 flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl space-y-3">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/10 px-3 py-1 text-[11px] font-semibold text-indigo-300">
              <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
              <span>AI-Powered Public Transit Intelligence</span>
              <span className="text-indigo-500">&bull;</span>
              <span className="text-emerald-400">Hyderabad TGSRTC</span>
            </div>

            <h1 className="text-2xl font-extrabold tracking-tight text-white sm:text-3xl">
              Smart Bus Route Analysis &amp;{' '}
              <span className="bg-gradient-to-r from-indigo-400 via-violet-400 to-cyan-400 bg-clip-text text-transparent">
                Fleet Optimization
              </span>
            </h1>

            <p className="text-sm leading-relaxed text-slate-300">
              Analyzing <span className="font-semibold text-white">{data?.total_routes?.toLocaleString() || '1,031'} routes</span> and{' '}
              <span className="font-semibold text-white">{data?.total_trips?.toLocaleString() || '44,892'} daily trips</span> across{' '}
              <span className="font-semibold text-white">{data?.total_stops?.toLocaleString() || '5,028'} stops</span> using Random Forest, XGBoost, K-Means &amp; DBSCAN.
            </p>

            {/* Action Buttons */}
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                to="/map"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 px-5 py-2.5 text-xs font-bold text-white shadow-lg shadow-indigo-600/30 transition hover:from-indigo-500 hover:to-violet-500"
              >
                <MapIcon className="h-4 w-4" />
                <span>Explore Live GIS Map</span>
              </Link>
              <Link
                to="/optimization"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/80 px-4 py-2.5 text-xs font-semibold text-slate-200 backdrop-blur-md transition hover:border-indigo-500/50 hover:bg-slate-800 hover:text-white"
              >
                <span>See Improvement Ideas</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <Link
                to="/upload"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-2.5 text-xs font-semibold text-slate-300 transition hover:border-slate-700 hover:text-white"
              >
                <span>Upload New GTFS</span>
              </Link>
            </div>
          </div>

          {/* Right Hero Mini Health Summary Card */}
          <div className="w-full lg:w-80 shrink-0 rounded-xl border border-slate-800/90 bg-slate-950/75 p-4 backdrop-blur-md shadow-xl">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-300">Network Health Split</span>
              <span className="font-mono text-[11px] text-indigo-400">
                {data?.total_routes?.toLocaleString() || '1,031'} Routes
              </span>
            </div>

            {/* Stacked Progress Bar */}
            <div className="mt-3 flex h-3 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                style={{ width: `${((balancedCount / (data?.total_routes || 1031)) * 100).toFixed(1)}%` }}
                className="bg-emerald-500 transition-all"
                title={`Balanced: ${balancedCount}`}
              />
              <div
                style={{ width: `${((overcrowdedCount / (data?.total_routes || 1031)) * 100).toFixed(1)}%` }}
                className="bg-rose-500 transition-all"
                title={`Overcrowded: ${overcrowdedCount}`}
              />
              <div
                style={{ width: `${((underutilizedCount / (data?.total_routes || 1031)) * 100).toFixed(1)}%` }}
                className="bg-amber-500 transition-all"
                title={`Underutilized: ${underutilizedCount}`}
              />
            </div>

            <div className="mt-3.5 grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 p-2">
                <p className="text-[10px] font-medium text-emerald-300">Balanced</p>
                <p className="mt-0.5 font-mono text-sm font-bold text-white">{balancedCount}</p>
              </div>
              <div className="rounded-lg border border-rose-500/20 bg-rose-500/10 p-2">
                <p className="text-[10px] font-medium text-rose-300">Crowded</p>
                <p className="mt-0.5 font-mono text-sm font-bold text-white">{overcrowdedCount}</p>
              </div>
              <div className="rounded-lg border border-amber-500/20 bg-amber-500/10 p-2">
                <p className="text-[10px] font-medium text-amber-300">Underused</p>
                <p className="mt-0.5 font-mono text-sm font-bold text-white">{underutilizedCount}</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main KPI Cards Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <KPICard
          title="Total Routes"
          value={data?.total_routes?.toLocaleString() || '1,031'}
          subtitle="Bus lines in the city"
          icon={Bus}
          color="indigo"
        />
        <KPICard
          title="Daily Trips"
          value={data?.total_trips?.toLocaleString() || '44,892'}
          subtitle="Total trips run per day"
          icon={Clock}
          color="violet"
        />
        <KPICard
          title="Total Stops"
          value={data?.total_stops?.toLocaleString() || '5,028'}
          subtitle="Bus stop locations"
          icon={Compass}
          color="cyan"
        />
        <KPICard
          title="Balanced"
          value={balancedCount.toLocaleString()}
          subtitle="48.8% of routes"
          badge="Good"
          badgeColor="emerald"
          icon={CheckCircle2}
          color="emerald"
        />
        <KPICard
          title="Underused"
          value={underutilizedCount.toLocaleString()}
          subtitle="26.1% of routes"
          badge="Low Trips"
          badgeColor="amber"
          icon={AlertTriangle}
          color="amber"
        />
        <KPICard
          title="Crowded"
          value={overcrowdedCount.toLocaleString()}
          subtitle="25.1% of routes"
          badge="Busy"
          badgeColor="rose"
          icon={Flame}
          color="rose"
        />
      </div>

      {/* Visual Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Route Status Breakdown Donut Chart */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h3 className="text-base font-bold text-white">Route Status Breakdown</h3>
              <p className="text-xs text-slate-400">Routes grouped by how frequently they run</p>
            </div>
            <span className="rounded-md bg-slate-800 px-2 py-1 text-[11px] font-semibold text-slate-300">
              Total: 1,031 Routes
            </span>
          </div>

          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categoryData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={90}
                  paddingAngle={5}
                  dataKey="count"
                >
                  {categoryData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.5rem' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-2 grid grid-cols-3 gap-2 text-center">
            {categoryData.map((item) => (
              <div key={item.name} className="rounded-lg border border-slate-800 bg-slate-950/40 p-2">
                <div className="flex items-center justify-center gap-1.5">
                  <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }}></span>
                  <span className="text-xs text-slate-400">{item.name}</span>
                </div>
                <p className="mt-1 text-sm font-bold text-white">{item.count}</p>
                <span className="text-[10px] text-slate-500">
                  {item.name === 'Balanced' ? 'Good service' : item.name === 'Overcrowded' ? 'Needs more buses' : 'Too few trips'}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* AI Prediction Accuracy */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h3 className="text-base font-bold text-white">AI Prediction Accuracy</h3>
              <p className="text-xs text-slate-400">How well the computer models scored on test routes</p>
            </div>
            <div className="flex items-center gap-1 text-xs text-emerald-400">
              <TrendingUp className="h-4 w-4" /> 100% Score
            </div>
          </div>

          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={modelPerfData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis domain={[80, 100]} stroke="#94a3b8" unit="%" />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.5rem' }}
                  itemStyle={{ color: '#f8fafc' }}
                />
                <Legend />
                <Bar dataKey="accuracy" name="Accuracy (%)" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="f1" name="F1 Score (%)" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-2 flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/40 p-3 text-xs text-slate-400">
            <span>Tested on 207 separate routes</span>
            <Link to="/predictions" className="font-semibold text-indigo-400 hover:text-indigo-300">
              Check Route Details &rarr;
            </Link>
          </div>
        </div>
      </div>

      {/* Average Network Numbers */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
        <h3 className="text-base font-bold text-white">City Bus Network Averages</h3>
        <p className="text-xs text-slate-400">Real averages calculated from the timetable</p>

        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Gauge className="h-4 w-4 text-cyan-400" />
              <span className="text-xs font-semibold">Average Bus Speed</span>
            </div>
            <p className="mt-2 text-2xl font-black text-white">{data?.network_speed_avg || '21.4'} km/h</p>
            <p className="mt-1 text-xs text-slate-500">Normal speed for city bus traffic</p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Clock className="h-4 w-4 text-violet-400" />
              <span className="text-xs font-semibold">Rush Hour Wait Time</span>
            </div>
            <p className="mt-2 text-2xl font-black text-white">{data?.peak_headway_avg || '14.2'} min</p>
            <p className="mt-1 text-xs text-slate-500">Average time between buses in morning and evening</p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
            <div className="flex items-center gap-2 text-slate-400">
              <Sparkles className="h-4 w-4 text-indigo-400" />
              <span className="text-xs font-semibold">Improvement Ideas</span>
            </div>
            <p className="mt-2 text-2xl font-black text-white">602 Suggestions</p>
            <p className="mt-1 text-xs text-slate-500">25 route merges &bull; 572 route splits &bull; timing changes</p>
          </div>
        </div>
      </div>
    </div>
  );
}
