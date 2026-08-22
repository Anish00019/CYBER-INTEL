"""Intelligence graph construction service."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.complaint import Complaint
from app.models.entity import Entity
from app.models.user import User
from app.schemas.graph import GraphEdge, GraphNode, IntelligenceGraphResponse
from app.services.complaint_service import list_complaints

GRAPH_ENTITY_TYPES = {"PHONE_NUMBER", "EMAIL", "URL", "UPI_ID", "TRANSACTION_ID"}


def build_intelligence_graph(
    db: Session,
    *,
    current_user: User,
    complaint_id: UUID | None = None,
    limit: int = 100,
) -> IntelligenceGraphResponse:
    """Build a visual relationship graph from visible complaints and entities."""

    complaints, _ = list_complaints(db, current_user=current_user, limit=limit, offset=0)
    if complaint_id is not None:
        allowed_ids = {complaint.id for complaint in complaints}
        if complaint_id not in allowed_ids:
            complaints = []
        else:
            seed_complaint = next(complaint for complaint in complaints if complaint.id == complaint_id)
            seed_entities = _entities_for_complaints(db, [seed_complaint.id])
            seed_values = {
                entity.normalized_value
                for entity in seed_entities
                if entity.entity_type in GRAPH_ENTITY_TYPES and entity.normalized_value
            }
            if seed_values:
                related_entity_rows = db.scalars(
                    select(Entity).where(
                        Entity.entity_type.in_(GRAPH_ENTITY_TYPES),
                        Entity.normalized_value.in_(seed_values),
                    )
                ).all()
                related_ids = {entity.complaint_id for entity in related_entity_rows}
                complaints = [complaint for complaint in complaints if complaint.id in related_ids]
            else:
                complaints = [seed_complaint]

    complaint_ids = [complaint.id for complaint in complaints]
    entities = _entities_for_complaints(db, complaint_ids) if complaint_ids else []

    nodes: dict[str, GraphNode] = {}
    edges: dict[str, GraphEdge] = {}

    for complaint in complaints:
        node_id = f"complaint:{complaint.id}"
        nodes[node_id] = GraphNode(
            id=node_id,
            label=complaint.case_number,
            type="COMPLAINT",
            metadata={
                "title": complaint.title,
                "status": complaint.status,
                "category": complaint.category,
                "risk_level": complaint.risk_level,
            },
        )

    for entity in entities:
        if entity.entity_type not in GRAPH_ENTITY_TYPES:
            continue
        normalized = entity.normalized_value or entity.value
        entity_node_id = f"entity:{entity.entity_type}:{normalized}"
        nodes.setdefault(
            entity_node_id,
            GraphNode(
                id=entity_node_id,
                label=entity.value,
                type=entity.entity_type,
                metadata={"normalized_value": normalized},
            ),
        )
        complaint_node_id = f"complaint:{entity.complaint_id}"
        edge_id = f"edge:{complaint_node_id}:{entity_node_id}"
        edges[edge_id] = GraphEdge(
            id=edge_id,
            source=complaint_node_id,
            target=entity_node_id,
            label=f"contains {entity.entity_type}",
        )

    return IntelligenceGraphResponse(nodes=list(nodes.values()), edges=list(edges.values()))


def _entities_for_complaints(db: Session, complaint_ids: list[UUID]) -> list[Entity]:
    if not complaint_ids:
        return []
    return list(
        db.scalars(
            select(Entity).where(
                Entity.complaint_id.in_(complaint_ids),
                Entity.entity_type.in_(GRAPH_ENTITY_TYPES),
            )
        ).all()
    )
