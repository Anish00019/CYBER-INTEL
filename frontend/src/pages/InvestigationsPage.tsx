import { useEffect, useState } from "react";

import { listComplaints } from "../api/complaints";
import { parseApiError } from "../api/client";
import { useAuth } from "../auth/AuthProvider";
import { ComplaintTable } from "../components/complaints/ComplaintTable";
import { Alert } from "../components/ui/Alert";
import { Card, CardBody } from "../components/ui/Card";
import { LoadingState } from "../components/ui/LoadingState";
import type { Complaint } from "../types/complaint";
import { isAdmin } from "../utils/roles";

export function InvestigationsPage() {
  const { user } = useAuth();
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const response = await listComplaints({ limit: 100 });
        if (active) {
          setComplaints(response.items);
          setTotal(response.total);
        }
      } catch (apiError) {
        if (active) setError(parseApiError(apiError, "Unable to load investigation queue.").message);
      } finally {
        if (active) setIsLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Investigations</p>
        <h1 className="mt-2 text-3xl font-bold text-white">
          {isAdmin(user?.role) ? "All complaints" : "Assigned complaints"}
        </h1>
        <p className="mt-1 text-slate-400">
          This page uses the live role-scoped complaint API. Assignment/reassignment actions will be added in Step 11.
        </p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}

      <Card>
        <CardBody>
          <p className="mb-4 text-sm text-slate-400">Visible investigation records: {total}</p>
          {isLoading ? (
            <LoadingState message="Loading investigations..." />
          ) : (
            <ComplaintTable complaints={complaints} emptyMessage="No assigned investigations are visible yet." />
          )}
        </CardBody>
      </Card>
    </div>
  );
}
