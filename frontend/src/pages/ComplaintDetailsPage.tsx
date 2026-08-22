import { ChangeEvent, FormEvent, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import {
  addNote,
  analyzeComplaint,
  assignComplaint,
  changeCaseStatus,
  deleteComplaint,
  getComplaint,
  listAssignments,
  listEntities,
  listEvidence,
  listNotes,
  listSimilarCases,
  listUrlAnalysis,
  updateComplaint,
  uploadEvidence,
} from "../api/complaints";
import { parseApiError } from "../api/client";
import { listInvestigators } from "../api/users";
import { useAuth } from "../auth/AuthProvider";
import {
  ComplaintRiskBadge,
  ComplaintStatusBadge,
} from "../components/complaints/ComplaintStatusBadge";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardBody, CardHeader } from "../components/ui/Card";
import { Input, Label, Select, Textarea } from "../components/ui/Input";
import { LoadingState } from "../components/ui/LoadingState";
import type {
  Assignment,
  Complaint,
  Evidence,
  ExtractedEntity,
  InvestigatorNote,
  SimilarCasesResponse,
  UrlAnalysis,
} from "../types/complaint";
import type { UserPublic } from "../types/auth";
import { formatCurrency, formatDateTime, formatFileSize } from "../utils/format";
import { isAdmin, isCitizen, isInvestigator } from "../utils/roles";

const statusOptions = [
  "NEW",
  "UNDER_REVIEW",
  "ASSIGNED",
  "IN_PROGRESS",
  "ESCALATED",
  "RESOLVED",
  "CLOSED",
];

