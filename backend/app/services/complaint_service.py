"""Complaint creation, retrieval, authorization, and management services."""

from datetime import datetime, timezone
from typing import Any
from uuid import UUID
import secrets

from sqlalchemy import Select, and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.permissions import RoleName, normalize_role_name
from app.models.case_assignment import CaseAssignment
from app.models.complaint import Complaint
from app.models.user import User
from app.schemas.complaint import ComplaintCreate, ComplaintUpdate

CITIZEN_EDITABLE_STATUSES = {"NEW"}
INVESTIGATOR_STATUS_VALUES = {"UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "ESCALATED", "RESOLVED", "CLOSED"}


class ComplaintNotFoundError(Exception):
    """Raised when a complaint cannot be found."""


class ComplaintAccessError(Exception):
    """Raised when a user is not authorized for a complaint action."""


class ComplaintUpdateError(Exception):
    """Raised when a complaint update is not allowed."""


def user_role_name(user: User) -> str:
    """Return the normalized role name for a user."""

    return normalize_role_name(user.role.name if user.role else "")


def _generate_case_number(db: Session) -> str:
    """Generate a unique readable case number for a new complaint."""

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    for _ in range(10):
        suffix = secrets.randbelow(9000) + 1000
        case_number = f"CYB-{today}-{suffix}"
        exists_case = db.scalar(select(Complaint.id).where(Complaint.case_number == case_number))
        if exists_case is None:
            return case_number
    raise RuntimeError("Unable to generate a unique case number. Please retry.")


def create_complaint(db: Session, *, current_user: User, payload: ComplaintCreate) -> Complaint:
    """Create a complaint for a citizen user."""

    if user_role_name(current_user) != RoleName.CITIZEN.value:
        raise ComplaintAccessError("Only citizens can submit complaints through this endpoint.")

    complaint = Complaint(
        case_number=_generate_case_number(db),
        citizen_id=current_user.id,
        title=payload.title,
        description=payload.description,
        incident_date=payload.incident_date,
        incident_type=payload.incident_type,
        amount_lost=payload.amount_lost,
        contact_info=payload.contact_info,
        phone_number=payload.phone_number,
        email=str(payload.email) if payload.email else None,
        url=payload.url,
        upi_id=payload.upi_id,
        transaction_id=payload.transaction_id,
        status="NEW",
        risk_factors=[],
        extra_metadata={},
    )
    db.add(complaint)
    db.flush()
    return complaint


def get_complaint_by_id(db: Session, complaint_id: UUID) -> Complaint:
    """Return a complaint by ID or raise not found."""

    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise ComplaintNotFoundError("Complaint not found.")
    return complaint


def is_investigator_assigned(db: Session, *, complaint_id: UUID, investigator_id: UUID) -> bool:
    """Return whether an investigator currently has an active assignment."""

    return db.scalar(
        select(
            exists().where(
                and_(
                    CaseAssignment.complaint_id == complaint_id,
                    CaseAssignment.investigator_id == investigator_id,
                    CaseAssignment.is_active.is_(True),
                )
            )
        )
    )


def can_read_complaint(db: Session, *, complaint: Complaint, current_user: User) -> bool:
    """Return whether a user can read a complaint."""

    role_name = user_role_name(current_user)
    if role_name == RoleName.ADMIN.value:
        return True
    if role_name == RoleName.CITIZEN.value:
        return complaint.citizen_id == current_user.id
    if role_name == RoleName.INVESTIGATOR.value:
        return is_investigator_assigned(db, complaint_id=complaint.id, investigator_id=current_user.id)
    return False


def ensure_can_read_complaint(db: Session, *, complaint: Complaint, current_user: User) -> None:
    """Raise if a user cannot read a complaint."""

    if not can_read_complaint(db, complaint=complaint, current_user=current_user):
        raise ComplaintAccessError("You do not have access to this complaint.")


def get_authorized_complaint(db: Session, *, complaint_id: UUID, current_user: User) -> Complaint:
    """Return a complaint if the user is authorized to read it."""

    complaint = get_complaint_by_id(db, complaint_id)
    ensure_can_read_complaint(db, complaint=complaint, current_user=current_user)
    return complaint


def _apply_role_scope(query: Select[tuple[Complaint]], *, current_user: User) -> Select[tuple[Complaint]]:
    """Apply role-based list visibility to a complaint query."""

    role_name = user_role_name(current_user)
    if role_name == RoleName.ADMIN.value:
        return query
    if role_name == RoleName.CITIZEN.value:
        return query.where(Complaint.citizen_id == current_user.id)
    if role_name == RoleName.INVESTIGATOR.value:
        assigned_exists = exists().where(
            and_(
                CaseAssignment.complaint_id == Complaint.id,
                CaseAssignment.investigator_id == current_user.id,
                CaseAssignment.is_active.is_(True),
            )
        )
        return query.where(assigned_exists)
    return query.where(False)


def list_complaints(
    db: Session,
    *,
    current_user: User,
    status: str | None = None,
    category: str | None = None,
    risk_level: str | None = None,
    q: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 25,
    offset: int = 0,
) -> tuple[list[Complaint], int]:
    """List complaints visible to the current user with basic filters."""

    query = _apply_role_scope(select(Complaint), current_user=current_user)

    if status:
        query = query.where(Complaint.status == status.strip().upper())
    if category:
        query = query.where(Complaint.category == category.strip())
    if risk_level:
        query = query.where(Complaint.risk_level == risk_level.strip().upper())
    if q:
        pattern = f"%{q.strip()}%"
        query = query.where(
            or_(
                Complaint.title.ilike(pattern),
                Complaint.description.ilike(pattern),
                Complaint.case_number.ilike(pattern),
            )
        )
    if date_from:
        query = query.where(Complaint.created_at >= date_from)
    if date_to:
        query = query.where(Complaint.created_at <= date_to)
    if assigned_investigator_id:
        query = query.where(
            exists().where(
                and_(
                    CaseAssignment.complaint_id == Complaint.id,
                    CaseAssignment.investigator_id == assigned_investigator_id,
                    CaseAssignment.is_active.is_(True),
                )
            )
        )

    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    items = db.scalars(query.order_by(Complaint.created_at.desc()).offset(offset).limit(limit)).all()
    return list(items), total


def update_complaint(
    db: Session,
    *,
    complaint: Complaint,
    current_user: User,
    payload: ComplaintUpdate,
) -> Complaint:
    """Update a complaint according to role-specific rules."""

    role_name = user_role_name(current_user)
    updates: dict[str, Any] = payload.model_dump(exclude_unset=True)

    if not updates:
        return complaint

    status_update = updates.pop("status", None)

    if role_name == RoleName.CITIZEN.value:
        if complaint.citizen_id != current_user.id:
            raise ComplaintAccessError("You do not have access to this complaint.")
        if complaint.status not in CITIZEN_EDITABLE_STATUSES:
            raise ComplaintUpdateError("Citizen edits are allowed only while a complaint is NEW.")
        if status_update is not None and status_update != complaint.status:
            raise ComplaintUpdateError("Citizens cannot change complaint status.")
    elif role_name == RoleName.INVESTIGATOR.value:
        if not is_investigator_assigned(db, complaint_id=complaint.id, investigator_id=current_user.id):
            raise ComplaintAccessError("You are not assigned to this complaint.")
        if updates:
            raise ComplaintUpdateError("Investigators can update status only in this endpoint.")
        if status_update is not None and status_update not in INVESTIGATOR_STATUS_VALUES:
            raise ComplaintUpdateError("Invalid investigator status transition.")
    elif role_name == RoleName.ADMIN.value:
        pass
    else:
        raise ComplaintAccessError("You do not have permission to update complaints.")

    for field_name, value in updates.items():
        if field_name == "email" and value is not None:
            value = str(value)
        setattr(complaint, field_name, value)

    if status_update is not None:
        complaint.status = status_update

    db.add(complaint)
    db.flush()
    return complaint


def delete_complaint(db: Session, *, complaint: Complaint, current_user: User) -> None:
    """Delete a complaint when authorized.

    Citizens may delete their own complaint only while it is still NEW. Admins may
    delete any complaint. Investigators cannot delete complaints.
    """

    role_name = user_role_name(current_user)
    if role_name == RoleName.ADMIN.value:
        db.delete(complaint)
        db.flush()
        return

    if role_name == RoleName.CITIZEN.value and complaint.citizen_id == current_user.id:
        if complaint.status not in CITIZEN_EDITABLE_STATUSES:
            raise ComplaintUpdateError("Citizen deletion is allowed only while a complaint is NEW.")
        db.delete(complaint)
        db.flush()
        return

    raise ComplaintAccessError("You do not have permission to delete this complaint.")
