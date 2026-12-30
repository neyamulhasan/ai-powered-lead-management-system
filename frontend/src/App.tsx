import { useCallback, useEffect, useState } from "react";
import { apiBaseUrl, extractErrorMessage } from "./api/client";
import {
  checkBackendHealth,
  createLead,
  deleteLead,
  fetchDashboardStats,
  fetchLeadDetail,
  fetchLeads,
  retryLeadAnalysis,
  retryLeadNotification,
  updateLead,
  updateLeadStatus,
} from "./api/leads";
import { DashboardStatsPanel } from "./components/DashboardStats";
import { LeadDetailPanel } from "./components/LeadDetailPanel";
import { LeadFormModal } from "./components/LeadFormModal";
import { LeadTable } from "./components/LeadTable";
import type {
  DashboardStats,
  Lead,
  LeadDetail,
  LeadPayload,
  LeadStatus,
  LeadTemperature,
} from "./types/lead";

export function App() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedLead, setSelectedLead] = useState<LeadDetail | null>(null);
  const [selectedLeadId, setSelectedLeadId] = useState<number | null>(null);

  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<LeadStatus | "">("");
  const [tempFilter, setTempFilter] = useState<LeadTemperature | "">("");

  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [backendState, setBackendState] = useState<
    "connecting" | "waking" | "connected" | "error"
  >("connecting");
  const [pageError, setPageError] = useState<string | null>(null);
  const [bannerNotice, setBannerNotice] = useState<{
    message: string;
    tone: "success" | "error";
  } | null>(null);

  const [formOpen, setFormOpen] = useState(false);
  const [editingLead, setEditingLead] = useState<Lead | null>(null);
  const [formSubmitting, setFormSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [retryingAi, setRetryingAi] = useState(false);
  const [retryingNotify, setRetryingNotify] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailNotice, setDetailNotice] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedSearch(search);
    }, 250);
    return () => window.clearTimeout(timer);
  }, [search]);

  const loadStats = useCallback(async () => {
    try {
      const statsData = await fetchDashboardStats();
      setStats(statsData);
      setBackendState("connected");
    } catch (err) {
      setBackendState("error");
      setPageError(extractErrorMessage(err));
    }
  }, []);

  const loadLeads = useCallback(async () => {
    setLoadingList(true);
    setPageError(null);
    const slowTimer = window.setTimeout(() => {
      setBackendState((prev) => (prev === "connected" ? prev : "waking"));
    }, 2000);
    try {
      const leadsData = await fetchLeads({
        search: debouncedSearch,
        status: statusFilter,
        temperature: tempFilter,
      });
      setLeads(leadsData.items);
      setBackendState("connected");
    } catch (err) {
      setBackendState("error");
      setPageError(extractErrorMessage(err));
    } finally {
      window.clearTimeout(slowTimer);
      setLoadingList(false);
    }
  }, [debouncedSearch, statusFilter, tempFilter]);

  const verifyAndRefresh = useCallback(async () => {
    setBackendState("connecting");
    setPageError(null);
    const slowTimer = window.setTimeout(() => {
      setBackendState((prev) => (prev === "connected" ? prev : "waking"));
    }, 2000);
    try {
      await checkBackendHealth();
      setBackendState("connected");
      await Promise.all([loadStats(), loadLeads()]);
    } catch (err) {
      setBackendState("error");
      setPageError(extractErrorMessage(err));
    } finally {
      window.clearTimeout(slowTimer);
    }
  }, [loadStats, loadLeads]);

  const loadDashboardAndLeads = useCallback(async () => {
    await Promise.all([loadStats(), loadLeads()]);
  }, [loadStats, loadLeads]);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  useEffect(() => {
    loadLeads();
  }, [loadLeads]);

  const selectLead = useCallback(async (leadId: number) => {
    setSelectedLeadId(leadId);
    setLoadingDetail(true);
    setDetailError(null);
    setDetailNotice(null);
    try {
      const detail = await fetchLeadDetail(leadId);
      setSelectedLead(detail);
    } catch (err) {
      setDetailError(extractErrorMessage(err));
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  async function handleFormSubmit(payload: LeadPayload) {
    setFormSubmitting(true);
    setFormError(null);
    setBannerNotice(null);
    setDetailError(null);
    setDetailNotice(null);

    try {
      if (editingLead) {
        const updated = await updateLead(editingLead.id, payload);
        setSelectedLead(updated);
        setSelectedLeadId(updated.id);
        setBannerNotice({
          message: `Updated lead "${updated.name}".`,
          tone: "success",
        });
      } else {
        const created = await createLead(payload);
        setSelectedLead(created.lead);
        setSelectedLeadId(created.lead.id);
        const aiFailed = created.ai_analysis.status === "failed";
        const emailFailed = created.email_notification.status === "failed";
        const aiMsg =
          created.ai_analysis.status === "succeeded"
            ? "AI analysis completed."
            : `AI analysis failed (${created.ai_analysis.detail || "retry available"}).`;
        const emailMsg =
          created.email_notification.status === "accepted"
            ? "Resend accepted notification."
            : `Email failed (${created.email_notification.detail || "retry available"}).`;
        setBannerNotice({
          message: `Lead created. ${aiMsg} ${emailMsg}`,
          tone: aiFailed || emailFailed ? "error" : "success",
        });
      }
      setFormOpen(false);
      setEditingLead(null);
      await loadDashboardAndLeads();
    } catch (err) {
      setFormError(extractErrorMessage(err));
    } finally {
      setFormSubmitting(false);
    }
  }

  async function handleStatusChange(leadId: number, status: LeadStatus) {
    setPageError(null);
    setDetailError(null);
    try {
      const updated = await updateLeadStatus(leadId, status);
      if (selectedLeadId === leadId) {
        setSelectedLead(updated);
      }
      await loadDashboardAndLeads();
    } catch (err) {
      setPageError(extractErrorMessage(err));
    }
  }

  async function handleDelete(leadId: number) {
    if (!window.confirm("Delete this lead permanently?")) return;
    setPageError(null);
    try {
      await deleteLead(leadId);
      if (selectedLeadId === leadId) {
        setSelectedLeadId(null);
        setSelectedLead(null);
      }
      setBannerNotice({ message: "Lead deleted.", tone: "success" });
      await loadDashboardAndLeads();
    } catch (err) {
      setPageError(extractErrorMessage(err));
    }
  }

  async function handleRetryAnalysis(leadId: number) {
    setRetryingAi(true);
    setDetailError(null);
    setDetailNotice(null);
    try {
      const res = await retryLeadAnalysis(leadId);
      setSelectedLead(res.lead);
      setDetailNotice(`AI analysis succeeded: ${res.analysis.temperature}.`);
      await loadDashboardAndLeads();
    } catch (err) {
      setDetailError(extractErrorMessage(err));
    } finally {
      setRetryingAi(false);
    }
  }

  async function handleRetryNotification(leadId: number) {
    setRetryingNotify(true);
    setDetailError(null);
    setDetailNotice(null);
    try {
      const res = await retryLeadNotification(leadId);
      setSelectedLead(res.lead);
      setDetailNotice(res.detail);
      await loadDashboardAndLeads();
    } catch (err) {
      setDetailError(extractErrorMessage(err));
      try {
        const refreshed = await fetchLeadDetail(leadId);
        setSelectedLead(refreshed);
        await loadDashboardAndLeads();
      } catch {
        // Keep primary error message visible
      }
    } finally {
      setRetryingNotify(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              AI-Powered Lead Management
            </h1>
            <p className="text-xs text-slate-500">
              FastAPI + PostgreSQL + Gemini AI + Resend Notifications
            </p>
          </div>
          <div className="flex items-center gap-3">
            <a
              href={`${apiBaseUrl}/docs`}
              target="_blank"
              rel="noopener noreferrer"
              className="shrink-0 whitespace-nowrap rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              API Docs
            </a>
            <button
              type="button"
              onClick={() => {
                setEditingLead(null);
                setFormError(null);
                setFormOpen(true);
              }}
              className="shrink-0 whitespace-nowrap rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
            >
              + New Lead
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        <div
          className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-4 py-2.5 text-xs ${
            backendState === "connected"
              ? "border-emerald-200 bg-emerald-50/70 text-emerald-900"
              : backendState === "error"
                ? "border-red-200 bg-red-50 text-red-800"
                : "border-amber-200 bg-amber-50 text-amber-900"
          }`}
        >
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 font-semibold ${
                backendState === "connected"
                  ? "bg-emerald-100 text-emerald-800"
                  : backendState === "error"
                    ? "bg-red-100 text-red-800"
                    : "bg-amber-100 text-amber-900"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  backendState === "connected"
                    ? "bg-emerald-500"
                    : backendState === "error"
                      ? "bg-red-500"
                      : "animate-pulse bg-amber-500"
                }`}
              />
              {backendState === "connected"
                ? "Backend connected"
                : backendState === "error"
                  ? "Backend waking up / unreachable"
                  : "Waking up backend..."}
            </span>
            <span>
              {backendState === "connected"
                ? "Free-tier hosting notice: backend sleeps after 15 min of inactivity and may take ~30–50s to wake up — refresh and wait if a request pauses."
                : "Free-tier hosting notice: the backend sleeps after 15 min of inactivity and takes ~30–50s to start. Please wait and click Refresh if needed."}
            </span>
          </div>
          {backendState !== "connected" && (
            <button
              type="button"
              onClick={verifyAndRefresh}
              className="shrink-0 rounded border border-current px-2.5 py-1 font-medium hover:bg-white/60"
            >
              Refresh / Retry
            </button>
          )}
        </div>

        <DashboardStatsPanel stats={stats} loading={loadingList} />

        {pageError && (
          <div className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {pageError}
          </div>
        )}

        {bannerNotice && (
          <div
            className={`flex items-center justify-between rounded-md border px-4 py-3 text-sm shadow-sm ${
              bannerNotice.tone === "error"
                ? "border-red-200 bg-red-50 text-red-700"
                : "border-emerald-200 bg-emerald-50 text-emerald-800"
            }`}
          >
            <span>{bannerNotice.message}</span>
            <button
              type="button"
              onClick={() => setBannerNotice(null)}
              className={`text-xs font-medium ${
                bannerNotice.tone === "error"
                  ? "text-red-600 hover:text-red-800"
                  : "text-emerald-700 hover:text-emerald-900"
              }`}
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
          <input
            id="lead-search"
            name="search"
            type="text"
            autoComplete="off"
            aria-label="Search leads"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, email, company, or message..."
            className="min-w-[220px] flex-1 rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-slate-900 focus:outline-none"
          />
          <select
            id="filter-status"
            name="status_filter"
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as LeadStatus | "")}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="New">New</option>
            <option value="Contacted">Contacted</option>
            <option value="Qualified">Qualified</option>
            <option value="Closed">Closed</option>
          </select>
          <select
            id="filter-temperature"
            name="temperature_filter"
            aria-label="Filter by AI classification"
            value={tempFilter}
            onChange={(e) => setTempFilter(e.target.value as LeadTemperature | "")}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All AI Tiers</option>
            <option value="Hot">Hot</option>
            <option value="Warm">Warm</option>
            <option value="Cold">Cold</option>
          </select>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <LeadTable
              leads={leads}
              selectedLeadId={selectedLeadId}
              loading={loadingList}
              onSelectLead={selectLead}
              onEditLead={(lead) => {
                setEditingLead(lead);
                setFormError(null);
                setFormOpen(true);
              }}
              onDeleteLead={handleDelete}
              onStatusChange={handleStatusChange}
            />
          </div>

          <div className="lg:col-span-5">
            <LeadDetailPanel
              lead={selectedLead}
              loading={loadingDetail}
              retryingAi={retryingAi}
              retryingNotify={retryingNotify}
              actionError={detailError}
              actionNotice={detailNotice}
              onEdit={(lead) => {
                setEditingLead(lead);
                setFormError(null);
                setFormOpen(true);
              }}
              onDelete={handleDelete}
              onStatusChange={handleStatusChange}
              onRetryAnalysis={handleRetryAnalysis}
              onRetryNotification={handleRetryNotification}
            />
          </div>
        </div>
      </main>

      <LeadFormModal
        isOpen={formOpen}
        initialLead={editingLead}
        submitting={formSubmitting}
        error={formError}
        onClose={() => {
          setFormOpen(false);
          setEditingLead(null);
        }}
        onSubmit={handleFormSubmit}
      />
    </div>
  );
}

export default App;
