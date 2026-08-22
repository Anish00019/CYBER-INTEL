"""Pydantic schemas for authentication requests and responses."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.user import UserPublic


class RegisterRequest(BaseModel):
    """Citizen registration request.

    Public self-registration always creates a CITIZEN account. INVESTIGATOR and
    ADMIN account management will be implemented through admin-only user APIs in
    later steps.
    """

    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        """Trim and validate a display name."""

        normalized = " ".join(value.strip().split())
        if len(normalized) < 2:
            raise ValueError("Full name must contain at least two characters.")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Store emails in lowercase to support consistent uniqueness checks."""

        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        """Require a basic local-development password policy."""

        if not any(character.isalpha() for character in value):
            raise ValueError("Password must contain at least one letter.")
        if not any(character.isdigit() for character in value):
            raise ValueError("Password must contain at least one number.")
        return value

    @field_validator("phone_number")
    @classmethod
    def normalize_phone_number(cls, value: str | None) -> str | None:
        """Normalize optional phone number text without assuming country format."""

        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class LoginRequest(BaseModel):
    """JSON login request."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Normalize email for authentication lookup."""

        return value.strip().lower()


class TokenResponse(BaseModel):
    """JWT access token response."""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserPublic


class RegisterResponse(BaseModel):
    """Registration response."""

    message: str
    user: UserPublic


class LogoutResponse(BaseModel):
    """Logout response for stateless JWT clients."""

    message: str
