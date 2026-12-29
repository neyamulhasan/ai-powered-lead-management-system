import type { LeadStatus, LeadTemperature, NotificationStatus } from "../types/lead";

const STATUS_STYLES: Record<LeadStatus, string> = {
  New: "bg-blue-100 text-blue-800 border-blue-200",
  Contacted: "bg-amber-100 text-amber-800 border-amber-200",
  Qualified: "bg-emerald-100 text-emerald-800 border-emerald-200",
  Closed: "bg-slate-200 text-slate-700 border-slate-300",
};

const TEMP_STYLES: Record<LeadTemperature, string> = {
  Hot: "bg-rose-100 text-rose-800 border-rose-200",
  Warm: "bg-orange-100 text-orange-800 border-orange-200",
  Cold: "bg-sky-100 text-sky-800 border-sky-200",
};

const NOTIFICATION_STYLES: Record<NotificationStatus, string> = {
  accepted: "bg-emerald-100 text-emerald-800 border-emerald-200",
  failed: "bg-red-100 text-red-800 border-red-200",
};

export function StatusBadge({ status }: { status: LeadStatus }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${STATUS_STYLES[status]}`}
    >
      {status}
    </span>
  );
}

export function TemperatureBadge({ temperature }: { temperature?: LeadTemperature | null }) {
  if (!temperature) {
    return (
      <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
        Unanalyzed
      </span>
    );
  }
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${TEMP_STYLES[temperature]}`}
    >
      {temperature}
    </span>
  );
}

export function NotificationBadge({ status }: { status?: NotificationStatus | null }) {
  if (!status) {
    return (
      <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
        Not Sent
      </span>
    );
  }
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${NOTIFICATION_STYLES[status]}`}
    >
      {status === "accepted" ? "Accepted" : "Failed"}
    </span>
  );
}
