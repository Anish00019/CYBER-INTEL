export interface DistributionPoint {
  name: string;
  count: number;
}

export interface TrendPoint {
  date: string;
  count: number;
}

export interface RelatedCaseCluster {
  complaint_id: string;
  case_number: string;
  title: string;
  related_count: number;
  average_similarity: number;
  max_similarity: number;
  relationship_label: string;
}

export interface AnalyticsOverview {
  total_complaints: number;
  new_complaints: number;
  pending_cases: number;
  high_risk_cases: number;
  critical_cases: number;
  resolved_cases: number;
  category_distribution: DistributionPoint[];
  risk_distribution: DistributionPoint[];
  status_distribution: DistributionPoint[];
  complaint_trends: TrendPoint[];
  related_case_clusters: RelatedCaseCluster[];
  generated_at_utc: string;
  disclaimer: string;
}

export interface AnalyticsFilters {
  status?: string;
  category?: string;
  risk_level?: string;
  assigned_investigator_id?: string;
  date_from?: string;
  date_to?: string;
}

export interface DistributionResponse {
  items: DistributionPoint[];
  total: number;
  generated_at_utc: string;
  disclaimer: string;
}

export interface TrendsResponse {
  items: TrendPoint[];
  total: number;
  generated_at_utc: string;
  disclaimer: string;
}
