"""Cybercrime intelligence graph endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user, require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.graph import IntelligenceGraphResponse
from app.services.graph_service import build_intelligence_graph

router = APIRouter(prefix="/graph", tags=["intelligence-graph"])


@router.get("/intelligence", response_model=IntelligenceGraphResponse)
def intelligence_graph(
    complaint_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=300),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> IntelligenceGraphResponse:
    """Return graph nodes/edges for complaints visible to the current user."""

    return build_intelligence_graph(db, current_user=current_user, complaint_id=complaint_id, limit=limit)
