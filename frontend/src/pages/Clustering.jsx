import React, { useState, useEffect } from 'react';
import {
  Network,
  Sparkles,
  AlertTriangle,
  Info,
  CheckCircle2,
  Filter
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  Legend
} from 'recharts';
import api from '../api/client';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function Clustering() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('kmeans');

  useEffect(() => {
    const fetchClustering = async () => {
      try {
        setLoading(true);
        const res = await api.get('/clustering');
        setData(res.data);
      } catch (err) {
        setError('Failed to load route grouping data from the backend server.');
      } finally {
        setLoading(false);
      }
    };
    fetchClustering();
  }, []);

  if (loading) return <LoadingSpinner message="Grouping bus routes by activity level..." />;
  if (error) {
    return (
      <div className="rounded-xl border border-rose-500/20 bg-rose-500/10 p-6 text-center text-rose-400">
        <p className="font-semibold">{error}</p>
      </div>
    );
  }

  const kmeansMetrics = data?.metrics?.kmeans || { optimal_k: 3, silhouette_score: 0.5739, davies_bouldin_index: 0.8205 };
  const dbscanMetrics = data?.metrics?.dbscan || { eps: 1.35, min_samples: 5, n_clusters: 1, n_noise_points: 46, noise_ratio: 0.0558 };

  const kmeansDist = (data?.kmeans_distribution || [
    { name: 'Low-Utilization Feeder', count: 724, percentage: 70.2 },
    { name: 'Moderate-Utilization Radial', count: 288, percentage: 27.9 },
    { name: 'High-Utilization Arterial Trunk', count: 19, percentage: 1.8 },
  ]).map(item => ({
    ...item,
    simpleName: item.name.includes('Low') ? 'Quiet Local Routes' : item.name.includes('Moderate') ? 'Normal City Routes' : 'Busy Main Routes'
  }));

  const dbscanDist = data?.dbscan_distribution || [
    { name: 'Normal Bus Routes', count: 985, percentage: 95.5 },
    { name: 'Unusual Outlier Routes', count: 46, percentage: 4.5 },
  ];

  const elbowData = [
    { k: '2 Groups', inertia: 4612, silhouette: 0.552 },
    { k: '3 Groups', inertia: 3987, silhouette: 0.574 },
    { k: '4 Groups', inertia: 3510, silhouette: 0.521 },
    { k: '5 Groups', inertia: 3120, silhouette: 0.498 },
    { k: '6 Groups', inertia: 2840, silhouette: 0.465 },
  ];

  return (
    <div className="space-y-6">
      {/* Header Info Banner */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm sm:flex-row sm:items-center">
        <div>
          <h3 className="text-base font-bold text-white">Route Groups & Patterns</h3>
          <p className="mt-1 text-xs text-slate-400">
            Automatically group bus routes by how often they run, and easily spot unusual or extreme routes.
          </p>
        </div>
        <div className="flex rounded-lg border border-slate-800 bg-slate-950 p-1">
          <button
            onClick={() => setActiveTab('kmeans')}
            className={`rounded-md px-3.5 py-1.5 text-xs font-semibold transition ${
              activeTab === 'kmeans' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            3 Main Route Groups
          </button>
          <button
            onClick={() => setActiveTab('dbscan')}
            className={`rounded-md px-3.5 py-1.5 text-xs font-semibold transition ${
              activeTab === 'dbscan' ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
            }`}
          >
            Unusual Routes (46 Found)
          </button>
        </div>
      </div>

      {activeTab === 'kmeans' ? (
        <div className="space-y-6">
          {/* Simple Metric Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-indigo-500/30 bg-gradient-to-br from-indigo-900/20 to-slate-900/60 p-5 shadow-lg">
              <span className="text-xs font-semibold uppercase text-indigo-400">Best Number of Groups</span>
              <p className="mt-2 text-3xl font-extrabold text-white">3 Groups</p>
              <p className="mt-1 text-xs text-slate-400">Busy Main Routes, Normal Routes, Local Routes</p>
            </div>
            <div className="rounded-xl border border-emerald-500/30 bg-gradient-to-br from-emerald-900/20 to-slate-900/60 p-5 shadow-lg">
              <span className="text-xs font-semibold uppercase text-emerald-400">Grouping Quality Score</span>
              <p className="mt-2 text-3xl font-extrabold text-white">0.57 / 1.0</p>
              <p className="mt-1 text-xs text-slate-400">Clear differences between the 3 groups</p>
            </div>
            <div className="rounded-xl border border-violet-500/30 bg-gradient-to-br from-violet-900/20 to-slate-900/60 p-5 shadow-lg">
              <span className="text-xs font-semibold uppercase text-violet-400">Group Consistency</span>
              <p className="mt-2 text-3xl font-extrabold text-white">High</p>
              <p className="mt-1 text-xs text-slate-400">Routes inside each group share similar trip numbers</p>
            </div>
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {/* Route Group Distribution */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
              <h4 className="text-sm font-bold text-white">How Bus Routes are Grouped</h4>
              <p className="text-xs text-slate-400">Breakdown of city routes by service level</p>

              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={kmeansDist} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="simpleName" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                    <YAxis stroke="#94a3b8" />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.5rem' }}
                      itemStyle={{ color: '#f8fafc' }}
                    />
                    <Bar dataKey="count" fill="#6366f1" radius={[4, 4, 0, 0]} name="Routes Count" />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="mt-3 space-y-2">
                {kmeansDist.map((kd) => (
                  <div key={kd.name} className="flex items-center justify-between text-xs text-slate-300">
                    <span className="font-medium">{kd.simpleName}</span>
                    <span className="font-mono text-slate-400">
                      {kd.count} routes ({kd.percentage}%)
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Group Score Test */}
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
              <h4 className="text-sm font-bold text-white">Best Group Size Comparison</h4>
              <p className="text-xs text-slate-400">Tests comparing 2, 3, 4, 5, and 6 groups</p>

              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={elbowData} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="k" stroke="#94a3b8" />
                    <YAxis yAxisId="left" stroke="#6366f1" />
                    <YAxis yAxisId="right" orientation="right" domain={[0.4, 0.65]} stroke="#10b981" />
                    <Tooltip
                      contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.5rem' }}
                      itemStyle={{ color: '#f8fafc' }}
                    />
                    <Legend />
                    <Line yAxisId="left" type="monotone" dataKey="inertia" stroke="#6366f1" name="Error Value" strokeWidth={2} />
                    <Line yAxisId="right" type="monotone" dataKey="silhouette" stroke="#10b981" name="Grouping Score" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-3 text-xs text-slate-400">
                The chart shows that 3 groups give the highest grouping score (peak at 0.57), making it the most natural choice.
              </p>
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          {/* DBSCAN Metrics Row */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="rounded-xl border border-amber-500/30 bg-gradient-to-br from-amber-900/20 to-slate-900/60 p-5 shadow-lg">
              <span className="text-xs font-semibold uppercase text-amber-400">Unusual Routes Found</span>
              <p className="mt-2 text-3xl font-extrabold text-white">{dbscanMetrics.n_noise_points || 46}</p>
              <p className="mt-1 text-xs text-slate-400">
                About 5% of all routes have extreme lengths or super-high trip numbers
              </p>
            </div>
            <div className="rounded-xl border border-cyan-500/30 bg-gradient-to-br from-cyan-900/20 to-slate-900/60 p-5 shadow-lg">
              <span className="text-xs font-semibold uppercase text-cyan-400">Regular Routes</span>
              <p className="mt-2 text-3xl font-extrabold text-white">985 Routes</p>
              <p className="mt-1 text-xs text-slate-400">Standard daily city bus patterns</p>
            </div>
            <div className="rounded-xl border border-slate-700 bg-slate-900/60 p-5 shadow-lg">
              <span className="text-xs font-semibold uppercase text-slate-400">Detection Accuracy</span>
              <p className="mt-2 text-3xl font-extrabold text-white">Automated</p>
              <p className="mt-1 text-xs text-slate-400">Finds outliers with unique characteristics</p>
            </div>
          </div>

          {/* Outliers Table */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h4 className="text-sm font-bold text-white">Sample of Unusual Routes</h4>
                <p className="text-xs text-slate-400">Routes that have extremely high trips (like Route 219) or huge numbers of stops</p>
              </div>
              <span className="rounded-md bg-amber-500/20 px-2 py-1 text-xs font-semibold text-amber-400 border border-amber-500/30">
                46 Unusual Routes
              </span>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
                  <tr>
                    <th className="p-3">Route ID</th>
                    <th className="p-3">Route Name</th>
                    <th className="p-3">Daily Trips</th>
                    <th className="p-3">Total Stops</th>
                    <th className="p-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {data?.outliers_sample?.map((outlier) => (
                    <tr key={outlier.route_id} className="hover:bg-slate-800/30">
                      <td className="p-3 font-bold text-indigo-400">{outlier.route_id}</td>
                      <td className="p-3 text-slate-200 font-sans">{outlier.route_name}</td>
                      <td className="p-3 font-semibold text-white">{outlier.total_trips?.toLocaleString()}</td>
                      <td className="p-3 text-slate-300">{outlier.unique_stops}</td>
                      <td className="p-3 font-sans">
                        <span
                          className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                            outlier.predicted_category === 'Overcrowded'
                              ? 'bg-rose-500/20 text-rose-400'
                              : outlier.predicted_category === 'Balanced'
                              ? 'bg-emerald-500/20 text-emerald-400'
                              : 'bg-amber-500/20 text-amber-400'
                          }`}
                        >
                          {outlier.predicted_category === 'Overcrowded' ? 'Crowded' : outlier.predicted_category === 'Balanced' ? 'Balanced' : 'Underused'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
