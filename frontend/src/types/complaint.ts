export type ComplaintStatus =
  | "NEW"
  | "UNDER_REVIEW"
  | "ASSIGNED"
  | "IN_PROGRESS"
  | "ESCALATED"
  | "RESOLVED"
  | "CLOSED"
  | string;

export interface Complaint {
  id: string;
  case_number: string;
  citizen_id: string;
  title: string;
  description: string;
  incident_date?: string | null;
  incident_type?: string | null;
  amount_lost?: string | null;
  contact_info?: string | null;
  phone_number?: string | null;
  email?: string | null;
  url?: string | null;
  upi_id?: string | null;
  transaction_id?: string | null;
  status: ComplaintStatus;
  category?: string | null;
  subcategory?: string | null;
  classification_confidence?: number | null;
  risk_score?: number | null;
  risk_level?: string | null;
  risk_factors: string[];
  routing_queue?: string | null;
  ai_summary?: string | null;
  ai_disclaimer?: string;
  created_at: string;
  updated_at: string;
}

export interface ComplaintCreatePayload {
  title: string;
  description: string;
  incident_date?: string | null;
  incident_type?: string | null;
  amount_lost?: string | null;
  contact_info?: string | null;
  phone_number?: string | null;
  email?: string | null;
  url?: string | null;
  upi_id?: string | null;
  transaction_id?: string | null;
}

export type ComplaintUpdatePayload = Partial<ComplaintCreatePayload> & {
  status?: ComplaintStatus;
};

export interface ComplaintListResponse {
  items: Complaint[];
  total: number;
  limit: number;
  offset: number;
}

export interface Evidence {
  id: string;
  complaint_id: string;
  uploaded_by_id: string;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  sha256_hash?: string | null;
  ocr_status: string;
  uploaded_at: string;
}

export interface EvidenceListResponse {
  items: Evidence[];
}

export interface ExtractedEntity {
  id: string;
  complaint_id: string;
  type: string;
  value: string;
  normalized_value?: string | null;
  confidence?: number | null;
  source: string;
  start_char?: number | null;
  end_char?: number | null;
  created_at: string;
}

export interface EntityListResponse {
  entities: ExtractedEntity[];
  disclaimer: string;
}

export interface ClassificationOutput {
  category: string;
  subcategory: string;
  confidence: number;
  is_confident: boolean;
  model_name: string;
  threshold: number;
}

export interface RiskResponse {
  score: number;
  level: string;
  factors: string[];
  engine_version: string;
  disclaimer: string;
}

export interface SimilarCase {
  complaint_id: string;
  case_number: string;
  title: string;
  status: string;
  category?: string | null;
  risk_level?: string | null;
  similarity_score: number;
  similarity_percentage: number;
  explanation?: string | null;
  relationship_label: string;
  created_at: string;
}

export interface SimilarCasesResponse {
  label: string;
  threshold: number;
  method: string;
  embedding_model: string;
  items: SimilarCase[];
  disclaimer: string;
}

export interface UrlAnalysis {
  id: string;
  complaint_id: string;
  url: string;
  risk: string;
  score: number;
  indicators: string[];
  analyzer_version: string;
  created_at: string;
}

export interface UrlAnalysisListResponse {
  items: UrlAnalysis[];
  disclaimer: string;
}

export interface Assignment {
  id: string;
  complaint_id: string;
  case_number: string;
  investigator_id?: string | null;
  investigator_name?: string | null;
  investigator_email?: string | null;
  assigned_by_id?: string | null;
  assigned_by_name?: string | null;
  queue_name?: string | null;
  reason?: string | null;
  is_active: boolean;
  assigned_at: string;
  unassigned_at?: string | null;
}

export interface AssignmentListResponse {
  items: Assignment[];
}

export interface AssignmentRequest {
  investigator_id?: string | null;
  queue_name?: string | null;
  reason?: string | null;
}

export interface InvestigatorNote {
  id: string;
  complaint_id: string;
  author_id: string;
  author_name: string;
  author_role: string;
  note_text: string;
  is_internal: boolean;
  created_at: string;
  updated_at: string;
}

export interface NoteListResponse {
  items: InvestigatorNote[];
}

export interface NoteCreateRequest {
  note_text: string;
  is_internal?: boolean;
}

export interface StatusChangeRequest {
  status: string;
  note_text?: string | null;
}

export interface ComplaintAnalysisResponse {
  complaint_id: string;
  case_number: string;
  classification: ClassificationOutput;
  entities: ExtractedEntity[];
  risk: RiskResponse;
  disclaimer: string;
  entity_disclaimer: string;
}
