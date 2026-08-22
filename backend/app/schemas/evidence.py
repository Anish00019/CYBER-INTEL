"""Pydantic schemas for evidence metadata responses."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EvidenceResponse(BaseModel):
    """Safe evidence metadata response.

    Storage paths and internal filenames are intentionally omitted so uploaded
    evidence is not exposed publicly.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    complaint_id: UUID
    uploaded_by_id: UUID
    original_filename: str
    content_type: str
    file_size_bytes: int
    sha256_hash: str | None = None
    ocr_status: str
    uploaded_at: datetime


class EvidenceListResponse(BaseModel):
    """Evidence list response."""

    items: list[EvidenceResponse]
