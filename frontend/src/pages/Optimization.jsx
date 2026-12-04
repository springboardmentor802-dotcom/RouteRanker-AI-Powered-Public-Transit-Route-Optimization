import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  GitMerge,
  Scissors,
  ArrowUpCircle,
  ArrowDownCircle,
  Search,
  Filter,
  ChevronLeft,
  ChevronRight,
  Info
} from 'lucide-react';
import api from '../api/client';
import LoadingSpinner from '../components/common/LoadingSpinner';

export default function Optimization() {
  const [data, setData] = useState({ suggestions: [], total: 0, strategy_counts: {}, page: 1, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [strategy, setStrategy] = useState('all');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  const fetchSuggestions = async (currentPage, currentStrategy, currentSearch) => {
    try {
      setLoading(true);
      const res = await api.get('/optimization', {
        params: { page: currentPage, strategy: currentStrategy, search: currentSearch, limit: 50 },
      });
      setData(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSuggestions(1, 'all', '');
  }, []);

  const handleStrategyChange = (newStrat) => {
    setStrategy(newStrat);
    setPage(1);
    fetchSuggestions(1, newStrat, search);
  };

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    fetchSuggestions(1, strategy, search);
  };

  const handlePageChange = (newPage) => {
    setPage(newPage);
    fetchSuggestions(newPage, strategy, search);
  };

  return (
    <div className="space-y-6">
      {/* Help Banner */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-950/20 p-4 text-xs text-amber-300">
        <Info className="h-5 w-5 shrink-0 text-amber-400" />
        <div>
          <span className="font-bold">Helpful Tip:</span> These suggestions are recommendations based on timetable
          data. They help planners decide where to combine overlapping routes, shorten long routes, or add extra buses.
        </div>
      </div>

      {/* Strategy Selector Row */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <button
          onClick={() => handleStrategyChange('all')}
          className={`flex flex-col rounded-xl border p-4 text-left transition ${
            strategy === 'all'
              ? 'border-indigo-500 bg-indigo-950/40 text-white shadow-lg'
              : 'border-slate-800 bg-slate-900/60 text-slate-400 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase">All Suggestions</span>
            <Sparkles className="h-4 w-4 text-indigo-400" />
          </div>
          <p className="mt-2 text-2xl font-black text-white">{data?.total || '602'}</p>
          <span className="mt-1 text-[11px] text-slate-400">Total ideas for city</span>
        </button>

        <button
          onClick={() => handleStrategyChange('merge')}
          className={`flex flex-col rounded-xl border p-4 text-left transition ${
            strategy === 'merge'
              ? 'border-cyan-500 bg-cyan-950/40 text-white shadow-lg'
              : 'border-slate-800 bg-slate-900/60 text-slate-400 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase">Combine Routes</span>
            <GitMerge className="h-4 w-4 text-cyan-400" />
          </div>
          <p className="mt-2 text-2xl font-black text-white">25 Pairs</p>
          <span className="mt-1 text-[11px] text-slate-400">Routes sharing same stops</span>
        </button>

        <button
          onClick={() => handleStrategyChange('split')}
          className={`flex flex-col rounded-xl border p-4 text-left transition ${
            strategy === 'split'
              ? 'border-violet-500 bg-violet-950/40 text-white shadow-lg'
              : 'border-slate-800 bg-slate-900/60 text-slate-400 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase">Split Long Routes</span>
            <Scissors className="h-4 w-4 text-violet-400" />
          </div>
          <p className="mt-2 text-2xl font-black text-white">572 Routes</p>
          <span className="mt-1 text-[11px] text-slate-400">More than 80 stops or 2 hrs</span>
        </button>

        <button
          onClick={() => handleStrategyChange('frequency')}
          className={`flex flex-col rounded-xl border p-4 text-left transition ${
            strategy === 'frequency'
              ? 'border-emerald-500 bg-emerald-950/40 text-white shadow-lg'
              : 'border-slate-800 bg-slate-900/60 text-slate-400 hover:border-slate-700'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase">Change Bus Timings</span>
            <ArrowUpCircle className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-black text-white">5 Routes</p>
          <span className="mt-1 text-[11px] text-slate-400">Add or adjust trips</span>
        </button>
      </div>

      {/* Main Table Card */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-800 pb-4 sm:flex-row sm:items-center">
          <div>
            <h4 className="text-sm font-bold text-white">Route Improvement Suggestions</h4>
            <p className="text-xs text-slate-400">
              Showing {data.suggestions.length} of {data.total} suggestions
            </p>
          </div>

          <form onSubmit={handleSearchSubmit} className="relative">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search by route number or reason..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-64 rounded-lg border border-slate-700 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </form>
        </div>

        {/* Proposals List */}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
              <tr>
                <th className="p-3">Suggested Action</th>
                <th className="p-3">Bus Route</th>
                <th className="p-3">Related Route</th>
                <th className="p-3">Urgency</th>
                <th className="p-3">Why This is Needed</th>
                <th className="p-3">Expected Benefit</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.suggestions.map((s, idx) => (
                <tr key={`${s.route_id}-${idx}`} className="hover:bg-slate-800/30">
                  <td className="p-3 font-semibold">
                    <span
                      className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] ${
                        s.recommendation_type?.includes('Merge')
                          ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                          : s.recommendation_type?.includes('Split')
                          ? 'bg-violet-500/20 text-violet-300 border border-violet-500/30'
                          : s.recommendation_type?.includes('Increase')
                          ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                          : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                      }`}
                    >
                      {s.recommendation_type?.includes('Merge') ? 'Combine' : s.recommendation_type?.includes('Split') ? 'Split Long Route' : s.recommendation_type?.includes('Increase') ? 'Add More Buses' : 'Review Timings'}
                    </span>
                  </td>
                  <td className="p-3 font-mono font-bold text-indigo-400">
                    {s.route_id} <span className="font-sans font-normal text-slate-400">({s.route_name})</span>
                  </td>
                  <td className="p-3 font-mono text-slate-300">
                    {s.target_partner_route_id ? (
                      <span className="text-cyan-400">
                        {s.target_partner_route_id} ({s.target_partner_name})
                      </span>
                    ) : (
                      <span className="text-slate-500">None (Single Route)</span>
                    )}
                  </td>
                  <td className="p-3">
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                        s.priority_level === 'High'
                          ? 'bg-rose-500/20 text-rose-400'
                          : s.priority_level === 'Medium'
                          ? 'bg-amber-500/20 text-amber-400'
                          : 'bg-slate-800 text-slate-400'
                      }`}
                    >
                      {s.priority_level || 'Normal'}
                    </span>
                  </td>
                  <td className="p-3 text-slate-300 max-w-xs">{s.justification}</td>
                  <td className="p-3 text-slate-400 max-w-xs">{s.expected_impact}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-3 text-xs text-slate-400">
          <span>
            Page {data.page} of {data.total_pages}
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
              onClick={() => handlePageChange(Math.min(data.total_pages, page + 1))}
              disabled={page >= data.total_pages}
              className={`flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 transition ${
                page >= data.total_pages ? 'cursor-not-allowed opacity-50' : 'hover:bg-slate-800 text-white'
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
