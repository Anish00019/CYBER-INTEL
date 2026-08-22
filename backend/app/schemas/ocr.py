"""Pydantic schemas for optional OCR processing."""

from uuid import UUID

from pydantic import BaseModel


class OCRResponse(BaseModel):
    """OCR processing response."""

    evidence_id: UUID
    complaint_id: UUID
    status: str
    extracted_text: str | None = None
    message: str
    engine: str
    analysis_refreshed: bool
