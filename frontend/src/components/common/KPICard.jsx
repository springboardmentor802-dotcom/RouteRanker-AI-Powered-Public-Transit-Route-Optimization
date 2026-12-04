import React from 'react';

export default function KPICard({ title, value, subtitle, icon: Icon, badge, badgeColor = 'emerald', color = 'indigo' }) {
  const colorMap = {
    indigo: 'from-indigo-600/20 to-indigo-900/10 border-indigo-500/30 text-indigo-400',
    emerald: 'from-emerald-600/20 to-emerald-900/10 border-emerald-500/30 text-emerald-400',
    amber: 'from-amber-600/20 to-amber-900/10 border-amber-500/30 text-amber-400',
    rose: 'from-rose-600/20 to-rose-900/10 border-rose-500/30 text-rose-400',
    cyan: 'from-cyan-600/20 to-cyan-900/10 border-cyan-500/30 text-cyan-400',
    violet: 'from-violet-600/20 to-violet-900/10 border-violet-500/30 text-violet-400',
  };

  const badgeMap = {
    emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    amber: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    rose: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
    indigo: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
  };

  const scheme = colorMap[color] || colorMap.indigo;
  const badgeStyle = badgeMap[badgeColor] || badgeMap.emerald;

  return (
    <div className={`relative overflow-hidden rounded-xl border bg-gradient-to-br ${scheme} p-5 shadow-lg backdrop-blur-sm transition-all duration-200 hover:border-slate-600`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">{title}</span>
        {Icon && (
          <div className="rounded-lg bg-slate-800/80 p-2 text-slate-200 shadow-inner">
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>

      <div className="mt-3 flex items-baseline gap-2">
        <span className="text-3xl font-extrabold tracking-tight text-white">{value}</span>
        {badge && (
          <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${badgeStyle}`}>
            {badge}
          </span>
        )}
      </div>

      {subtitle && <p className="mt-1.5 text-xs text-slate-400">{subtitle}</p>}
    </div>
  );
}

