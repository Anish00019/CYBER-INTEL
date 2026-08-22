import { FormEvent, ReactNode, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { getAnalyticsOverview } from "../api/analytics";
import { parseApiError } from "../api/client";
import { listComplaints } from "../api/complaints";
import { useAuth } from "../auth/AuthProvider";
import { ComplaintTable } from "../components/complaints/ComplaintTable";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardBody, CardHeader } from "../components/ui/Card";
import { Input, Label, Select } from "../components/ui/Input";
import { LoadingState } from "../components/ui/LoadingState";
import type { AnalyticsFilters, AnalyticsOverview, DistributionPoint } from "../types/analytics";
import type { Complaint } from "../types/complaint";
import { formatDateTime } from "../utils/format";
import { isCitizen } from "../utils/roles";

const CATEGORY_OPTIONS = [
  "Phishing",
  "Financial Fraud",
  "Identity Theft",
  "Account Takeover",
  "Cyberstalking",
  "Online Harassment",
  "Malware",
  "Social Engineering",
  "Fake Website",
  "Data Theft",
  "Unknown / Needs Manual Review",
];

const RISK_COLORS: Record<string, string> = {
  LOW: "#10b981",
  MEDIUM: "#a855f7",
  HIGH: "#f59e0b",
  CRITICAL: "#ef4444",
  "Not Scored": "#64748b",
};

const CHART_COLORS = ["#22d3ee", "#a855f7", "#f59e0b", "#10b981", "#ef4444", "#38bdf8"];

const initialFilters = {
  status: "",
  category: "",
  risk_level: "",
  assigned_investigator_id: "",
  date_from: "",
  date_to: "",
};

