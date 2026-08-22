import { Badge, riskTone, statusTone } from "../ui/Badge";

export function ComplaintStatusBadge({ status }: { status: string }) {
  return <Badge tone={statusTone(status)}>{status.replace(/_/g, " ")}</Badge>;
}

export function ComplaintRiskBadge({ risk }: { risk?: string | null }) {
  return <Badge tone={riskTone(risk)}>{risk ?? "Analysis pending"}</Badge>;
}
