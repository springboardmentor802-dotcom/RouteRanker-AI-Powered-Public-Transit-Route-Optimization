import React, { useState } from 'react';
import {
  Download,
  FileSpreadsheet,
  CheckCircle2,
  Layers,
  Sparkles,
  GitCompare,
  Cpu
} from 'lucide-react';
import api from '../api/client';

export default function Reports() {
  const [downloading, setDownloading] = useState(null);

  const reports = [
    {
      id: 'predictions',
      title: 'Route Status Results',
      desc: 'Spreadsheet listing all 1,031 routes and whether they are balanced, crowded, or underused, including probability percentages.',
      filename: 'routeranker_predictions.csv',
      rows: '1,031 Routes',
      icon: Cpu,
      color: 'indigo'
    },
    {
      id: 'optimization',
      title: 'Route Improvement Suggestions',
      desc: '602 easy-to-follow suggestions to combine overlapping routes (25 pairs), split long routes (572 routes), or adjust bus frequencies.',
      filename: 'routeranker_optimization.csv',
      rows: '602 Suggestions',
      icon: Sparkles,
      color: 'cyan'
    },
    {
      id: 'scenario',
      title: 'Before & After Summary Table',
      desc: 'Comparison table showing current network wait times, speeds, and trip numbers versus expected numbers with improvements.',
      filename: 'routeranker_scenario.csv',
      rows: '8 Key Measures',
      icon: GitCompare,
      color: 'emerald'
    },
    {
      id: 'clustering',
      title: 'Complete Route Data Table',
      desc: 'Full dataset with all 11 calculated route numbers including daily trips, stops, coverage, and operating hours.',
      filename: 'routeranker_clustering.csv',
      rows: '1,031 Routes',
      icon: Layers,
      color: 'violet'
    }
  ];

  const handleDownload = async (reportId, filename) => {
    try {
      setDownloading(reportId);
      const response = await api.get(`/download/${reportId}`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (e) {
      console.error('Download failed:', e);
      alert(`Failed to download ${filename}. Please make sure the backend server is running.`);
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Info */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm">
        <h3 className="text-base font-bold text-white">Download Reports & Data</h3>
        <p className="mt-1 text-xs text-slate-400">
          Save your complete results, route suggestions, and comparison tables as simple CSV spreadsheet files.
        </p>
      </div>

      {/* Reports Grid */}
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {reports.map((r) => (
          <div
            key={r.id}
            className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl transition hover:border-slate-700"
          >
            <div>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="rounded-lg bg-indigo-600/20 p-2 text-indigo-400">
                    <r.icon className="h-5 w-5" />
                  </div>
                  <div>
                    <h4 className="text-sm font-bold text-white">{r.title}</h4>
                    <span className="font-mono text-[11px] text-slate-400">{r.filename}</span>
                  </div>
                </div>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-semibold text-slate-300">
                  {r.rows}
                </span>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-slate-400">{r.desc}</p>
            </div>

            <div className="mt-6 flex items-center justify-between border-t border-slate-800/80 pt-4">
              <span className="flex items-center gap-1.5 text-xs text-emerald-400">
                <CheckCircle2 className="h-4 w-4" /> Ready to Download
              </span>
              <button
                onClick={() => handleDownload(r.id, r.filename)}
                disabled={downloading === r.id}
                className="flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-indigo-600/30 transition hover:bg-indigo-500"
              >
                <Download className="h-3.5 w-3.5" />
                {downloading === r.id ? 'Preparing...' : 'Download CSV'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
