"""Pydantic schemas for extracted entities."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class EntityResponse(BaseModel):
    """Extracted entity response.

    The field name `type` is used in the API to match SIH demo expectations,
    while the SQLAlchemy column is named `entity_type`.
    """

    id: UUID
    complaint_id: UUID
    type: str
    value: str
    normalized_value: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    source: str
    start_char: int | None = None
    end_char: int | None = None
    created_at: datetime


class EntityListResponse(BaseModel):
    """List of extracted entities for a complaint."""

    entities: list[EntityResponse]
    disclaimer: str
