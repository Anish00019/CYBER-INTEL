"""FastAPI dependency helpers for authentication and RBAC."""

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.permissions import normalize_role_name
from app.core.security import TokenDecodeError, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.services.auth_service import get_user_by_id

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def _credentials_exception() -> HTTPException:
    """Return a generic authentication error without leaking internals."""

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "INVALID_TOKEN", "message": "Could not validate authentication credentials."},
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the current user from a Bearer JWT."""

    try:
        payload = decode_access_token(token)
        user_id = UUID(str(payload.get("sub")))
    except (TokenDecodeError, ValueError, TypeError):
        raise _credentials_exception()

    user = get_user_by_id(db, user_id)
    if user is None:
        raise _credentials_exception()

    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the current user account is active."""

    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "INACTIVE_USER", "message": "This user account is inactive."},
        )
    return current_user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Create a dependency that allows only specific roles.

    Example:
        current_user: User = Depends(require_roles("ADMIN"))
    """

    normalized_allowed = {normalize_role_name(role) for role in allowed_roles}

    def dependency(current_user: User = Depends(get_current_active_user)) -> User:
        user_role = normalize_role_name(current_user.role.name if current_user.role else "")
        if user_role not in normalized_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "INSUFFICIENT_ROLE",
                    "message": "You do not have permission to access this resource.",
                },
            )
        return current_user

    return dependency
