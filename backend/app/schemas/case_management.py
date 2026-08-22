"""Pydantic schemas for case assignment, status changes, and notes."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CASE_STATUS_VALUES = {
    "NEW",
    "UNDER_REVIEW",
    "ASSIGNED",
    "IN_PROGRESS",
    "ESCALATED",
    "RESOLVED",
    "CLOSED",
}


class AssignmentRequest(BaseModel):
    """Assign or reassign a complaint to an investigator and/or queue."""

    investigator_id: UUID | None = None
    queue_name: str | None = Field(default=None, max_length=120)
    reason: str | None = Field(default=None, max_length=1000)

    @field_validator("queue_name", "reason")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def require_target(self) -> "AssignmentRequest":
        if self.investigator_id is None and self.queue_name is None:
            raise ValueError("Either investigator_id or queue_name must be provided.")
        return self


class AssignmentResponse(BaseModel):
    """Case assignment response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    complaint_id: UUID
    case_number: str
    investigator_id: UUID | None = None
    investigator_name: str | None = None
    investigator_email: str | None = None
    assigned_by_id: UUID | None = None
    assigned_by_name: str | None = None
    queue_name: str | None = None
    reason: str | None = None
    is_active: bool
    assigned_at: datetime
    unassigned_at: datetime | None = None


class AssignmentListResponse(BaseModel):
    """Assignment history response."""

    items: list[AssignmentResponse]


class NoteCreateRequest(BaseModel):
    """Investigator/admin internal note request."""

    note_text: str = Field(min_length=1, max_length=5000)
    is_internal: bool = True

    @field_validator("note_text")
    @classmethod
    def normalize_note_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Note text cannot be empty.")
        return normalized


class NoteResponse(BaseModel):
    """Investigator note response."""

    id: UUID
    complaint_id: UUID
    author_id: UUID
    author_name: str
    author_role: str
    note_text: str
    is_internal: bool
    created_at: datetime
    updated_at: datetime


class NoteListResponse(BaseModel):
    """Investigator note list response."""

    items: list[NoteResponse]


class StatusChangeRequest(BaseModel):
    """Dedicated case status action request."""

    status: str = Field(max_length=32)
    note_text: str | None = Field(default=None, max_length=5000)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.strip().upper()
        if normalized not in CASE_STATUS_VALUES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(CASE_STATUS_VALUES))}.")
        return normalized

    @field_validator("note_text")
    @classmethod
    def normalize_optional_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None
