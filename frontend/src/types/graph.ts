export interface GraphNode {
  id: string;
  label: string;
  type: string;
  metadata: Record<string, string | number | null | undefined>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  label: string;
  relationship_label: string;
}

export interface IntelligenceGraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  disclaimer: string;
}
