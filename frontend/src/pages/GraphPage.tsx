import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { parseApiError } from "../api/client";
import { getIntelligenceGraph } from "../api/graph";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";
import { Card, CardBody, CardHeader } from "../components/ui/Card";
import { LoadingState } from "../components/ui/LoadingState";
import type { GraphEdge, GraphNode, IntelligenceGraphResponse } from "../types/graph";

interface PositionedNode extends GraphNode {
  x: number;
  y: number;
}

const NODE_COLORS: Record<string, string> = {
  COMPLAINT: "#22d3ee",
  PHONE_NUMBER: "#10b981",
  EMAIL: "#a855f7",
  URL: "#f59e0b",
  UPI_ID: "#38bdf8",
  TRANSACTION_ID: "#ef4444",
};

export function GraphPage() {
  const [graph, setGraph] = useState<IntelligenceGraphResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    let active = true;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const response = await getIntelligenceGraph({ limit: 120 });
        if (active) setGraph(response);
      } catch (apiError) {
        if (active) setError(parseApiError(apiError, "Unable to load intelligence graph.").message);
      } finally {
        if (active) setIsLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, []);

  const positionedNodes = useMemo(() => positionNodes(graph?.nodes ?? []), [graph]);
  const nodeMap = useMemo(() => new Map(positionedNodes.map((node) => [node.id, node])), [positionedNodes]);

  if (isLoading) return <LoadingState message="Loading intelligence graph..." />;

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-cyan-300">Intelligence graph</p>
        <h1 className="mt-2 text-3xl font-bold text-white">Potential relationship graph</h1>
        <p className="mt-1 text-slate-400">Complaints connected to extracted indicators such as phones, emails, URLs, UPI IDs, and transaction IDs.</p>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {graph ? <Alert variant="warning">{graph.disclaimer}</Alert> : null}

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-semibold text-white">Graph view</h2>
            <div className="flex flex-wrap gap-2">
              {Object.keys(NODE_COLORS).map((type) => <Badge key={type} tone="slate">{type}</Badge>)}
            </div>
          </div>
        </CardHeader>
        <CardBody>
          {!graph || graph.nodes.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-700 p-8 text-center text-slate-400">
              No graph relationships are available yet. Submit complaints with extracted indicators to populate the graph.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-2xl border border-slate-800 bg-slate-950">
              <svg width="1100" height="680" role="img" aria-label="CYBER-INTEL relationship graph">
                {graph.edges.map((edge) => <GraphLine key={edge.id} edge={edge} nodeMap={nodeMap} />)}
                {positionedNodes.map((node) => <GraphNodeView key={node.id} node={node} />)}
              </svg>
            </div>
          )}
        </CardBody>
      </Card>

      <Card>
        <CardHeader><h2 className="text-xl font-semibold text-white">Graph data</h2></CardHeader>
        <CardBody>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {(graph?.nodes ?? []).filter((node) => node.type === "COMPLAINT").map((node) => (
              <Link key={node.id} to={`/complaints/${node.id.replace("complaint:", "")}`} className="rounded-xl border border-slate-800 bg-slate-950/50 p-4 hover:border-cyan-400/40">
                <p className="font-mono text-sm text-cyan-200">{node.label}</p>
                <p className="mt-2 text-sm text-slate-300">{String(node.metadata.title ?? "Untitled complaint")}</p>
              </Link>
            ))}
          </div>
        </CardBody>
      </Card>
    </div>
  );
}

function positionNodes(nodes: GraphNode[]): PositionedNode[] {
  const complaints = nodes.filter((node) => node.type === "COMPLAINT");
  const indicators = nodes.filter((node) => node.type !== "COMPLAINT");
  const positioned: PositionedNode[] = [];

  complaints.forEach((node, index) => {
    const y = 90 + index * Math.max(70, Math.min(120, 520 / Math.max(complaints.length, 1)));
    positioned.push({ ...node, x: 240, y: Math.min(620, y) });
  });

  indicators.forEach((node, index) => {
    const angle = (index / Math.max(indicators.length, 1)) * Math.PI * 2;
    positioned.push({ ...node, x: 720 + Math.cos(angle) * 260, y: 340 + Math.sin(angle) * 260 });
  });

  return positioned;
}

function GraphLine({ edge, nodeMap }: { edge: GraphEdge; nodeMap: Map<string, PositionedNode> }) {
  const source = nodeMap.get(edge.source);
  const target = nodeMap.get(edge.target);
  if (!source || !target) return null;
  const midX = (source.x + target.x) / 2;
  const midY = (source.y + target.y) / 2;
  return (
    <g>
      <line x1={source.x} y1={source.y} x2={target.x} y2={target.y} stroke="#334155" strokeWidth="1.5" />
      <text x={midX} y={midY} fill="#94a3b8" fontSize="10" textAnchor="middle">{edge.relationship_label}</text>
    </g>
  );
}

function GraphNodeView({ node }: { node: PositionedNode }) {
  const color = NODE_COLORS[node.type] ?? "#64748b";
  const isComplaint = node.type === "COMPLAINT";
  return (
    <g>
      <circle cx={node.x} cy={node.y} r={isComplaint ? 28 : 22} fill={color} opacity="0.92" />
      <text x={node.x} y={node.y + (isComplaint ? 44 : 36)} fill="#e2e8f0" fontSize="11" textAnchor="middle">
        {truncate(node.label, 24)}
      </text>
      <text x={node.x} y={node.y + (isComplaint ? 58 : 50)} fill="#94a3b8" fontSize="9" textAnchor="middle">
        {node.type}
      </text>
    </g>
  );
}

function truncate(value: string, length: number): string {
  return value.length > length ? `${value.slice(0, length - 1)}…` : value;
}
