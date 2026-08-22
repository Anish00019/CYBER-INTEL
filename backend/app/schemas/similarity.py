"""Pydantic schemas for potentially related complaints."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

SIMILARITY_DISCLAIMER = (
    "Similar complaints are AI-detected potentially related cases only. "
    "Similarity does not confirm that cases are legally or criminally connected."
)
RELATIONSHIP_LABEL = "AI-detected potential relationship"


class SimilarCaseResponse(BaseModel):
    """Potentially related complaint response."""

    complaint_id: UUID
    case_number: str
    title: str
    status: str
    category: str | None = None
    risk_level: str | None = None
    similarity_score: float = Field(ge=0, le=1)
    similarity_percentage: int = Field(ge=0, le=100)
    explanation: str | None = None
    relationship_label: str = RELATIONSHIP_LABEL
    created_at: datetime


class SimilarCasesResponse(BaseModel):
    """List response for potentially related cases."""

    label: str = "Potentially Related Cases"
    threshold: float = Field(ge=0, le=1)
    method: str
    embedding_model: str
    items: list[SimilarCaseResponse]
    disclaimer: str = SIMILARITY_DISCLAIMER
