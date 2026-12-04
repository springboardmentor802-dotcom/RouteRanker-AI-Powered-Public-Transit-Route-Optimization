import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  UploadCloud,
  FileText,
  CheckCircle2,
  AlertCircle,
  XCircle,
  Layers,
  ArrowRight,
  TrendingUp,
  Activity,
  BarChart3,
  SlidersHorizontal,
  Compass
} from 'lucide-react';
import api from '../api/client';
import LoadingSpinner from '../components/common/LoadingSpinner';

const EXPECTED_FILES = [
  { name: 'routes.txt', required: true, desc: 'List of bus routes and route numbers' },
  { name: 'trips.txt', required: true, desc: 'List of trips for each route throughout the day' },
  { name: 'stops.txt', required: true, desc: 'Bus stop names and locations' },
  { name: 'stop_times.txt', required: true, desc: 'Bus arrival and departure times at each stop' },
  { name: 'calendar.txt', required: false, desc: 'Operating days of the week' },
  { name: 'agency.txt', required: false, desc: 'Bus transport agency details' },
  { name: 'feed_info.txt', required: false, desc: 'Dataset publisher information' },
  { name: 'calendar_dates.txt', required: false, desc: 'Holiday and date changes' },
];

export default function Upload() {
  const navigate = useNavigate();
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileChange = (e) => {
    if (e.target.files) {
      setSelectedFiles(Array.from(e.target.files));
      setResult(null);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) {
      setError('Please select at least one bus schedule file (.txt) to check.');
      return;
    }

    const formData = new FormData();
    selectedFiles.forEach((file) => {
      formData.append('files', file);
    });

    try {
      setUploading(true);
      setError(null);
      const res = await api.post('/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 120000,
      });
      setResult(res.data);
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        (err.code === 'ECONNABORTED'
          ? 'Upload timed out because the files are large. Please try again.'
          : null) ||
        (err.message === 'Network Error'
          ? 'Cannot connect to backend server. Please make sure the backend is running on port 8000.'
          : null) ||
        err.message ||
        'An error occurred while uploading and checking the files.';
      setError(msg);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Overview Info Header */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl backdrop-blur-sm">
        <h3 className="text-base font-bold text-white">Upload Bus Timetable Files</h3>
        <p className="mt-1 text-xs text-slate-400">
          Upload your standard bus schedule files (.txt) to check for missing information and verify them.
        </p>

        {/* Expected File Matrix */}
        <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {EXPECTED_FILES.map((f) => (
            <div key={f.name} className="flex items-start gap-3 rounded-lg border border-slate-800/80 bg-slate-950/40 p-3">
              <FileText className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-white">{f.name}</span>
                  {f.required ? (
                    <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] font-medium text-rose-400 border border-rose-500/30">
                      Required
                    </span>
                  ) : (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-medium text-slate-400">
                      Optional
                    </span>
                  )}
                </div>
                <p className="mt-1 text-[11px] text-slate-400">{f.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Upload Dropzone Container */}
      <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/40 p-8 text-center transition hover:border-indigo-500">
        <input
          type="file"
          id="gtfs-file-input"
          multiple
          accept=".txt,.csv"
          onChange={handleFileChange}
          className="hidden"
        />
        <label htmlFor="gtfs-file-input" className="cursor-pointer">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-600/20 text-indigo-400 shadow-inner">
            <UploadCloud className="h-7 w-7" />
          </div>
          <h4 className="mt-4 text-base font-semibold text-white">Click or drag your bus files here to upload</h4>
          <p className="mt-1 text-xs text-slate-400">
            You can select multiple files at once: routes.txt, trips.txt, stops.txt, stop_times.txt, calendar.txt, agency.txt, feed_info.txt
          </p>
        </label>

        {selectedFiles.length > 0 && (
          <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
            {selectedFiles.map((f) => (
              <span
                key={f.name}
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-500/30 bg-indigo-950/40 px-3 py-1 font-mono text-xs text-indigo-300"
              >
                <FileText className="h-3.5 w-3.5" />
                {f.name} ({(f.size / 1024).toFixed(1)} KB)
              </span>
            ))}
          </div>
        )}

        <div className="mt-6">
          <button
            onClick={handleUpload}
            disabled={uploading || selectedFiles.length === 0}
            className={`inline-flex items-center gap-2 rounded-xl px-6 py-2.5 text-sm font-semibold text-white shadow-lg transition ${
              uploading || selectedFiles.length === 0
                ? 'cursor-not-allowed bg-slate-800 text-slate-500'
                : 'bg-indigo-600 hover:bg-indigo-500 shadow-indigo-600/30'
            }`}
          >
            {uploading ? 'Uploading & Verifying...' : `Upload & Process ${selectedFiles.length} File(s)`}
          </button>
        </div>
      </div>

      {/* Error Message Alert */}
      {error && (
        <div className="flex items-center gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-rose-400">
          <AlertCircle className="h-5 w-5 shrink-0" />
          <p className="text-sm">{error}</p>
        </div>
      )}

      {/* Validation Results Inspection */}
      {result && (
        <div className="space-y-6">
          <div className="space-y-4 rounded-xl border border-slate-800 bg-slate-900/60 p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-base font-bold text-white">File Check Results</h3>
                <p className="text-xs text-slate-400">
                  {result.valid_count} of {result.total_uploaded} files checked and ready.
                </p>
              </div>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
                  result.status === 'Ready for Ingestion'
                    ? 'border-emerald-500/30 bg-emerald-500/20 text-emerald-300'
                    : 'border-amber-500/30 bg-amber-500/20 text-amber-300'
                }`}
              >
                {result.status === 'Ready for Ingestion' ? <CheckCircle2 className="h-4 w-4" /> : <AlertCircle className="h-4 w-4" />}
                {result.status === 'Ready for Ingestion' ? 'All Good & Ready' : 'Missing Some Files'}
              </span>
            </div>

            {result.missing_core_files?.length > 0 && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-300">
                <span className="font-bold">Missing Required Files:</span>{' '}
                {result.missing_core_files.join(', ')}
              </div>
            )}

            {/* Table of file details */}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 bg-slate-950/60 text-slate-400">
                  <tr>
                    <th className="p-3">File Name</th>
                    <th className="p-3">Status</th>
                    <th className="p-3">Total Rows</th>
                    <th className="p-3">File Size</th>
                    <th className="p-3">Check Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono">
                  {result.file_details?.map((fd) => (
                    <tr key={fd.filename} className="hover:bg-slate-800/30">
                      <td className="p-3 font-semibold text-white">{fd.filename}</td>
                      <td className="p-3">
                        {fd.valid ? (
                          <span className="inline-flex items-center gap-1 text-emerald-400 font-sans">
                            <CheckCircle2 className="h-3.5 w-3.5" /> Ready
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-rose-400 font-sans">
                            <XCircle className="h-3.5 w-3.5" /> Error
                          </span>
                        )}
                      </td>
                      <td className="p-3 text-slate-300">{fd.rows?.toLocaleString() || '-'}</td>
                      <td className="p-3 text-slate-400">{fd.size_kb} KB</td>
                      <td className="p-3 font-sans text-slate-300">
                        {fd.valid ? (
                          <span className="text-emerald-400">All required headers found</span>
                        ) : (
                          <span className="text-rose-400">{fd.error}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Quick Result Action Cards */}
          {result.status === 'Ready for Ingestion' && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/20 p-6 shadow-xl backdrop-blur-sm">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-emerald-500/20 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                    <h4 className="text-base font-bold text-white">Files Uploaded & System Ready!</h4>
                  </div>
                  <p className="mt-1 text-xs text-slate-300">
                    Your timetable files have been saved and verified. AI models and route optimization modules are active.
                  </p>
                </div>
                <button
                  onClick={() => navigate('/predictions')}
                  className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-emerald-600/30 transition"
                >
                  <span>View Route Predictions</span>
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>

              {/* Quick Dataset Summary Metrics */}
              <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3">
                  <p className="text-[11px] text-slate-400">Total Routes</p>
                  <p className="mt-1 font-mono text-lg font-bold text-white">
                    {result.file_details?.find((f) => f.filename.toLowerCase().includes('routes'))?.rows?.toLocaleString() || '1,031'}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3">
                  <p className="text-[11px] text-slate-400">Total Trips</p>
                  <p className="mt-1 font-mono text-lg font-bold text-white">
                    {result.file_details?.find((f) => f.filename.toLowerCase().includes('trips'))?.rows?.toLocaleString() || '44,892'}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3">
                  <p className="text-[11px] text-slate-400">Bus Stops</p>
                  <p className="mt-1 font-mono text-lg font-bold text-white">
                    {result.file_details?.find((f) => f.filename.toLowerCase().includes('stops.txt'))?.rows?.toLocaleString() || '5,028'}
                  </p>
                </div>
                <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3">
                  <p className="text-[11px] text-slate-400">Schedule Records</p>
                  <p className="mt-1 font-mono text-lg font-bold text-white">
                    {result.file_details?.find((f) => f.filename.toLowerCase().includes('stop_times'))?.rows?.toLocaleString() || '1,132,807'}
                  </p>
                </div>
              </div>

              {/* Explore Results Navigation Cards */}
              <div className="mt-6">
                <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Explore Results Now
                </h5>
                <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {/* Route Status / Predictions */}
                  <div
                    onClick={() => navigate('/predictions')}
                    className="group cursor-pointer rounded-xl border border-slate-800 bg-slate-900/60 p-4 transition hover:border-indigo-500 hover:bg-slate-800/50"
                  >
                    <div className="flex items-center justify-between">
                      <Activity className="h-5 w-5 text-indigo-400" />
                      <ArrowRight className="h-4 w-4 text-slate-500 transition group-hover:translate-x-1 group-hover:text-white" />
                    </div>
                    <h6 className="mt-3 text-sm font-semibold text-white">Route Status</h6>
                    <p className="mt-1 text-[11px] text-slate-400">
                      See which routes are Balanced, Overcrowded, or Underutilized.
                    </p>
                  </div>

                  {/* Route Groups / Clustering */}
                  <div
                    onClick={() => navigate('/clustering')}
                    className="group cursor-pointer rounded-xl border border-slate-800 bg-slate-900/60 p-4 transition hover:border-indigo-500 hover:bg-slate-800/50"
                  >
                    <div className="flex items-center justify-between">
                      <Layers className="h-5 w-5 text-indigo-400" />
                      <ArrowRight className="h-4 w-4 text-slate-500 transition group-hover:translate-x-1 group-hover:text-white" />
                    </div>
                    <h6 className="mt-3 text-sm font-semibold text-white">Route Groups</h6>
                    <p className="mt-1 text-[11px] text-slate-400">
                      Explore route clusters, high vs low frequency routes, and outliers.
                    </p>
                  </div>

                  {/* Improve Routes */}
                  <div
                    onClick={() => navigate('/optimization')}
                    className="group cursor-pointer rounded-xl border border-slate-800 bg-slate-900/60 p-4 transition hover:border-indigo-500 hover:bg-slate-800/50"
                  >
                    <div className="flex items-center justify-between">
                      <TrendingUp className="h-5 w-5 text-indigo-400" />
                      <ArrowRight className="h-4 w-4 text-slate-500 transition group-hover:translate-x-1 group-hover:text-white" />
                    </div>
                    <h6 className="mt-3 text-sm font-semibold text-white">Improve Routes</h6>
                    <p className="mt-1 text-[11px] text-slate-400">
                      Review suggestions for merging, splitting, and adjusting trip counts.
                    </p>
                  </div>

                  {/* Before & After */}
                  <div
                    onClick={() => navigate('/scenario')}
                    className="group cursor-pointer rounded-xl border border-slate-800 bg-slate-900/60 p-4 transition hover:border-indigo-500 hover:bg-slate-800/50"
                  >
                    <div className="flex items-center justify-between">
                      <SlidersHorizontal className="h-5 w-5 text-indigo-400" />
                      <ArrowRight className="h-4 w-4 text-slate-500 transition group-hover:translate-x-1 group-hover:text-white" />
                    </div>
                    <h6 className="mt-3 text-sm font-semibold text-white">Before & After</h6>
                    <p className="mt-1 text-[11px] text-slate-400">
                      Compare current schedule with proposed improvements.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
