"""User lookup endpoints needed by case-management workflows."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserPublic
from app.services.auth_service import to_user_public
from app.services.case_management_service import get_active_investigators

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/investigators", response_model=list[UserPublic])
def list_investigators(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> list[UserPublic]:
    """List active investigators for admin assignment workflows."""

    return [to_user_public(user) for user in get_active_investigators(db)]
