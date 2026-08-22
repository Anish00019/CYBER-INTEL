import { useEffect, useState } from "react";

import { listAuditLogs } from "../api/audit";
import { parseApiError } from "../api/client";
import { Alert } from "../components/ui/Alert";
import { Card, CardBody, CardHeader } from "../components/ui/Card";
import { LoadingState } from "../components/ui/LoadingState";
import type { AuditLog } from "../types/audit";
import { formatDateTime } from "../utils/format";

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const response = await listAuditLogs({ limit: 100 });
        if (active) {
          setLogs(response.items);
          setTotal(response.total);
        }
      } catch (apiError) {
        if (active) setError(parseApiError(apiError, "Unable to load audit logs.").message);
      } finally {
        if (active) setIsLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, []);

  if (isLoading) return <LoadingState message="Loading audit logs..." />;

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Audit logs</p>
        <h1 className="mt-2 text-3xl font-bold text-white">Administrative audit trail</h1>
        <p className="mt-1 text-slate-400">Showing {total} recorded action(s).</p>
      </div>
      {error ? <Alert variant="error">{error}</Alert> : null}
      <Card>
        <CardHeader><h2 className="text-xl font-semibold text-white">Recent activity</h2></CardHeader>
        <CardBody>
          {logs.length === 0 ? (
            <p className="rounded-xl border border-dashed border-slate-700 p-6 text-center text-slate-400">No audit logs found.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-800 text-sm">
                <thead className="text-left text-xs uppercase tracking-wider text-slate-500">
                  <tr><th className="px-3 py-2">Time</th><th className="px-3 py-2">Action</th><th className="px-3 py-2">User</th><th className="px-3 py-2">Case</th><th className="px-3 py-2">Metadata</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {logs.map((log) => (
                    <tr key={log.id}>
                      <td className="whitespace-nowrap px-3 py-3 text-slate-300">{formatDateTime(log.created_at)}</td>
                      <td className="whitespace-nowrap px-3 py-3 font-semibold text-cyan-200">{log.action}</td>
                      <td className="px-3 py-3 font-mono text-xs text-slate-400">{log.user_id ?? "system"}</td>
                      <td className="px-3 py-3 font-mono text-xs text-slate-400">{log.complaint_id ?? "-"}</td>
                      <td className="max-w-md px-3 py-3"><pre className="whitespace-pre-wrap text-xs text-slate-400">{JSON.stringify(log.metadata, null, 2)}</pre></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
