import { apiClient } from "./client";
import type { IntelligenceGraphResponse } from "../types/graph";

export async function getIntelligenceGraph(params: { complaint_id?: string; limit?: number } = {}): Promise<IntelligenceGraphResponse> {
  const response = await apiClient.get<IntelligenceGraphResponse>("/graph/intelligence", { params });
  return response.data;
}
