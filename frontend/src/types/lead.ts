export type LeadStatus = "New" | "Contacted" | "Qualified" | "Closed";
export type LeadTemperature = "Hot" | "Warm" | "Cold";
export type NotificationStatus = "accepted" | "failed";

export interface LeadAnalysis {
  id: number;
  lead_id: number;
  temperature: LeadTemperature;
  summary: string;
  recommended_action: string;
  created_at: string;
}

export interface NotificationLog {
  id: number;
  lead_id: number;
  provider: string;
  status: NotificationStatus;
  error_message: string | null;
  provider_message_id: string | null;
  created_at: string;
}

export interface Lead {
  id: number;
  name: string;
  email: string;
  phone: string | null;
  company: string | null;
  message: string;
  status: LeadStatus;
  created_at: string;
  updated_at: string;
  latest_analysis: LeadAnalysis | null;
  latest_notification: NotificationLog | null;
}

export interface LeadDetail extends Lead {
  analyses: LeadAnalysis[];
  notifications: NotificationLog[];
}

export interface ProcessingStepStatus {
  status: "succeeded" | "accepted" | "failed" | "skipped";
  detail: string | null;
}

export interface LeadCreateResponse {
  lead: LeadDetail;
  ai_analysis: ProcessingStepStatus;
  email_notification: ProcessingStepStatus;
}

export interface LeadListResponse {
  items: Lead[];
  total: number;
}

export interface DashboardStats {
  total_leads: number;
  by_status: Record<string, number>;
  by_temperature: Record<string, number>;
}

export interface LeadPayload {
  name: string;
  email: string;
  phone?: string | null;
  company?: string | null;
  message: string;
  status?: LeadStatus;
}

export interface AnalyzeLeadResponse {
  lead: LeadDetail;
  analysis: LeadAnalysis;
  status: "succeeded";
}

export interface NotifyLeadResponse {
  lead: LeadDetail;
  notification: NotificationLog;
  status: "accepted";
  already_notified: boolean;
  detail: string;
}
