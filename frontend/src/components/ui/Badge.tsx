import { ReactNode } from "react";

interface BadgeProps {
  children: ReactNode;
  tone?: "cyan" | "green" | "amber" | "rose" | "slate" | "purple";
}

const tones = {
  cyan: "border-cyan-400/30 bg-cyan-400/10 text-cyan-200",
  green: "border-emerald-400/30 bg-emerald-400/10 text-emerald-200",
  amber: "border-amber-400/30 bg-amber-400/10 text-amber-200",
  rose: "border-rose-400/30 bg-rose-400/10 text-rose-200",
  slate: "border-slate-700 bg-slate-800 text-slate-300",
  purple: "border-purple-400/30 bg-purple-400/10 text-purple-200",
};

export function Badge({ children, tone = "slate" }: BadgeProps) {
  return <span className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-semibold ${tones[tone]}`}>{children}</span>;
}

export function statusTone(status?: string): BadgeProps["tone"] {
  switch (String(status ?? "").toUpperCase()) {
    case "NEW":
      return "cyan";
    case "RESOLVED":
    case "CLOSED":
      return "green";
    case "ESCALATED":
      return "rose";
    case "IN_PROGRESS":
    case "UNDER_REVIEW":
    case "ASSIGNED":
      return "amber";
    default:
      return "slate";
  }
}

export function riskTone(risk?: string | null): BadgeProps["tone"] {
  switch (String(risk ?? "").toUpperCase()) {
    case "CRITICAL":
      return "rose";
    case "HIGH":
      return "amber";
    case "MEDIUM":
      return "purple";
    case "LOW":
      return "green";
    default:
      return "slate";
  }
}
