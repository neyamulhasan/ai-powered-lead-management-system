import type { LeadDetail, LeadStatus } from "../types/lead";
import { NotificationBadge, StatusBadge, TemperatureBadge } from "./Badges";

interface LeadDetailPanelProps {
  lead: LeadDetail | null;
  loading: boolean;
  retryingAi: boolean;
  retryingNotify: boolean;
  actionError: string | null;
  actionNotice: string | null;
  onEdit: (lead: LeadDetail) => void;
  onDelete: (leadId: number) => void;
  onStatusChange: (leadId: number, status: LeadStatus) => void;
  onRetryAnalysis: (leadId: number) => void;
  onRetryNotification: (leadId: number) => void;
}

const STATUS_OPTIONS: LeadStatus[] = ["New", "Contacted", "Qualified", "Closed"];

export function LeadDetailPanel({
  lead,
  loading,
  retryingAi,
  retryingNotify,
  actionError,
  actionNotice,
  onEdit,
  onDelete,
  onStatusChange,
  onRetryAnalysis,
  onRetryNotification,
}: LeadDetailPanelProps) {
  if (loading && !lead) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-500">
        Loading lead details...
      </div>
    );
  }

  if (!lead) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-500">
        Select a lead from the list to view full details, AI qualification, and email notification logs.
      </div>
    );
  }

  const latestAnalysis = lead.latest_analysis;
  const latestNotification = lead.latest_notification;
  const isNotificationAccepted = latestNotification?.status === "accepted";

  return (
    <div className="space-y-4 rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-semibold text-slate-900">{lead.name}</h2>
            <StatusBadge status={lead.status} />
          </div>
          <p className="mt-1 text-sm text-slate-600">{lead.email}</p>
          <p className="text-xs text-slate-500">
            {lead.company ? `${lead.company} · ` : ""}
            {lead.phone || "No phone provided"}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => onEdit(lead)}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Edit
          </button>
          <button
            type="button"
            onClick={() => onDelete(lead.id)}
            className="rounded-md border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-100"
          >
            Delete
          </button>
        </div>
      </div>

      {actionError && (
        <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {actionError}
        </div>
      )}

      {actionNotice && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
          {actionNotice}
        </div>
      )}

      <div>
        <label
          htmlFor="detail-lead-status"
          className="block text-xs font-semibold uppercase tracking-wide text-slate-500"
        >
          Business Status
        </label>
        <select
          id="detail-lead-status"
          name="status"
          value={lead.status}
          onChange={(e) => onStatusChange(lead.id, e.target.value as LeadStatus)}
          className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-slate-900 focus:outline-none"
        >
          {STATUS_OPTIONS.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </div>

      <div>
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
          Inquiry Message
        </p>
        <p className="mt-1 whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-sm text-slate-800">
          {lead.message}
        </p>
      </div>

      <div className="rounded-md border border-slate-200 p-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-slate-900">AI Lead Analysis</h3>
            <TemperatureBadge temperature={latestAnalysis?.temperature} />
          </div>
          <button
            type="button"
            disabled={retryingAi}
            onClick={() => onRetryAnalysis(lead.id)}
            className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            {retryingAi ? "Analyzing..." : latestAnalysis ? "Re-run Analysis" : "Retry Analysis"}
          </button>
        </div>

        {latestAnalysis ? (
          <div className="mt-3 space-y-2 text-sm">
            <div>
              <span className="font-medium text-slate-700">Summary: </span>
              <span className="text-slate-600">{latestAnalysis.summary}</span>
            </div>
            <div>
              <span className="font-medium text-slate-700">Recommended Action: </span>
              <span className="text-slate-600">{latestAnalysis.recommended_action}</span>
            </div>
            <p className="text-xs text-slate-400">
              Analyzed at {new Date(latestAnalysis.created_at).toLocaleString()}
            </p>
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-500">
            No successful AI analysis stored yet. Click Retry Analysis to run Gemini qualification.
          </p>
        )}
      </div>

      <div className="rounded-md border border-slate-200 p-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold text-slate-900">Email Notification</h3>
            <NotificationBadge status={latestNotification?.status} />
          </div>
          {!isNotificationAccepted && (
            <button
              type="button"
              disabled={retryingNotify}
              onClick={() => onRetryNotification(lead.id)}
              className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              {retryingNotify ? "Sending..." : "Retry Notification"}
            </button>
          )}
        </div>

        {latestNotification ? (
          <div className="mt-3 space-y-1 text-xs text-slate-600">
            <p>
              <span className="font-medium">Provider:</span> {latestNotification.provider}
            </p>
            {latestNotification.status === "accepted" ? (
              <p className="text-emerald-700">
                Provider accepted request (ID: {latestNotification.provider_message_id || "n/a"}).
                Final inbox delivery is handled asynchronously by Resend.
              </p>
            ) : (
              <p className="text-red-700">
                Error: {latestNotification.error_message || "Notification attempt failed."}
              </p>
            )}
            <p className="text-slate-400">
              Logged at {new Date(latestNotification.created_at).toLocaleString()} (
              {lead.notifications.length} attempt{lead.notifications.length === 1 ? "" : "s"})
            </p>
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-500">
            No notification attempts logged yet.
          </p>
        )}
      </div>
    </div>
  );
}
