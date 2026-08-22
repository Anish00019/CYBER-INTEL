import { apiClient } from "./client";
import type {
  Assignment,
  AssignmentListResponse,
  AssignmentRequest,
  Complaint,
  ComplaintAnalysisResponse,
  ComplaintCreatePayload,
  ComplaintListResponse,
  ComplaintUpdatePayload,
  EntityListResponse,
  Evidence,
  EvidenceListResponse,
  InvestigatorNote,
  NoteCreateRequest,
  NoteListResponse,
  RiskResponse,
  SimilarCasesResponse,
  StatusChangeRequest,
  UrlAnalysisListResponse,
} from "../types/complaint";

export interface ComplaintListParams {
  status?: string;
  category?: string;
  risk_level?: string;
  q?: string;
  assigned_investigator_id?: string;
  date_from?: string;
  date_to?: string;
  limit?: number;
  offset?: number;
}

export async function listComplaints(params: ComplaintListParams = {}): Promise<ComplaintListResponse> {
  const response = await apiClient.get<ComplaintListResponse>("/complaints", { params });
  return response.data;
}

export async function createComplaint(payload: ComplaintCreatePayload): Promise<Complaint> {
  const response = await apiClient.post<Complaint>("/complaints", payload);
  return response.data;
}

export async function getComplaint(complaintId: string): Promise<Complaint> {
  const response = await apiClient.get<Complaint>(`/complaints/${complaintId}`);
  return response.data;
}

export async function analyzeComplaint(complaintId: string): Promise<ComplaintAnalysisResponse> {
  const response = await apiClient.post<ComplaintAnalysisResponse>(`/complaints/${complaintId}/analyze`);
  return response.data;
}

export async function listEntities(complaintId: string): Promise<EntityListResponse> {
  const response = await apiClient.get<EntityListResponse>(`/complaints/${complaintId}/entities`);
  return response.data;
}

export async function getRisk(complaintId: string): Promise<RiskResponse> {
  const response = await apiClient.get<RiskResponse>(`/complaints/${complaintId}/risk`);
  return response.data;
}

export async function listSimilarCases(
  complaintId: string,
  options: { refresh?: boolean; limit?: number } = {},
): Promise<SimilarCasesResponse> {
  const response = await apiClient.get<SimilarCasesResponse>(`/complaints/${complaintId}/similar`, {
    params: options,
  });
  return response.data;
}

export async function listUrlAnalysis(
  complaintId: string,
  options: { refresh?: boolean } = {},
): Promise<UrlAnalysisListResponse> {
  const response = await apiClient.get<UrlAnalysisListResponse>(`/complaints/${complaintId}/url-analysis`, {
    params: options,
  });
  return response.data;
}

export async function assignComplaint(
  complaintId: string,
  payload: AssignmentRequest,
): Promise<Assignment> {
  const response = await apiClient.post<Assignment>(`/complaints/${complaintId}/assign`, payload);
  return response.data;
}

export async function listAssignments(complaintId: string): Promise<AssignmentListResponse> {
  const response = await apiClient.get<AssignmentListResponse>(`/complaints/${complaintId}/assignments`);
  return response.data;
}

export async function addNote(complaintId: string, payload: NoteCreateRequest): Promise<InvestigatorNote> {
  const response = await apiClient.post<InvestigatorNote>(`/complaints/${complaintId}/notes`, payload);
  return response.data;
}

export async function listNotes(complaintId: string): Promise<NoteListResponse> {
  const response = await apiClient.get<NoteListResponse>(`/complaints/${complaintId}/notes`);
  return response.data;
}

export async function changeCaseStatus(
  complaintId: string,
  payload: StatusChangeRequest,
): Promise<Complaint> {
  const response = await apiClient.post<Complaint>(`/complaints/${complaintId}/status`, payload);
  return response.data;
}

export async function updateComplaint(
  complaintId: string,
  payload: ComplaintUpdatePayload,
): Promise<Complaint> {
  const response = await apiClient.put<Complaint>(`/complaints/${complaintId}`, payload);
  return response.data;
}

export async function deleteComplaint(complaintId: string): Promise<void> {
  await apiClient.delete(`/complaints/${complaintId}`);
}

export async function uploadEvidence(complaintId: string, file: File): Promise<Evidence> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await apiClient.post<Evidence>(`/complaints/${complaintId}/evidence`, formData);
  return response.data;
}

export async function listEvidence(complaintId: string): Promise<EvidenceListResponse> {
  const response = await apiClient.get<EvidenceListResponse>(`/complaints/${complaintId}/evidence`);
  return response.data;
}
