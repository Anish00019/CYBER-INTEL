"""Password hashing and JWT helpers."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

UNSAFE_JWT_PLACEHOLDERS = {
    "replace-with-a-long-random-local-secret",
    "change-me",
    "changeme",
    "secret",
}


class TokenDecodeError(Exception):
    """Raised when a JWT cannot be decoded or validated."""


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored password hash."""

    return pwd_context.verify(plain_password, password_hash)


def get_password_hash(password: str) -> str:
    """Hash a plaintext password using bcrypt via passlib."""

    return pwd_context.hash(password)


def _get_jwt_secret() -> str:
    """Return a configured JWT secret or fail closed for unsafe/missing values."""

    settings = get_settings()
    secret = settings.jwt_secret_key.get_secret_value() if settings.jwt_secret_key else ""
    if not secret or secret in UNSAFE_JWT_PLACEHOLDERS or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY is not safely configured. "
            "Generate a long local secret and set it in your private .env file."
        )
    return secret


def create_access_token(
    subject: str | UUID,
    role: str,
    expires_delta: timedelta | None = None,
) -> tuple[str, datetime]:
    """Create a signed JWT access token with an expiration timestamp."""

    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": expires_at,
    }
    token = jwt.encode(payload, _get_jwt_secret(), algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""

    settings = get_settings()
    try:
        payload = jwt.decode(token, _get_jwt_secret(), algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise TokenDecodeError("Invalid or expired access token.") from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise TokenDecodeError("Invalid access token payload.")

    return payload
