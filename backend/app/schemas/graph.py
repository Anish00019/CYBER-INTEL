"""Pydantic schemas for cybercrime intelligence graph."""

from pydantic import BaseModel

GRAPH_DISCLAIMER = (
    "Graph relationships are AI/rule-detected potential relationships only. "
    "They do not confirm criminal association and require authorized human review."
)
RELATIONSHIP_LABEL = "AI-detected potential relationship"


class GraphNode(BaseModel):
    """Graph node."""

    id: str
    label: str
    type: str
    metadata: dict[str, str | int | float | None] = {}


class GraphEdge(BaseModel):
    """Graph edge."""

    id: str
    source: str
    target: str
    label: str
    relationship_label: str = RELATIONSHIP_LABEL


class IntelligenceGraphResponse(BaseModel):
    """Graph response."""

    nodes: list[GraphNode]
    edges: list[GraphEdge]
    disclaimer: str = GRAPH_DISCLAIMER
