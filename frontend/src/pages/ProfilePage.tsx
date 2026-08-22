import { useState } from "react";

import { parseApiError } from "../api/client";
import { useAuth } from "../auth/AuthProvider";
import { Alert } from "../components/ui/Alert";
import { Button } from "../components/ui/Button";
import { Card, CardBody, CardHeader } from "../components/ui/Card";
import { formatDateTime } from "../utils/format";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isRefreshing, setIsRefreshing] = useState(false);

  async function handleRefresh() {
    setError(null);
    setSuccess(null);
    setIsRefreshing(true);
    try {
      await refreshUser();
      setSuccess("Profile refreshed from backend.");
    } catch (apiError) {
      setError(parseApiError(apiError, "Unable to refresh profile.").message);
    } finally {
      setIsRefreshing(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Profile</p>
        <h1 className="mt-2 text-3xl font-bold text-white">Account and permissions</h1>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {success ? <Alert variant="success">{success}</Alert> : null}

      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold text-white">Authenticated user</h2>
        </CardHeader>
        <CardBody className="space-y-4">
          <ProfileRow label="Name" value={user?.full_name ?? "Unknown"} />
          <ProfileRow label="Email" value={user?.email ?? "Unknown"} />
          <ProfileRow label="Phone" value={user?.phone_number ?? "Not provided"} />
          <ProfileRow label="Role" value={user?.role ?? "Unknown"} />
          <ProfileRow label="Account active" value={user?.is_active ? "Yes" : "No"} />
          <ProfileRow label="Created" value={formatDateTime(user?.created_at)} />
          <ProfileRow label="Last login" value={formatDateTime(user?.last_login_at)} />
          <Button variant="secondary" onClick={handleRefresh} disabled={isRefreshing}>
            {isRefreshing ? "Refreshing..." : "Refresh from backend"}
          </Button>
        </CardBody>
      </Card>

      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold text-white">Role permissions</h2>
        </CardHeader>
        <CardBody>
          <div className="grid gap-3 md:grid-cols-2">
            {(user?.permissions ?? []).map((permission) => (
              <div key={permission} className="rounded-xl border border-slate-800 bg-slate-950/60 px-4 py-3 font-mono text-sm text-cyan-100">
                {permission}
              </div>
            ))}
          </div>
        </CardBody>
      </Card>
    </div>
  );
}

function ProfileRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="grid gap-1 border-b border-slate-800 pb-3 sm:grid-cols-[180px_1fr]">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="text-sm font-medium text-slate-100">{value}</p>
    </div>
  );
}
