import { apiClient } from "./client";
import type { AuditLogListResponse } from "../types/audit";

export async function listAuditLogs(params: { action?: string; complaint_id?: string; user_id?: string; limit?: number; offset?: number } = {}): Promise<AuditLogListResponse> {
  const response = await apiClient.get<AuditLogListResponse>("/audit-logs", { params });
  return response.data;
}
