import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { listComplaints } from "../api/complaints";
import { parseApiError } from "../api/client";
import { useAuth } from "../auth/AuthProvider";
import { ComplaintTable } from "../components/complaints/ComplaintTable";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Card, CardBody } from "../components/ui/Card";
import { Input, Label, Select } from "../components/ui/Input";
import { LoadingState } from "../components/ui/LoadingState";
import type { Complaint } from "../types/complaint";
import { isCitizen } from "../utils/roles";

export function ComplaintsPage() {
  const { user } = useAuth();
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  async function loadComplaints(nextQuery = query, nextStatus = status) {
    setIsLoading(true);
    setError(null);
    try {
      const response = await listComplaints({
        q: nextQuery.trim().length >= 2 ? nextQuery.trim() : undefined,
        status: nextStatus || undefined,
        limit: 50,
      });
      setComplaints(response.items);
      setTotal(response.total);
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to load complaints.").message);
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadComplaints("", "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void loadComplaints();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Complaints</p>
          <h1 className="mt-2 text-3xl font-bold text-white">Complaint records</h1>
          <p className="mt-1 text-slate-400">Showing {total} complaint(s) visible to your role.</p>
        </div>
        {isCitizen(user?.role) ? <Link to="/complaints/new"><Button>Submit new complaint</Button></Link> : null}
      </div>

      <Card>
        <CardBody>
          <form className="grid gap-4 lg:grid-cols-[1fr_220px_auto] lg:items-end" onSubmit={handleSearch}>
            <div>
              <Label htmlFor="q">Search case number, title, or description</Label>
              <Input id="q" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="fake bank, CYB-..." />
            </div>
            <div>
              <Label htmlFor="status">Status</Label>
              <Select id="status" value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="">All statuses</option>
                <option value="NEW">New</option>
                <option value="UNDER_REVIEW">Under review</option>
                <option value="ASSIGNED">Assigned</option>
                <option value="IN_PROGRESS">In progress</option>
                <option value="ESCALATED">Escalated</option>
                <option value="RESOLVED">Resolved</option>
                <option value="CLOSED">Closed</option>
              </Select>
            </div>
            <Button type="submit" disabled={isLoading}>Apply filters</Button>
          </form>
        </CardBody>
      </Card>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {isLoading ? <LoadingState message="Loading complaints..." /> : <ComplaintTable complaints={complaints} />}
    </div>
  );
}