export function ComplaintDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [complaint, setComplaint] = useState<Complaint | null>(null);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [entities, setEntities] = useState<ExtractedEntity[]>([]);
  const [similarCases, setSimilarCases] = useState<SimilarCasesResponse | null>(null);
  const [urlAnalysis, setUrlAnalysis] = useState<UrlAnalysis[]>([]);
  const [urlAnalysisDisclaimer, setUrlAnalysisDisclaimer] = useState<string | null>(null);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [notes, setNotes] = useState<InvestigatorNote[]>([]);
  const [investigators, setInvestigators] = useState<UserPublic[]>([]);
  const [entityDisclaimer, setEntityDisclaimer] = useState<string | null>(null);
  const [riskDisclaimer, setRiskDisclaimer] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisDisclaimer, setAnalysisDisclaimer] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [status, setStatus] = useState("");
  const [statusNote, setStatusNote] = useState("");
  const [assignmentForm, setAssignmentForm] = useState({ investigator_id: "", queue_name: "", reason: "" });
  const [noteText, setNoteText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileInputKey, setFileInputKey] = useState(0);

  const canEditCitizenFields = useMemo(
    () =>
      Boolean(
        complaint &&
          user &&
          isCitizen(user.role) &&
          complaint.citizen_id === user.id &&
          complaint.status === "NEW",
      ),
    [complaint, user],
  );

  const canUpdateStatus = Boolean(user && (isAdmin(user.role) || isInvestigator(user.role)));
  const canDelete = Boolean(
    complaint &&
      user &&
      (isAdmin(user.role) ||
        (isCitizen(user.role) && complaint.citizen_id === user.id && complaint.status === "NEW")),
  );

  useEffect(() => {
    let active = true;

    async function loadDetails() {
      if (!id) return;
      setIsLoading(true);
      setError(null);
      try {
        const [complaintResponse, evidenceResponse, entityResponse, similarResponse, urlResponse] = await Promise.all([
          getComplaint(id),
          listEvidence(id),
          listEntities(id),
          listSimilarCases(id),
          listUrlAnalysis(id),
        ]);

        const canLoadInternal = isAdmin(user?.role) || isInvestigator(user?.role);
        const [assignmentResponse, noteResponse, investigatorResponse] = await Promise.all([
          canLoadInternal ? listAssignments(id).catch(() => ({ items: [] })) : Promise.resolve({ items: [] }),
          canLoadInternal ? listNotes(id).catch(() => ({ items: [] })) : Promise.resolve({ items: [] }),
          isAdmin(user?.role) ? listInvestigators().catch(() => []) : Promise.resolve([]),
        ]);

        if (!active) return;
        setComplaint(complaintResponse);
        setEvidence(evidenceResponse.items);
        setEntities(entityResponse.entities);
        setSimilarCases(similarResponse);
        setUrlAnalysis(urlResponse.items);
        setUrlAnalysisDisclaimer(urlResponse.disclaimer);
        setAssignments(assignmentResponse.items);
        setNotes(noteResponse.items);
        setInvestigators(investigatorResponse);
        setEntityDisclaimer(entityResponse.disclaimer);
        setEditTitle(complaintResponse.title);
        setEditDescription(complaintResponse.description);
        setStatus(complaintResponse.status);
      } catch (apiError) {
        if (active) setError(parseApiError(apiError, "Unable to load complaint details.").message);
      } finally {
        if (active) setIsLoading(false);
      }
    }

    void loadDetails();
    return () => {
      active = false;
    };
  }, [id, user?.role]);

  async function handleCitizenUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!complaint) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const updated = await updateComplaint(complaint.id, {
        title: editTitle,
        description: editDescription,
      });
      setComplaint(updated);
      setSuccess("Complaint updated successfully.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to update complaint.").message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleStatusUpdate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!complaint) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const updated = await changeCaseStatus(complaint.id, { status, note_text: statusNote || null });
      setComplaint(updated);
      setStatusNote("");
      if (statusNote) {
        const noteResponse = await listNotes(complaint.id).catch(() => ({ items: [] }));
        setNotes(noteResponse.items);
      }
      setSuccess("Status updated successfully.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to update status.").message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleQuickStatus(nextStatus: string) {
    if (!complaint) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const updated = await changeCaseStatus(complaint.id, { status: nextStatus });
      setComplaint(updated);
      setStatus(updated.status);
      setSuccess(`Case marked ${nextStatus.replace(/_/g, " ").toLowerCase()}.`);
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to update status.").message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleAssign(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!complaint) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const assignment = await assignComplaint(complaint.id, {
        investigator_id: assignmentForm.investigator_id || null,
        queue_name: assignmentForm.queue_name || null,
        reason: assignmentForm.reason || null,
      });
      setAssignments((current) => [assignment, ...current.map((item) => ({ ...item, is_active: false }))]);
      setComplaint((current) => current ? { ...current, status: "ASSIGNED", routing_queue: assignment.queue_name ?? current.routing_queue } : current);
      setStatus("ASSIGNED");
      setAssignmentForm({ investigator_id: "", queue_name: "", reason: "" });
      setSuccess("Case assignment updated successfully.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to assign case.").message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleAddNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!complaint || !noteText.trim()) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const note = await addNote(complaint.id, { note_text: noteText, is_internal: true });
      setNotes((current) => [note, ...current]);
      setNoteText("");
      setSuccess("Internal note added successfully.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to add note.").message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleDelete() {
    if (!complaint) return;
    const confirmed = window.confirm(`Delete complaint ${complaint.case_number}? This cannot be undone.`);
    if (!confirmed) return;
    setError(null);
    try {
      await deleteComplaint(complaint.id);
      navigate("/complaints", { replace: true });
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to delete complaint.").message);
    }
  }

  async function handleEvidenceUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!complaint || !selectedFile) return;
    setIsSaving(true);
    setError(null);
    setSuccess(null);
    try {
      const uploaded = await uploadEvidence(complaint.id, selectedFile);
      setEvidence((current) => [uploaded, ...current]);
      setSelectedFile(null);
      setFileInputKey((current) => current + 1);
      setSuccess("Evidence uploaded successfully.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to upload evidence.").message);
    } finally {
      setIsSaving(false);
    }
  }

  async function handleRunClassification() {
    if (!complaint) return;
    setIsAnalyzing(true);
    setError(null);
    setSuccess(null);
    try {
      const analysis = await analyzeComplaint(complaint.id);
      setComplaint((current) =>
        current
          ? {
              ...current,
              category: analysis.classification.category,
              subcategory: analysis.classification.subcategory,
              classification_confidence: analysis.classification.confidence,
              risk_score: analysis.risk.score,
              risk_level: analysis.risk.level,
              risk_factors: analysis.risk.factors,
            }
          : current,
      );
      setEntities(analysis.entities);
      const [refreshedSimilar, refreshedUrls] = await Promise.all([
        listSimilarCases(complaint.id, { refresh: true }),
        listUrlAnalysis(complaint.id, { refresh: true }),
      ]);
      setSimilarCases(refreshedSimilar);
      setUrlAnalysis(refreshedUrls.items);
      setUrlAnalysisDisclaimer(refreshedUrls.disclaimer);
      setAnalysisDisclaimer(analysis.disclaimer);
      setEntityDisclaimer(analysis.entity_disclaimer);
      setRiskDisclaimer(analysis.risk.disclaimer);
      setSuccess("AI classification, entity extraction, and risk scoring completed. Please review the results as assistance recommendations.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to run AI classification.").message);
    } finally {
      setIsAnalyzing(false);
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.target.files?.[0] ?? null);
  }

  if (isLoading) return <LoadingState message="Loading case details..." />;

  if (!complaint) {
    return (
      <div className="space-y-4">
        <Alert variant="error">{error ?? "Complaint not found."}</Alert>
        <Link to="/complaints">
          <Button variant="secondary">Back to complaints</Button>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 xl:flex-row xl:items-start">
        <div>
          <Link to="/complaints" className="text-sm font-semibold text-cyan-300 hover:text-cyan-200">
            ← Back to complaints
          </Link>
          <p className="mt-4 font-mono text-sm text-cyan-200">{complaint.case_number}</p>
          <h1 className="mt-2 text-3xl font-bold text-white">{complaint.title}</h1>
          <div className="mt-4 flex flex-wrap gap-2">
            <ComplaintStatusBadge status={complaint.status} />
            <ComplaintRiskBadge risk={complaint.risk_level} />
            <Badge tone="slate">Created {formatDateTime(complaint.created_at)}</Badge>
          </div>
        </div>
        {canDelete ? (
          <Button variant="danger" onClick={handleDelete}>
            Delete complaint
          </Button>
        ) : null}
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {success ? <Alert variant="success">{success}</Alert> : null}

      <div className="grid gap-6 xl:grid-cols-[1fr_380px]">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold text-white">Case information</h2>
            </CardHeader>
            <CardBody className="space-y-5">
              <p className="whitespace-pre-wrap leading-7 text-slate-300">{complaint.description}</p>
              <div className="grid gap-4 md:grid-cols-2">
                <Detail label="Incident date" value={formatDateTime(complaint.incident_date)} />
                <Detail label="Incident type" value={complaint.incident_type ?? "Not provided"} />
                <Detail label="Amount lost" value={formatCurrency(complaint.amount_lost)} />
                <Detail label="Contact info" value={complaint.contact_info ?? "Not provided"} />
                <Detail label="Phone" value={complaint.phone_number ?? "Not provided"} />
                <Detail label="Email" value={complaint.email ?? "Not provided"} />
                <Detail label="URL involved" value={complaint.url ?? "Not provided"} />
                <Detail label="UPI ID" value={complaint.upi_id ?? "Not provided"} />
                <Detail label="Transaction ID" value={complaint.transaction_id ?? "Not provided"} />
              </div>
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold text-white">AI analysis</h2>
            </CardHeader>
            <CardBody>
              <Alert variant="warning">
                {complaint.ai_disclaimer ??
                  "AI-generated classification is an investigative assistance recommendation only. It is not a legal conclusion and should be reviewed by authorized personnel."}
                {" "}Entity extraction, risk scoring, similarity, and local URL analysis are active. Summaries are scheduled for a later step.
              </Alert>
              {analysisDisclaimer ? <div className="mt-4"><Alert variant="info">{analysisDisclaimer}</Alert></div> : null}
              <div className="mt-5 flex justify-end">
                <Button variant="secondary" onClick={handleRunClassification} disabled={isAnalyzing}>
                  {isAnalyzing ? "Analyzing..." : "Run AI analysis"}
                </Button>
              </div>
              <div className="mt-5 grid gap-4 md:grid-cols-2">
                <Detail label="Classification" value={complaint.category ?? "Analysis pending"} />
                <Detail label="Subcategory" value={complaint.subcategory ?? "Analysis pending"} />
                <Detail
                  label="Confidence"
                  value={
                    complaint.classification_confidence == null
                      ? "Analysis pending"
                      : `${Math.round(complaint.classification_confidence * 100)}%`
                  }
                />
                <Detail
                  label="Risk score"
                  value={complaint.risk_score == null ? "Analysis pending" : String(complaint.risk_score)}
                />
                <Detail label="Risk level" value={complaint.risk_level ?? "Analysis pending"} />
                <Detail label="Routing queue" value={complaint.routing_queue ?? "Analysis pending"} />
                <Detail label="AI summary" value={complaint.ai_summary ?? "Analysis pending"} />
              </div>

              <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-950/50 p-4">
                <h3 className="font-semibold text-white">Risk factors</h3>
                <p className="mt-1 text-xs text-slate-500">
                  {riskDisclaimer ??
                    "Risk score is an explainable triage aid only and should be reviewed by authorized personnel."}
                </p>
                {complaint.risk_factors.length === 0 ? (
                  <p className="mt-4 text-sm text-slate-400">Risk scoring has not produced factors yet.</p>
                ) : (
                  <ul className="mt-4 space-y-2 text-sm text-slate-300">
                    {complaint.risk_factors.map((factor) => (
                      <li key={factor} className="flex gap-2">
                        <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" />
                        <span>{factor}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold text-white">URL analysis</h2>
            </CardHeader>
            <CardBody>
              <Alert variant="warning">
                {urlAnalysisDisclaimer ??
                  "URL analysis uses local defensive heuristics only. It does not visit, scan, exploit, or confirm malicious control of the URL."}
              </Alert>
              {urlAnalysis.length === 0 ? (
                <p className="mt-5 rounded-xl border border-dashed border-slate-700 p-4 text-sm text-slate-400">
                  No URLs have been detected for this complaint.
                </p>
              ) : (
                <div className="mt-5 space-y-3">
                  {urlAnalysis.map((item) => (
                    <div key={item.id} className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone={item.risk === "HIGH" || item.risk === "CRITICAL" ? "rose" : item.risk === "MEDIUM" ? "amber" : "green"}>{item.risk}</Badge>
                        <span className="text-xs text-slate-500">Score {item.score}/100 · {item.analyzer_version}</span>
                      </div>
                      <p className="mt-3 break-all font-mono text-sm text-cyan-100">{item.url}</p>
                      <ul className="mt-3 space-y-1 text-sm text-slate-300">
                        {item.indicators.map((indicator) => (
                          <li key={indicator} className="flex gap-2">
                            <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-300" />
                            <span>{indicator}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold text-white">Extracted entities</h2>
            </CardHeader>
            <CardBody>
              <Alert variant="info">
                {entityDisclaimer ??
                  "Extracted entities are AI/rule-assisted investigative indicators only and should be reviewed by authorized personnel."}
              </Alert>
              {entities.length === 0 ? (
                <p className="mt-5 rounded-xl border border-dashed border-slate-700 p-4 text-sm text-slate-400">
                  No entities extracted yet. Run AI analysis to refresh extracted indicators.
                </p>
              ) : (
                <div className="mt-5 grid gap-3 md:grid-cols-2">
                  {entities.map((entity) => (
                    <div key={entity.id} className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge tone="purple">{entity.type}</Badge>
                        {entity.confidence != null ? (
                          <span className="text-xs text-slate-500">
                            {Math.round(entity.confidence * 100)}% confidence
                          </span>
                        ) : null}
                      </div>
                      <p className="mt-3 break-words font-semibold text-white">{entity.value}</p>
                      {entity.normalized_value && entity.normalized_value !== entity.value ? (
                        <p className="mt-1 break-words text-xs text-slate-500">Normalized: {entity.normalized_value}</p>
                      ) : null}
                      <p className="mt-2 text-xs text-slate-500">Source: {entity.source}</p>
                    </div>
                  ))}
                </div>
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold text-white">Potentially Related Cases</h2>
            </CardHeader>
            <CardBody>
              <Alert variant="warning">
                {similarCases?.disclaimer ??
                  "Similar complaints are AI-detected potentially related cases only and do not confirm legal or criminal connection."}
              </Alert>
              <div className="mt-4 flex flex-wrap gap-2 text-xs text-slate-500">
                <span>Method: {similarCases?.method ?? "Not calculated"}</span>
                <span>·</span>
                <span>Threshold: {similarCases ? Math.round(similarCases.threshold * 100) : "--"}%</span>
                <span>·</span>
                <span>Model: {similarCases?.embedding_model ?? "Not calculated"}</span>
              </div>
              {!similarCases || similarCases.items.length === 0 ? (
                <p className="mt-5 rounded-xl border border-dashed border-slate-700 p-4 text-sm text-slate-400">
                  No potentially related cases are currently above the configured similarity threshold.
                </p>
              ) : (
                <div className="mt-5 space-y-3">
                  {similarCases.items.map((item) => (
                    <Link
                      key={item.complaint_id}
                      to={`/complaints/${item.complaint_id}`}
                      className="block rounded-xl border border-slate-800 bg-slate-950/50 p-4 transition hover:border-cyan-400/40 hover:bg-slate-900"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div>
                          <p className="font-mono text-sm text-cyan-200">{item.case_number}</p>
                          <p className="mt-1 font-semibold text-white">{item.title}</p>
                        </div>
                        <Badge tone="cyan">{item.similarity_percentage}% similar</Badge>
                      </div>
                      <p className="mt-3 text-xs text-amber-100">{item.relationship_label}</p>
                      {item.explanation ? <p className="mt-2 text-sm text-slate-400">{item.explanation}</p> : null}
                    </Link>
                  ))}
                </div>
              )}
            </CardBody>
          </Card>

          {canEditCitizenFields ? (
            <Card>
              <CardHeader>
                <h2 className="text-xl font-semibold text-white">Citizen edit</h2>
              </CardHeader>
              <CardBody>
                <form className="space-y-4" onSubmit={handleCitizenUpdate}>
                  <div>
                    <Label htmlFor="editTitle">Title</Label>
                    <Input
                      id="editTitle"
                      value={editTitle}
                      onChange={(event) => setEditTitle(event.target.value)}
                      minLength={5}
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="editDescription">Description</Label>
                    <Textarea
                      id="editDescription"
                      rows={5}
                      value={editDescription}
                      onChange={(event) => setEditDescription(event.target.value)}
                      minLength={20}
                      required
                    />
                  </div>
                  <Button type="submit" disabled={isSaving}>
                    {isSaving ? "Saving..." : "Save changes"}
                  </Button>
                </form>
              </CardBody>
            </Card>
          ) : null}
        </div>

        <aside className="space-y-6">
          {canUpdateStatus ? (
            <Card>
              <CardHeader>
                <h2 className="text-lg font-semibold text-white">Status action</h2>
              </CardHeader>
              <CardBody>
                <form className="space-y-4" onSubmit={handleStatusUpdate}>
                  <div>
                    <Label htmlFor="status">Case status</Label>
                    <Select id="status" value={status} onChange={(event) => setStatus(event.target.value)}>
                      {statusOptions.map((option) => (
                        <option key={option} value={option}>
                          {option.replace(/_/g, " ")}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="statusNote">Optional internal status note</Label>
                    <Textarea
                      id="statusNote"
                      rows={3}
                      value={statusNote}
                      onChange={(event) => setStatusNote(event.target.value)}
                      placeholder="Reason for status change"
                    />
                  </div>
                  <Button type="submit" disabled={isSaving} fullWidth>
                    {isSaving ? "Updating..." : "Update status"}
                  </Button>
                  <div className="grid grid-cols-2 gap-2">
                    <Button type="button" variant="secondary" disabled={isSaving} onClick={() => void handleQuickStatus("ESCALATED")}>Escalate</Button>
                    <Button type="button" variant="secondary" disabled={isSaving} onClick={() => void handleQuickStatus("RESOLVED")}>Mark resolved</Button>
                  </div>
                </form>
              </CardBody>
            </Card>
          ) : null}

          {isAdmin(user?.role) ? (
            <Card>
              <CardHeader>
                <h2 className="text-lg font-semibold text-white">Assign case</h2>
              </CardHeader>
              <CardBody>
                <form className="space-y-4" onSubmit={handleAssign}>
                  <div>
                    <Label htmlFor="investigator">Investigator</Label>
                    <Select
                      id="investigator"
                      value={assignmentForm.investigator_id}
                      onChange={(event) => setAssignmentForm({ ...assignmentForm, investigator_id: event.target.value })}
                    >
                      <option value="">Queue only / select investigator</option>
                      {investigators.map((investigator) => (
                        <option key={investigator.id} value={investigator.id}>{investigator.full_name} — {investigator.email}</option>
                      ))}
                    </Select>
                    {investigators.length === 0 ? <p className="mt-2 text-xs text-slate-500">No active investigator accounts found yet.</p> : null}
                  </div>
                  <div>
                    <Label htmlFor="queue">Queue name</Label>
                    <Input
                      id="queue"
                      value={assignmentForm.queue_name}
                      onChange={(event) => setAssignmentForm({ ...assignmentForm, queue_name: event.target.value })}
                      placeholder="Financial Fraud Investigation Queue"
                    />
                  </div>
                  <div>
                    <Label htmlFor="assignmentReason">Reason</Label>
                    <Textarea
                      id="assignmentReason"
                      rows={3}
                      value={assignmentForm.reason}
                      onChange={(event) => setAssignmentForm({ ...assignmentForm, reason: event.target.value })}
                      placeholder="Why this investigator or queue is appropriate"
                    />
                  </div>
                  <Button type="submit" disabled={isSaving || (!assignmentForm.investigator_id && !assignmentForm.queue_name)} fullWidth>
                    {isSaving ? "Assigning..." : "Assign / reassign"}
                  </Button>
                </form>
                <AssignmentHistory assignments={assignments} />
              </CardBody>
            </Card>
          ) : null}

          {canUpdateStatus ? (
            <Card>
              <CardHeader>
                <h2 className="text-lg font-semibold text-white">Internal notes</h2>
              </CardHeader>
              <CardBody>
                <form className="space-y-4" onSubmit={handleAddNote}>
                  <div>
                    <Label htmlFor="noteText">Add note</Label>
                    <Textarea
                      id="noteText"
                      rows={4}
                      value={noteText}
                      onChange={(event) => setNoteText(event.target.value)}
                      placeholder="Add an internal investigation note"
                    />
                  </div>
                  <Button type="submit" disabled={isSaving || !noteText.trim()} fullWidth>
                    {isSaving ? "Saving..." : "Add internal note"}
                  </Button>
                </form>
                <NoteList notes={notes} />
              </CardBody>
            </Card>
          ) : null}

          <Card>
            <CardHeader>
              <h2 className="text-lg font-semibold text-white">Evidence</h2>
            </CardHeader>
            <CardBody>
              <form className="space-y-4" onSubmit={handleEvidenceUpload}>
                <div>
                  <Label htmlFor="evidence">Upload JPG, PNG, PDF, or TXT</Label>
                  <Input
                    key={fileInputKey}
                    id="evidence"
                    type="file"
                    accept=".jpg,.jpeg,.png,.pdf,.txt"
                    onChange={handleFileChange}
                  />
                </div>
                <Button type="submit" disabled={!selectedFile || isSaving} fullWidth>
                  {isSaving ? "Uploading..." : "Upload evidence"}
                </Button>
              </form>

              <div className="mt-6 space-y-3">
                {evidence.length === 0 ? (
                  <p className="rounded-xl border border-dashed border-slate-700 p-4 text-sm text-slate-400">
                    No evidence uploaded for this complaint.
                  </p>
                ) : (
                  evidence.map((item) => (
                    <div key={item.id} className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
                      <p className="font-semibold text-white">{item.original_filename}</p>
                      <p className="mt-1 text-xs text-slate-400">
                        {item.content_type} · {formatFileSize(item.file_size_bytes)} · {formatDateTime(item.uploaded_at)}
                      </p>
                      <p className="mt-2 break-all font-mono text-xs text-slate-500">
                        SHA-256: {item.sha256_hash ?? "Not available"}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </CardBody>
          </Card>
        </aside>
      </div>
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
      <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{label}</p>
      <p className="mt-2 break-words text-sm text-slate-200">{value}</p>
    </div>
  );
}

function AssignmentHistory({ assignments }: { assignments: Assignment[] }) {
  return (
    <div className="mt-6 space-y-3">
      <h3 className="text-sm font-semibold text-white">Assignment history</h3>
      {assignments.length === 0 ? (
        <p className="rounded-xl border border-dashed border-slate-700 p-4 text-sm text-slate-400">
          No assignment history yet.
        </p>
      ) : (
        assignments.map((assignment) => (
          <div key={assignment.id} className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={assignment.is_active ? "green" : "slate"}>{assignment.is_active ? "Active" : "Inactive"}</Badge>
              {assignment.queue_name ? <Badge tone="cyan">{assignment.queue_name}</Badge> : null}
            </div>
            <p className="mt-3 text-sm font-semibold text-white">
              {assignment.investigator_name ?? "Queue assignment"}
            </p>
            {assignment.investigator_email ? <p className="text-xs text-slate-400">{assignment.investigator_email}</p> : null}
            {assignment.reason ? <p className="mt-2 text-sm text-slate-300">{assignment.reason}</p> : null}
            <p className="mt-2 text-xs text-slate-500">Assigned {formatDateTime(assignment.assigned_at)}</p>
          </div>
        ))
      )}
    </div>
  );
}

function NoteList({ notes }: { notes: InvestigatorNote[] }) {
  return (
    <div className="mt-6 space-y-3">
      <h3 className="text-sm font-semibold text-white">Notes</h3>
      {notes.length === 0 ? (
        <p className="rounded-xl border border-dashed border-slate-700 p-4 text-sm text-slate-400">
          No internal notes have been added.
        </p>
      ) : (
        notes.map((note) => (
          <div key={note.id} className="rounded-xl border border-slate-800 bg-slate-950/50 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold text-white">{note.author_name}</p>
              <Badge tone="purple">{note.author_role}</Badge>
            </div>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-300">{note.note_text}</p>
            <p className="mt-2 text-xs text-slate-500">{formatDateTime(note.created_at)}</p>
          </div>
        ))
      )}
    </div>
  );
}
