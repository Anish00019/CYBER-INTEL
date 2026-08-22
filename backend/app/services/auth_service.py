"""Authentication service functions."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.permissions import RoleName, get_permissions_for_role, normalize_role_name
from app.core.security import get_password_hash, verify_password
from app.models.role import Role
from app.models.user import User
from app.schemas.user import UserPublic


class DuplicateEmailError(Exception):
    """Raised when attempting to register an already-used email address."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid."""


class InactiveUserError(Exception):
    """Raised when an inactive user attempts to authenticate."""


def get_user_by_email(db: Session, email: str) -> User | None:
    """Return a user by normalized email, including role."""

    normalized_email = email.strip().lower()
    return db.scalar(
        select(User).options(selectinload(User.role)).where(User.email == normalized_email)
    )


def get_user_by_id(db: Session, user_id: UUID) -> User | None:
    """Return a user by ID, including role."""

    return db.scalar(select(User).options(selectinload(User.role)).where(User.id == user_id))


def get_or_create_role(db: Session, role_name: RoleName) -> Role:
    """Return a built-in role, creating missing CITIZEN reference data if needed.

    Public registration uses only CITIZEN. Full reference-data seeding remains
    available through scripts/seed_reference_data.py.
    """

    normalized_role = normalize_role_name(role_name.value)
    role = db.scalar(select(Role).where(Role.name == normalized_role))
    if role:
        return role

    role = Role(name=normalized_role, description="Auto-created role for secure registration.")
    db.add(role)
    db.flush()
    return role


def create_citizen_user(
    db: Session,
    *,
    full_name: str,
    email: str,
    password: str,
    phone_number: str | None = None,
) -> User:
    """Create a new self-registered CITIZEN user.

    Passwords are never stored in plaintext.
    """

    normalized_email = email.strip().lower()
    if get_user_by_email(db, normalized_email):
        raise DuplicateEmailError("An account with this email already exists.")

    citizen_role = get_or_create_role(db, RoleName.CITIZEN)
    user = User(
        full_name=full_name,
        email=normalized_email,
        phone_number=phone_number,
        password_hash=get_password_hash(password),
        role=citizen_role,
        is_active=True,
    )
    db.add(user)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise DuplicateEmailError("An account with this email already exists.") from exc

    return user


def authenticate_user(db: Session, *, email: str, password: str) -> User:
    """Authenticate a user by email/password and update login timestamp."""

    user = get_user_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError("Invalid email or password.")
    if not user.is_active:
        raise InactiveUserError("This user account is inactive.")

    user.last_login_at = datetime.now(timezone.utc)
    db.add(user)
    return user


def to_user_public(user: User) -> UserPublic:
    """Convert a User ORM instance into a safe API response model."""

    role_name = user.role.name if user.role else "UNKNOWN"
    return UserPublic(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone_number=user.phone_number,
        role=role_name,
        permissions=get_permissions_for_role(role_name),
        is_active=user.is_active,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )
