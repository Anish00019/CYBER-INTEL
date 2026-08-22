import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";

import { createComplaint } from "../api/complaints";
import { parseApiError } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Card, CardBody, CardHeader } from "../components/ui/Card";
import { Input, Label, Textarea } from "../components/ui/Input";
import type { ComplaintCreatePayload } from "../types/complaint";

const initialForm: Required<Record<keyof ComplaintCreatePayload, string>> = {
  title: "",
  description: "",
  incident_date: "",
  incident_type: "",
  amount_lost: "",
  contact_info: "",
  phone_number: "",
  email: "",
  url: "",
  upi_id: "",
  transaction_id: "",
};

export function NewComplaintPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  function updateField(field: keyof typeof initialForm, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    const payload: ComplaintCreatePayload = {
      title: form.title,
      description: form.description,
      incident_date: form.incident_date || null,
      incident_type: form.incident_type || null,
      amount_lost: form.amount_lost || null,
      contact_info: form.contact_info || null,
      phone_number: form.phone_number || null,
      email: form.email || null,
      url: form.url || null,
      upi_id: form.upi_id || null,
      transaction_id: form.transaction_id || null,
    };

    try {
      const complaint = await createComplaint(payload);
      navigate(`/complaints/${complaint.id}`, { replace: true });
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to submit complaint. Please check the highlighted fields.").message);
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Citizen complaint intake</p>
        <h1 className="mt-2 text-3xl font-bold text-white">Submit a cybercrime complaint</h1>
        <p className="mt-1 text-slate-400">Provide factual information. AI classification, entity extraction, risk scoring, and similarity checks run after submission.</p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}

      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold text-white">Complaint details</h2>
        </CardHeader>
        <CardBody>
          <form className="space-y-6" onSubmit={handleSubmit}>
            <div className="grid gap-5 lg:grid-cols-2">
              <div className="lg:col-span-2">
                <Label htmlFor="title">Complaint title</Label>
                <Input id="title" required minLength={5} maxLength={200} value={form.title} onChange={(event) => updateField("title", event.target.value)} />
              </div>
              <div className="lg:col-span-2">
                <Label htmlFor="description">Description</Label>
                <Textarea id="description" required minLength={20} rows={7} value={form.description} onChange={(event) => updateField("description", event.target.value)} placeholder="Describe what happened, how contact was made, and any suspicious links or identifiers." />
              </div>
              <div>
                <Label htmlFor="incident_date">Incident date</Label>
                <Input id="incident_date" type="datetime-local" value={form.incident_date} onChange={(event) => updateField("incident_date", event.target.value)} />
              </div>
              <div>
                <Label htmlFor="incident_type">Incident type</Label>
                <Input id="incident_type" value={form.incident_type} onChange={(event) => updateField("incident_type", event.target.value)} placeholder="Phishing, financial fraud, harassment..." />
              </div>
              <div>
                <Label htmlFor="amount_lost">Amount lost</Label>
                <Input id="amount_lost" type="number" min="0" step="0.01" value={form.amount_lost} onChange={(event) => updateField("amount_lost", event.target.value)} />
              </div>
              <div>
                <Label htmlFor="phone_number">Phone number</Label>
                <Input id="phone_number" value={form.phone_number} onChange={(event) => updateField("phone_number", event.target.value)} />
              </div>
              <div>
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" value={form.email} onChange={(event) => updateField("email", event.target.value)} />
              </div>
              <div>
                <Label htmlFor="url">URL involved</Label>
                <Input id="url" type="url" value={form.url} onChange={(event) => updateField("url", event.target.value)} />
              </div>
              <div>
                <Label htmlFor="upi_id">Optional UPI ID</Label>
                <Input id="upi_id" value={form.upi_id} onChange={(event) => updateField("upi_id", event.target.value)} />
              </div>
              <div>
                <Label htmlFor="transaction_id">Optional transaction ID</Label>
                <Input id="transaction_id" value={form.transaction_id} onChange={(event) => updateField("transaction_id", event.target.value)} />
              </div>
              <div className="lg:col-span-2">
                <Label htmlFor="contact_info">Contact information / preferred contact notes</Label>
                <Textarea id="contact_info" rows={3} value={form.contact_info} onChange={(event) => updateField("contact_info", event.target.value)} />
              </div>
            </div>

            <Alert variant="info">
              Evidence can be uploaded after the complaint is created. Allowed evidence files are JPG, PNG, PDF, and TXT.
            </Alert>

            <div className="flex justify-end">
              <Button type="submit" disabled={isSubmitting}>{isSubmitting ? "Submitting..." : "Submit complaint"}</Button>
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
