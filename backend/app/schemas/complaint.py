"""Pydantic schemas for complaint creation and management."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

AI_CLASSIFICATION_DISCLAIMER = (
    "AI-generated classification is an investigative assistance recommendation only. "
    "It is not a legal conclusion and should be reviewed by authorized personnel."
)

COMPLAINT_STATUS_VALUES = {
    "NEW",
    "UNDER_REVIEW",
    "ASSIGNED",
    "IN_PROGRESS",
    "ESCALATED",
    "RESOLVED",
    "CLOSED",
}


def _normalize_optional_text(value: str | None) -> str | None:
    """Trim optional strings and convert empty text to None."""

    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_datetime_to_utc(value: datetime | None) -> datetime | None:
    """Normalize optional datetimes to UTC.

    If a client sends a naive datetime, the API treats it as UTC to keep storage
    consistent and predictable.
    """

    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class ComplaintBase(BaseModel):
    """Shared complaint input fields."""

    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=20, max_length=10_000)
    incident_date: datetime | None = None
    incident_type: str | None = Field(default=None, max_length=100)
    amount_lost: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    contact_info: str | None = Field(default=None, max_length=1_000)
    phone_number: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    url: str | None = Field(default=None, max_length=2_000)
    upi_id: str | None = Field(default=None, max_length=128)
    transaction_id: str | None = Field(default=None, max_length=128)

    @field_validator("title", "description")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        """Trim required text fields."""

        normalized = value.strip()
        if not normalized:
            raise ValueError("This field cannot be empty.")
        return normalized

    @field_validator("incident_type", "contact_info", "phone_number", "url", "upi_id", "transaction_id")
    @classmethod
    def normalize_optional_text_fields(cls, value: str | None) -> str | None:
        """Trim optional text fields."""

        return _normalize_optional_text(value)

    @field_validator("email")
    @classmethod
    def normalize_optional_email(cls, value: str | None) -> str | None:
        """Normalize optional email fields."""

        if value is None:
            return None
        return value.strip().lower()

    @field_validator("incident_date")
    @classmethod
    def normalize_incident_date(cls, value: datetime | None) -> datetime | None:
        """Store incident datetimes in UTC."""

        return _normalize_datetime_to_utc(value)


class ComplaintCreate(ComplaintBase):
    """Complaint creation request.

    AI analysis fields are intentionally not accepted from clients. They will be
    produced by dedicated AI services in later steps.
    """


class ComplaintUpdate(BaseModel):
    """Partial complaint update request."""

    title: str | None = Field(default=None, min_length=5, max_length=200)
    description: str | None = Field(default=None, min_length=20, max_length=10_000)
    incident_date: datetime | None = None
    incident_type: str | None = Field(default=None, max_length=100)
    amount_lost: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    contact_info: str | None = Field(default=None, max_length=1_000)
    phone_number: str | None = Field(default=None, max_length=32)
    email: EmailStr | None = None
    url: str | None = Field(default=None, max_length=2_000)
    upi_id: str | None = Field(default=None, max_length=128)
    transaction_id: str | None = Field(default=None, max_length=128)
    status: str | None = Field(default=None, max_length=32)

    @field_validator("title", "description")
    @classmethod
    def normalize_required_when_present(cls, value: str | None) -> str | None:
        """Trim update text fields when present."""

        return _normalize_optional_text(value)

    @field_validator("incident_type", "contact_info", "phone_number", "url", "upi_id", "transaction_id")
    @classmethod
    def normalize_optional_text_fields(cls, value: str | None) -> str | None:
        """Trim optional text fields."""

        return _normalize_optional_text(value)

    @field_validator("email")
    @classmethod
    def normalize_optional_email(cls, value: str | None) -> str | None:
        """Normalize optional email fields."""

        if value is None:
            return None
        return value.strip().lower()

    @field_validator("incident_date")
    @classmethod
    def normalize_incident_date(cls, value: datetime | None) -> datetime | None:
        """Store incident datetimes in UTC."""

        return _normalize_datetime_to_utc(value)

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        """Validate status when supplied."""

        if value is None:
            return None
        normalized = value.strip().upper()
        if normalized not in COMPLAINT_STATUS_VALUES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(COMPLAINT_STATUS_VALUES))}.")
        return normalized


class ComplaintResponse(BaseModel):
    """Complaint API response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    case_number: str
    citizen_id: UUID
    title: str
    description: str
    incident_date: datetime | None = None
    incident_type: str | None = None
    amount_lost: Decimal | None = None
    contact_info: str | None = None
    phone_number: str | None = None
    email: EmailStr | None = None
    url: str | None = None
    upi_id: str | None = None
    transaction_id: str | None = None
    status: str
    category: str | None = None
    subcategory: str | None = None
    classification_confidence: float | None = None
    risk_score: int | None = None
    risk_level: str | None = None
    risk_factors: list[str] = Field(default_factory=list)
    routing_queue: str | None = None
    ai_summary: str | None = None
    ai_disclaimer: str = AI_CLASSIFICATION_DISCLAIMER
    created_at: datetime
    updated_at: datetime


class ComplaintListResponse(BaseModel):
    """Paginated complaint list response."""

    items: list[ComplaintResponse]
    total: int
    limit: int
    offset: int