export function DashboardPage() {
  const { user } = useAuth();
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [complaints, setComplaints] = useState<Complaint[]>([]);
  const [filters, setFilters] = useState(initialFilters);
  const [appliedFilters, setAppliedFilters] = useState(initialFilters);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const requestFilters = useMemo(() => toApiFilters(appliedFilters), [appliedFilters]);

  useEffect(() => {
    let active = true;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const [overviewResponse, complaintsResponse] = await Promise.all([
          getAnalyticsOverview(requestFilters),
          listComplaints({ ...requestFilters, limit: 8 }),
        ]);
        if (active) {
          setOverview(overviewResponse);
          setComplaints(complaintsResponse.items);
        }
      } catch (apiError) {
        if (active) setError(parseApiError(apiError, "Unable to load dashboard analytics.").message);
      } finally {
        if (active) setIsLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [requestFilters]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAppliedFilters(filters);
  }

  function resetFilters() {
    setFilters(initialFilters);
    setAppliedFilters(initialFilters);
  }

  if (isLoading && !overview) return <LoadingState message="Loading intelligence dashboard..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Dashboard</p>
          <h1 className="mt-2 text-3xl font-bold text-white">Cybercrime intelligence overview</h1>
          <p className="mt-1 text-slate-400">
            Role: {user?.role}. Metrics are calculated from complaints visible to your account.
          </p>
        </div>
        {isCitizen(user?.role) ? (
          <Link to="/complaints/new"><Button>Submit complaint</Button></Link>
        ) : null}
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {overview ? <Alert variant="info">{overview.disclaimer}</Alert> : null}

      <DashboardFilters filters={filters} setFilters={setFilters} onSubmit={handleSubmit} onReset={resetFilters} />

      {overview ? (
        <>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-6">
            <MetricCard label="Total complaints" value={overview.total_complaints} />
            <MetricCard label="New" value={overview.new_complaints} />
            <MetricCard label="Pending" value={overview.pending_cases} />
            <MetricCard label="High risk" value={overview.high_risk_cases} tone="amber" />
            <MetricCard label="Critical" value={overview.critical_cases} tone="rose" />
            <MetricCard label="Resolved" value={overview.resolved_cases} tone="green" />
          </div>

          <div className="grid gap-6 xl:grid-cols-2">
            <ChartCard title="Crime category distribution" empty={overview.category_distribution.length === 0}>
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={overview.category_distribution} margin={{ left: 8, right: 8, top: 16, bottom: 80 }}>
                  <CartesianGrid stroke="#1f2937" vertical={false} />
                  <XAxis dataKey="name" stroke="#94a3b8" angle={-35} textAnchor="end" interval={0} height={90} tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} stroke="#94a3b8" />
                  <Tooltip contentStyle={{ background: "#020617", border: "1px solid #1f2937", borderRadius: 12 }} />
                  <Bar dataKey="count" fill="#22d3ee" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Risk distribution" empty={overview.risk_distribution.length === 0}>
              <ResponsiveContainer width="100%" height={320}>
                <PieChart>
                  <Pie data={overview.risk_distribution} dataKey="count" nameKey="name" outerRadius={105} label>
                    {overview.risk_distribution.map((entry, index) => (
                      <Cell key={entry.name} fill={RISK_COLORS[entry.name] ?? CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ background: "#020617", border: "1px solid #1f2937", borderRadius: 12 }} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.3fr_0.7fr]">
            <ChartCard title="Complaint trends" empty={overview.complaint_trends.length === 0}>
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={overview.complaint_trends} margin={{ left: 8, right: 16, top: 16, bottom: 24 }}>
                  <CartesianGrid stroke="#1f2937" vertical={false} />
                  <XAxis dataKey="date" stroke="#94a3b8" />
                  <YAxis allowDecimals={false} stroke="#94a3b8" />
                  <Tooltip contentStyle={{ background: "#020617", border: "1px solid #1f2937", borderRadius: 12 }} />
                  <Line type="monotone" dataKey="count" stroke="#22d3ee" strokeWidth={3} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Status distribution" empty={overview.status_distribution.length === 0}>
              <StatusList items={overview.status_distribution} />
            </ChartCard>
          </div>

          <Card>
            <CardHeader>
              <h2 className="text-xl font-semibold text-white">Related-case clusters</h2>
              <p className="mt-1 text-sm text-slate-400">
                AI-detected potential relationship clusters from stored similarity results. Not confirmed associations.
              </p>
            </CardHeader>
            <CardBody>
              {overview.related_case_clusters.length === 0 ? (
                <EmptyChart message="No related-case clusters are currently available for this filter set." />
              ) : (
                <div className="grid gap-4 lg:grid-cols-2">
                  {overview.related_case_clusters.map((cluster) => (
                    <Link
                      key={cluster.complaint_id}
                      to={`/complaints/${cluster.complaint_id}`}
                      className="rounded-2xl border border-slate-800 bg-slate-950/60 p-5 transition hover:border-cyan-400/40 hover:bg-slate-900"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <p className="font-mono text-sm text-cyan-200">{cluster.case_number}</p>
                          <p className="mt-1 font-semibold text-white">{cluster.title}</p>
                        </div>
                        <Badge tone="cyan">{cluster.related_count} related</Badge>
                      </div>
                      <p className="mt-4 text-xs text-amber-100">{cluster.relationship_label}</p>
                      <p className="mt-2 text-sm text-slate-400">
                        Avg similarity {Math.round(cluster.average_similarity * 100)}% · Max similarity {Math.round(cluster.max_similarity * 100)}%
                      </p>
                    </Link>
                  ))}
                </div>
              )}
            </CardBody>
          </Card>
        </>
      ) : null}

      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold text-white">Recent complaints</h2>
          <p className="mt-1 text-sm text-slate-400">Most recent cases matching the current filter set.</p>
        </CardHeader>
        <CardBody>
          <ComplaintTable complaints={complaints} emptyMessage="No complaints are visible for the current filters." />
        </CardBody>
      </Card>

      {overview ? <p className="text-xs text-slate-500">Generated at {formatDateTime(overview.generated_at_utc)}</p> : null}
    </div>
  );
}

function toApiFilters(filters: typeof initialFilters): AnalyticsFilters {
  return {
    status: filters.status || undefined,
    category: filters.category || undefined,
    risk_level: filters.risk_level || undefined,
    assigned_investigator_id: filters.assigned_investigator_id || undefined,
    date_from: filters.date_from ? `${filters.date_from}T00:00:00Z` : undefined,
    date_to: filters.date_to ? `${filters.date_to}T23:59:59Z` : undefined,
  };
}

