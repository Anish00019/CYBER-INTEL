"""Pydantic schemas for AI-assisted analysis responses."""

from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.entity import EntityResponse
from app.schemas.risk import RiskResponse


class ClassificationOutput(BaseModel):
    """Complaint classification output returned by the API."""

    category: str
    subcategory: str
    confidence: float = Field(ge=0, le=1)
    is_confident: bool
    model_name: str
    threshold: float = Field(ge=0, le=1)


class ComplaintAnalysisResponse(BaseModel):
    """Response for complaint AI analysis endpoints.

    Step 8 includes classification, named entity extraction, and transparent risk
    scoring. Later steps add URL analysis, semantic similarity, and summaries
    behind the same defensive disclaimer approach.
    """

    complaint_id: UUID
    case_number: str
    classification: ClassificationOutput
    entities: list[EntityResponse]
    risk: RiskResponse
    disclaimer: str
    entity_disclaimer: str
