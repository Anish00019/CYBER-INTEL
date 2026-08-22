import { Link } from "react-router-dom";

import type { Complaint } from "../../types/complaint";
import { formatCurrency, formatDateTime } from "../../utils/format";
import { ComplaintRiskBadge, ComplaintStatusBadge } from "./ComplaintStatusBadge";

interface ComplaintTableProps {
  complaints: Complaint[];
  emptyMessage?: string;
}

export function ComplaintTable({ complaints, emptyMessage = "No complaints found." }: ComplaintTableProps) {
  if (complaints.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-700 bg-slate-900/40 p-8 text-center text-slate-400">
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-800 text-sm">
          <thead className="bg-slate-900/90 text-left text-xs uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-4 py-3">Case</th>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Risk</th>
              <th className="px-4 py-3">Amount</th>
              <th className="px-4 py-3">Created</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800 bg-slate-950/40">
            {complaints.map((complaint) => (
              <tr key={complaint.id} className="hover:bg-slate-900/70">
                <td className="whitespace-nowrap px-4 py-4 font-mono text-cyan-200">
                  <Link to={`/complaints/${complaint.id}`} className="hover:underline">
                    {complaint.case_number}
                  </Link>
                </td>
                <td className="max-w-sm px-4 py-4">
                  <Link to={`/complaints/${complaint.id}`} className="font-semibold text-white hover:text-cyan-200">
                    {complaint.title}
                  </Link>
                  <p className="mt-1 line-clamp-1 text-xs text-slate-400">{complaint.description}</p>
                </td>
                <td className="px-4 py-4"><ComplaintStatusBadge status={complaint.status} /></td>
                <td className="px-4 py-4"><ComplaintRiskBadge risk={complaint.risk_level} /></td>
                <td className="whitespace-nowrap px-4 py-4 text-slate-300">{formatCurrency(complaint.amount_lost)}</td>
                <td className="whitespace-nowrap px-4 py-4 text-slate-400">{formatDateTime(complaint.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
