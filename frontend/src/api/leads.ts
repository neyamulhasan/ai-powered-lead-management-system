import { apiClient } from "./client";
import type {
  AnalyzeLeadResponse,
  DashboardStats,
  LeadCreateResponse,
  LeadDetail,
  LeadListResponse,
  LeadPayload,
  LeadStatus,
  LeadTemperature,
  NotifyLeadResponse,
} from "../types/lead";

export interface LeadQueryFilters {
  search?: string;
  status?: LeadStatus | "";
  temperature?: LeadTemperature | "";
}

export async function checkBackendHealth(): Promise<{ status: string }> {
  const { data } = await apiClient.get<{ status: string }>("/health");
  return data;
}

export async function fetchDashboardStats(): Promise<DashboardStats> {
  const { data } = await apiClient.get<DashboardStats>("/api/dashboard/stats");
  return data;
}

export async function fetchLeads(filters: LeadQueryFilters = {}): Promise<LeadListResponse> {
  const params: Record<string, string> = {};
  if (filters.search?.trim()) params.search = filters.search.trim();
  if (filters.status) params.status = filters.status;
  if (filters.temperature) params.temperature = filters.temperature;

  const { data } = await apiClient.get<LeadListResponse>("/api/leads", { params });
  return data;
}

export async function fetchLeadDetail(leadId: number): Promise<LeadDetail> {
  const { data } = await apiClient.get<LeadDetail>(`/api/leads/${leadId}`);
  return data;
}

export async function createLead(payload: LeadPayload): Promise<LeadCreateResponse> {
  const { data } = await apiClient.post<LeadCreateResponse>("/api/leads", payload);
  return data;
}

export async function updateLead(
  leadId: number,
  payload: Partial<LeadPayload>
): Promise<LeadDetail> {
  const { data } = await apiClient.put<LeadDetail>(`/api/leads/${leadId}`, payload);
  return data;
}

export async function updateLeadStatus(
  leadId: number,
  status: LeadStatus
): Promise<LeadDetail> {
  const { data } = await apiClient.patch<LeadDetail>(`/api/leads/${leadId}/status`, {
    status,
  });
  return data;
}

export async function deleteLead(leadId: number): Promise<void> {
  await apiClient.delete(`/api/leads/${leadId}`);
}

export async function retryLeadAnalysis(leadId: number): Promise<AnalyzeLeadResponse> {
  const { data } = await apiClient.post<AnalyzeLeadResponse>(`/api/leads/${leadId}/analyze`);
  return data;
}

export async function retryLeadNotification(leadId: number): Promise<NotifyLeadResponse> {
  const { data } = await apiClient.post<NotifyLeadResponse>(`/api/leads/${leadId}/notify`);
  return data;
}
