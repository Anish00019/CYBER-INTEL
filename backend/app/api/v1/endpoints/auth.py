"""Authentication endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, LogoutResponse, RegisterRequest, RegisterResponse, TokenResponse
from app.schemas.user import UserPublic
from app.services.audit_service import AuditAction, record_audit_log
from app.services.auth_service import (
    DuplicateEmailError,
    InactiveUserError,
    InvalidCredentialsError,
    authenticate_user,
    create_citizen_user,
    to_user_public,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def _issue_login_token(*, email: str, password: str, request: Request, db: Session) -> TokenResponse:
    """Authenticate credentials, audit the login, and return a token response."""

    try:
        user = authenticate_user(db, email=email, password=password)
        token, expires_at = create_access_token(subject=user.id, role=user.role.name)
        record_audit_log(
            db,
            action=AuditAction.USER_LOGIN,
            user_id=user.id,
            request=request,
            metadata={"role": user.role.name},
        )
        db.commit()
        db.refresh(user)
    except InvalidCredentialsError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    except InactiveUserError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "INACTIVE_USER", "message": "This user account is inactive."},
        )
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "AUTH_CONFIGURATION_ERROR", "message": str(exc)},
        )

    return TokenResponse(
        access_token=token,
        expires_at=expires_at,
        user=to_user_public(user),
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> RegisterResponse:
    """Register a new CITIZEN account.

    Public registration cannot create investigator or admin accounts.
    """

    try:
        user = create_citizen_user(
            db,
            full_name=payload.full_name,
            email=str(payload.email),
            password=payload.password,
            phone_number=payload.phone_number,
        )
        record_audit_log(
            db,
            action=AuditAction.USER_REGISTERED,
            user_id=user.id,
            request=request,
            metadata={"role": "CITIZEN"},
        )
        db.commit()
        db.refresh(user)
    except DuplicateEmailError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "EMAIL_ALREADY_REGISTERED", "message": "An account with this email already exists."},
        )

    return RegisterResponse(message="Citizen account registered successfully.", user=to_user_public(user))


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a user with JSON credentials and issue a JWT access token."""

    return _issue_login_token(email=str(payload.email), password=payload.password, request=request, db=db)


@router.post("/token", response_model=TokenResponse)
def oauth_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    """OAuth2-compatible password-token endpoint for Swagger UI authorization.

    The JSON `/auth/login` endpoint is the primary frontend login API. This
    form endpoint exists so FastAPI's built-in API docs can obtain Bearer tokens
    using the standard OAuth2 password flow fields.
    """

    return _issue_login_token(email=form_data.username, password=form_data.password, request=request, db=db)


@router.get("/me", response_model=UserPublic)
def read_current_user(current_user: User = Depends(get_current_active_user)) -> UserPublic:
    """Return the authenticated user's profile and role permissions."""

    return to_user_public(current_user)


@router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    """Record logout for a stateless JWT session.

    Clients must discard the access token locally. The token itself naturally
    expires at its `exp` timestamp.
    """

    record_audit_log(
        db,
        action=AuditAction.USER_LOGOUT,
        user_id=current_user.id,
        request=request,
        metadata={"role": current_user.role.name if current_user.role else None},
    )
    db.commit()
    return LogoutResponse(message="Logged out successfully. Please discard the access token on the client.")
