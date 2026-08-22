"""Pydantic schemas for user responses."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class UserPublic(BaseModel):
    """Safe user profile returned by authentication endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    phone_number: str | None = None
    role: str
    permissions: list[str]
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None
