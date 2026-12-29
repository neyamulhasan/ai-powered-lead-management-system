import type { Lead, LeadStatus } from "../types/lead";
import { NotificationBadge, TemperatureBadge } from "./Badges";

interface LeadTableProps {
  leads: Lead[];
  selectedLeadId: number | null;
  loading: boolean;
  onSelectLead: (leadId: number) => void;
  onEditLead: (lead: Lead) => void;
  onDeleteLead: (leadId: number) => void;
  onStatusChange: (leadId: number, status: LeadStatus) => void;
}

const STATUS_OPTIONS: LeadStatus[] = ["New", "Contacted", "Qualified", "Closed"];

export function LeadTable({
  leads,
  selectedLeadId,
  loading,
  onSelectLead,
  onEditLead,
  onDeleteLead,
  onStatusChange,
}: LeadTableProps) {
  if (loading && leads.length === 0) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        Loading leads...
      </div>
    );
  }

  if (leads.length === 0) {
    return (
      <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
        No leads match your current filters. Create a lead to get started.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
        <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-500">
          <tr>
            <th className="px-4 py-3">Lead</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">AI Temp</th>
            <th className="px-4 py-3">Email Alert</th>
            <th className="px-4 py-3 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200">
          {leads.map((lead) => {
            const isSelected = lead.id === selectedLeadId;
            return (
              <tr
                key={lead.id}
                onClick={() => onSelectLead(lead.id)}
                className={`cursor-pointer transition-colors hover:bg-slate-50 ${
                  isSelected ? "bg-slate-100/80" : ""
                }`}
              >
                <td className="px-4 py-3">
                  <div className="font-medium text-slate-900">{lead.name}</div>
                  <div className="text-xs text-slate-500">
                    {lead.email}
                    {lead.company ? ` · ${lead.company}` : ""}
                  </div>
                </td>
                <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                  <select
                    id={`lead-row-status-${lead.id}`}
                    name="status"
                    aria-label={`Status for ${lead.name}`}
                    value={lead.status}
                    onChange={(e) =>
                      onStatusChange(lead.id, e.target.value as LeadStatus)
                    }
                    className="rounded border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-800 focus:border-slate-900 focus:outline-none"
                  >
                    {STATUS_OPTIONS.map((status) => (
                      <option key={status} value={status}>
                        {status}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="px-4 py-3">
                  <TemperatureBadge temperature={lead.latest_analysis?.temperature} />
                </td>
                <td className="px-4 py-3">
                  <NotificationBadge status={lead.latest_notification?.status} />
                </td>
                <td
                  className="px-4 py-3 text-right"
                  onClick={(e) => e.stopPropagation()}
                >
                  <div className="inline-flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => onSelectLead(lead.id)}
                      className="rounded px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200"
                    >
                      View
                    </button>
                    <button
                      type="button"
                      onClick={() => onEditLead(lead)}
                      className="rounded px-2 py-1 text-xs font-medium text-blue-700 hover:bg-blue-50"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteLead(lead.id)}
                      className="rounded px-2 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                    >
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
