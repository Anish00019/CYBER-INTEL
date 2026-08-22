import { apiClient } from "./client";
import type {
  AnalyticsFilters,
  AnalyticsOverview,
  DistributionResponse,
  TrendsResponse,
} from "../types/analytics";

function normalizeFilters(filters: AnalyticsFilters): AnalyticsFilters {
  const normalized: AnalyticsFilters = {};
  for (const [key, value] of Object.entries(filters) as [keyof AnalyticsFilters, string | undefined][]) {
    if (value) normalized[key] = value;
  }
  return normalized;
}

export async function getAnalyticsOverview(filters: AnalyticsFilters = {}): Promise<AnalyticsOverview> {
  const response = await apiClient.get<AnalyticsOverview>("/analytics/overview", {
    params: normalizeFilters(filters),
  });
  return response.data;
}

export async function getCategoryDistribution(filters: AnalyticsFilters = {}): Promise<DistributionResponse> {
  const response = await apiClient.get<DistributionResponse>("/analytics/categories", {
    params: normalizeFilters(filters),
  });
  return response.data;
}

export async function getComplaintTrends(filters: AnalyticsFilters = {}): Promise<TrendsResponse> {
  const response = await apiClient.get<TrendsResponse>("/analytics/trends", {
    params: normalizeFilters(filters),
  });
  return response.data;
}
