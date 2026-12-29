import type { DashboardStats } from "../types/lead";

interface DashboardStatsProps {
  stats: DashboardStats | null;
  loading: boolean;
}

const STATUS_KEYS = ["New", "Contacted", "Qualified", "Closed"];
const TEMP_KEYS = ["Hot", "Warm", "Cold", "Unanalyzed"];

export function DashboardStatsPanel({ stats, loading }: DashboardStatsProps) {
  if (loading && !stats) {
    return (
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {[1, 2, 3].map((item) => (
          <div
            key={item}
            className="h-28 animate-pulse rounded-lg border border-slate-200 bg-white p-4"
          />
        ))}
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
      <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Total Leads
        </p>
        <p className="mt-2 text-3xl font-bold text-slate-900">
          {stats?.total_leads ?? 0}
        </p>
        <p className="mt-1 text-xs text-slate-500">Persisted in database</p>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Leads by Status
        </p>
        <div className="mt-2 grid grid-cols-2 gap-2 text-sm">
          {STATUS_KEYS.map((key) => (
            <div key={key} className="flex items-center justify-between rounded bg-slate-50 px-2 py-1">
              <span className="text-slate-600">{key}</span>
              <span className="font-semibold text-slate-900">
                {stats?.by_status?.[key] ?? 0}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Leads by AI Classification
        </p>
        <div className="mt-2 grid grid-cols-2 gap-2 text-sm">
          {TEMP_KEYS.map((key) => (
            <div key={key} className="flex items-center justify-between rounded bg-slate-50 px-2 py-1">
              <span className="text-slate-600">{key}</span>
              <span className="font-semibold text-slate-900">
                {stats?.by_temperature?.[key] ?? 0}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