function DashboardFilters({
  filters,
  setFilters,
  onSubmit,
  onReset,
}: {
  filters: typeof initialFilters;
  setFilters: (filters: typeof initialFilters) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onReset: () => void;
}) {
  return (
    <Card>
      <CardBody>
        <form className="grid gap-4 lg:grid-cols-3 xl:grid-cols-6 xl:items-end" onSubmit={onSubmit}>
          <div>
            <Label htmlFor="date_from">Date from</Label>
            <Input id="date_from" type="date" value={filters.date_from} onChange={(event) => setFilters({ ...filters, date_from: event.target.value })} />
          </div>
          <div>
            <Label htmlFor="date_to">Date to</Label>
            <Input id="date_to" type="date" value={filters.date_to} onChange={(event) => setFilters({ ...filters, date_to: event.target.value })} />
          </div>
          <div>
            <Label htmlFor="category">Category</Label>
            <Select id="category" value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })}>
              <option value="">All categories</option>
              {CATEGORY_OPTIONS.map((category) => <option key={category} value={category}>{category}</option>)}
            </Select>
          </div>
          <div>
            <Label htmlFor="risk_level">Risk</Label>
            <Select id="risk_level" value={filters.risk_level} onChange={(event) => setFilters({ ...filters, risk_level: event.target.value })}>
              <option value="">All risks</option>
              <option value="LOW">Low</option>
              <option value="MEDIUM">Medium</option>
              <option value="HIGH">High</option>
              <option value="CRITICAL">Critical</option>
            </Select>
          </div>
          <div>
            <Label htmlFor="status">Status</Label>
            <Select id="status" value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })}>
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
          <div className="flex gap-2">
            <Button type="submit" className="flex-1">Apply</Button>
            <Button type="button" variant="secondary" onClick={onReset}>Reset</Button>
          </div>
          <div className="xl:col-span-6">
            <Label htmlFor="assigned_investigator_id">Assigned investigator ID filter</Label>
            <Input
              id="assigned_investigator_id"
              placeholder="Optional UUID; useful for admin analytics once assignments exist"
              value={filters.assigned_investigator_id}
              onChange={(event) => setFilters({ ...filters, assigned_investigator_id: event.target.value })}
            />
          </div>
        </form>
      </CardBody>
    </Card>
  );
}

function MetricCard({ label, value, tone = "cyan" }: { label: string; value: number; tone?: "cyan" | "green" | "amber" | "rose" }) {
  const tones = {
    cyan: "text-cyan-300",
    green: "text-emerald-300",
    amber: "text-amber-300",
    rose: "text-rose-300",
  };
  return (
    <Card>
      <CardBody>
        <p className="text-sm text-slate-400">{label}</p>
        <p className={`mt-2 text-3xl font-bold ${tones[tone]}`}>{value}</p>
      </CardBody>
    </Card>
  );
}

function ChartCard({ title, empty, children }: { title: string; empty: boolean; children: ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <h2 className="text-xl font-semibold text-white">{title}</h2>
      </CardHeader>
      <CardBody>{empty ? <EmptyChart message="No data available for the selected filters." /> : children}</CardBody>
    </Card>
  );
}

function EmptyChart({ message }: { message: string }) {
  return (
    <div className="flex min-h-[220px] items-center justify-center rounded-2xl border border-dashed border-slate-700 text-center text-sm text-slate-400">
      {message}
    </div>
  );
}

function StatusList({ items }: { items: DistributionPoint[] }) {
  const total = items.reduce((sum, item) => sum + item.count, 0) || 1;
  return (
    <div className="space-y-4">
      {items.map((item, index) => (
        <div key={item.name}>
          <div className="flex justify-between text-sm">
            <span className="font-medium text-slate-200">{item.name.replace(/_/g, " ")}</span>
            <span className="text-slate-400">{item.count}</span>
          </div>
          <div className="mt-2 h-2 rounded-full bg-slate-800">
            <div
              className="h-2 rounded-full"
              style={{ width: `${(item.count / total) * 100}%`, background: CHART_COLORS[index % CHART_COLORS.length] }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
