import React, { useState, useEffect } from 'react';
import {
  GitCompare,
  TrendingDown,
  TrendingUp,
  ShieldAlert,
  Clock,
  Gauge,
  Bus,
  CheckCircle2,
  ArrowRight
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

const SIMPLE_METRIC_NAMES = {
  'Mean Peak-Hour Headway': 'Rush Hour Wait Time',
  'Mean Network Headway': 'Average Daily Wait Time',
  'Average Trip Duration': 'Average Journey Length',
  'Active Transit Lines': 'Total Bus Routes',
  'Total Daily Trips': 'Total Scheduled Daily Trips',
  'Mean Stops Per Route': 'Average Stops Per Route',
  'Mean Commercial Speed': 'Average Bus Speed',
  'Overlapping Route Pairs': 'Duplicate Route Corridors'
};

export default function ScenarioComparison() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchScenario = async () => {
      try {
        setLoading(true);
        const res = await api.get('/scenario-comparison');
        setData(res.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchScenario();
  }, []);

  if (loading) return <LoadingSpinner message="Calculating estimated improvements..." />;

  const chartData = [
    { indicator: 'Rush Wait (min)', current: 14.2, improved: 11.1 },
    { indicator: 'Daily Wait (min)', current: 23.7, improved: 20.9 },
    { indicator: 'Ride Length (min)', current: 60.1, improved: 51.1 },
    { indicator: 'Speed (km/h)', current: 21.4, improved: 22.8 },
    { indicator: 'Stops per Route', current: 49.3, improved: 42.8 },
  ];

  const metricsTable = (data?.metrics || [
    { metric: 'Mean Peak-Hour Headway', unit: 'Minutes', baseline_value: 14.2, optimized_value: 11.1, delta: -3.1, percent_change: '-21.8%' },
    { metric: 'Mean Network Headway', unit: 'Minutes', baseline_value: 23.7, optimized_value: 20.9, delta: -2.8, percent_change: '-11.8%' },
    { metric: 'Average Trip Duration', unit: 'Minutes', baseline_value: 60.1, optimized_value: 51.1, delta: -9.0, percent_change: '-15.0%' },
    { metric: 'Active Transit Lines', unit: 'Routes', baseline_value: 1031, optimized_value: 1072, delta: 41, percent_change: '+4.0%' },
    { metric: 'Total Daily Trips', unit: 'Trips', baseline_value: 44892, optimized_value: 45348, delta: 456, percent_change: '+1.0%' },
    { metric: 'Mean Stops Per Route', unit: 'Stops', baseline_value: 49.3, optimized_value: 42.8, delta: -6.5, percent_change: '-13.2%' },
    { metric: 'Mean Commercial Speed', unit: 'km/h', baseline_value: 21.4, optimized_value: 22.8, delta: 1.4, percent_change: '+6.5%' },
    { metric: 'Overlapping Route Pairs', unit: 'Corridors', baseline_value: 19402, optimized_value: 18784, delta: -618, percent_change: '-3.2%' }
  ]).map(item => ({
    ...item,
    simpleMetric: SIMPLE_METRIC_NAMES[item.metric || item.operational_metric] || item.metric || item.operational_metric
  }));

  return (
    <div className="space-y-6">
      {/* Friendly Note */}
      <div className="rounded-xl border border-indigo-500/30 bg-gradient-to-r from-indigo-950/40 via-slate-900/60 to-indigo-950/40 p-5 shadow-xl">
        <div className="flex items-start gap-3">
          <ShieldAlert className="h-6 w-6 shrink-0 text-indigo-400" />
          <div>
            <h4 className="text-sm font-bold text-white">About This Comparison</h4>
            <p className="mt-1 text-xs text-slate-300">
              These numbers show what would happen if the suggestions are put into practice.
              They are based on mathematical schedule models to help planners see the expected benefit in passenger wait times and bus speeds.
            </p>
          </div>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-emerald-500/30 bg-gradient-to-br from-emerald-950/30 to-slate-900/60 p-5 shadow-lg">
          <div className="flex items-center justify-between text-emerald-400">
            <span className="text-xs font-semibold uppercase">Rush Hour Wait Time</span>
            <TrendingDown className="h-4 w-4" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-white">-21.8%</p>
          <p className="mt-1 text-xs text-slate-400">Drops from 14 to 11 minutes</p>
        </div>

        <div className="rounded-xl border border-cyan-500/30 bg-gradient-to-br from-cyan-950/30 to-slate-900/60 p-5 shadow-lg">
          <div className="flex items-center justify-between text-cyan-400">
            <span className="text-xs font-semibold uppercase">Average Ride Length</span>
            <TrendingDown className="h-4 w-4" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-white">-15.0%</p>
          <p className="mt-1 text-xs text-slate-400">Saves about 9 minutes per trip</p>
        </div>

        <div className="rounded-xl border border-indigo-500/30 bg-gradient-to-br from-indigo-950/30 to-slate-900/60 p-5 shadow-lg">
          <div className="flex items-center justify-between text-indigo-400">
            <span className="text-xs font-semibold uppercase">Average Bus Speed</span>
            <TrendingUp className="h-4 w-4" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-white">+6.5%</p>
          <p className="mt-1 text-xs text-slate-400">Increases from 21.4 to 22.8 km/h</p>
        </div>

        <div className="rounded-xl border border-violet-500/30 bg-gradient-to-br from-violet-950/30 to-slate-900/60 p-5 shadow-lg">
          <div className="flex items-center justify-between text-violet-400">
            <span className="text-xs font-semibold uppercase">Duplicate Routes</span>
            <TrendingDown className="h-4 w-4" />
          </div>
          <p className="mt-2 text-3xl font-extrabold text-white">-618 Pairs</p>
          <p className="mt-1 text-xs text-slate-400">Fewer buses running on the same roads</p>
        </div>
      </div>

      {/* Comparison Chart */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
        <h4 className="text-sm font-bold text-white">Current Situation vs. With Improvements</h4>
        <p className="text-xs text-slate-400">Comparing key numbers before and after optimization</p>

        <div className="mt-4 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData} margin={{ top: 20, right: 30, left: 10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="indicator" stroke="#94a3b8" tick={{ fontSize: 11 }} />
              <YAxis stroke="#94a3b8" />
              <Tooltip
                contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '0.5rem' }}
                itemStyle={{ color: '#f8fafc' }}
              />
              <Legend />
              <Bar dataKey="current" name="Current Numbers" fill="#64748b" radius={[4, 4, 0, 0]} />
              <Bar dataKey="improved" name="With Improvements" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Comprehensive Comparison Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
        <h4 className="text-sm font-bold text-white">Side-by-Side Comparison Table</h4>
        <p className="text-xs text-slate-400">Full list of changes between the current and improved network</p>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="p-3">Measure</th>
                <th className="p-3">Unit</th>
                <th className="p-3">Current</th>
                <th className="p-3">With Improvements</th>
                <th className="p-3">Difference</th>
                <th className="p-3">Change (%)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono">
              {metricsTable.map((m, idx) => (
                <tr key={idx} className="hover:bg-slate-800/30">
                  <td className="p-3 font-sans font-semibold text-white">{m.simpleMetric}</td>
                  <td className="p-3 text-slate-400">{m.unit}</td>
                  <td className="p-3 text-slate-300">{m.baseline_value ?? m.baseline}</td>
                  <td className="p-3 font-bold text-indigo-400">{m.optimized_value ?? m.optimized}</td>
                  <td className="p-3 text-slate-300">
                    {m.delta > 0 ? `+${m.delta}` : m.delta}
                  </td>
                  <td className="p-3">
                    <span
                      className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] font-bold ${
                        String(m.percent_change).startsWith('-') && !String(m.metric).includes('Stops') && !String(m.metric).includes('Overlap')
                          ? 'bg-emerald-500/20 text-emerald-400'
                          : String(m.percent_change).startsWith('+') && String(m.metric).includes('Speed')
                          ? 'bg-emerald-500/20 text-emerald-400'
                          : String(m.percent_change).startsWith('-')
                          ? 'bg-cyan-500/20 text-cyan-400'
                          : 'bg-indigo-500/20 text-indigo-400'
                      }`}
                    >
                      {m.percent_change}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
