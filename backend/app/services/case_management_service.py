"""Case assignment, status, and note workflow services."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.permissions import RoleName
from app.models.case_assignment import CaseAssignment
from app.models.complaint import Complaint
from app.models.investigator_note import InvestigatorNote
from app.models.role import Role
from app.models.user import User
from app.schemas.case_management import AssignmentResponse, NoteResponse
from app.services.complaint_service import (
    ComplaintAccessError,
    ComplaintUpdateError,
    is_investigator_assigned,
    user_role_name,
)

INVESTIGATOR_ALLOWED_STATUS = {"UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "ESCALATED", "RESOLVED", "CLOSED"}
ADMIN_ALLOWED_STATUS = {"NEW", "UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "ESCALATED", "RESOLVED", "CLOSED"}


class CaseManagementError(Exception):
    """Raised for case-management validation errors."""


class InvestigatorNotFoundError(CaseManagementError):
    """Raised when a target investigator is missing or invalid."""


def get_active_investigators(db: Session) -> list[User]:
    """Return active users with INVESTIGATOR role."""

    return list(
        db.scalars(
            select(User)
            .join(Role, User.role_id == Role.id)
            .options(selectinload(User.role))
            .where(Role.name == RoleName.INVESTIGATOR.value, User.is_active.is_(True))
            .order_by(User.full_name.asc())
        ).all()
    )


def get_investigator_user(db: Session, investigator_id: UUID) -> User:
    """Return an active investigator by ID."""

    investigator = db.scalar(
        select(User)
        .options(selectinload(User.role))
        .where(User.id == investigator_id, User.is_active.is_(True))
    )
    if investigator is None or user_role_name(investigator) != RoleName.INVESTIGATOR.value:
        raise InvestigatorNotFoundError("Investigator not found or inactive.")
    return investigator


def assign_case(
    db: Session,
    *,
    complaint: Complaint,
    assigned_by: User,
    investigator_id: UUID | None,
    queue_name: str | None,
    reason: str | None,
) -> CaseAssignment:
    """Assign/reassign a complaint.

    Only admins call this service through the API. Existing active assignments
    are marked inactive to preserve an audit-friendly assignment history.
    """

    if user_role_name(assigned_by) != RoleName.ADMIN.value:
        raise ComplaintAccessError("Only admins can assign or reassign cases.")

    investigator = get_investigator_user(db, investigator_id) if investigator_id else None
    now = datetime.now(timezone.utc)

    active_assignments = db.scalars(
        select(CaseAssignment).where(
            CaseAssignment.complaint_id == complaint.id,
            CaseAssignment.is_active.is_(True),
        )
    ).all()
    for assignment in active_assignments:
        assignment.is_active = False
        assignment.unassigned_at = now
        db.add(assignment)

    assignment = CaseAssignment(
        complaint_id=complaint.id,
        investigator_id=investigator.id if investigator else None,
        assigned_by_id=assigned_by.id,
        queue_name=queue_name,
        reason=reason,
        is_active=True,
    )
    complaint.status = "ASSIGNED"
    if queue_name:
        complaint.routing_queue = queue_name

    db.add(assignment)
    db.add(complaint)
    db.flush()
    return assignment


def list_assignments_for_complaint(db: Session, *, complaint_id: UUID) -> list[CaseAssignment]:
    """Return assignment history for a complaint."""

    return list(
        db.scalars(
            select(CaseAssignment)
            .options(selectinload(CaseAssignment.investigator), selectinload(CaseAssignment.assigned_by))
            .where(CaseAssignment.complaint_id == complaint_id)
            .order_by(CaseAssignment.assigned_at.desc())
        ).all()
    )


def can_manage_internal_case(db: Session, *, complaint: Complaint, current_user: User) -> bool:
    """Return whether user can add notes/change status internally."""

    role_name = user_role_name(current_user)
    if role_name == RoleName.ADMIN.value:
        return True
    if role_name == RoleName.INVESTIGATOR.value:
        return is_investigator_assigned(db, complaint_id=complaint.id, investigator_id=current_user.id)
    return False


def ensure_can_manage_internal_case(db: Session, *, complaint: Complaint, current_user: User) -> None:
    """Raise if user cannot perform internal case-management action."""

    if not can_manage_internal_case(db, complaint=complaint, current_user=current_user):
        raise ComplaintAccessError("You are not authorized to manage this case.")


def change_case_status(
    db: Session,
    *,
    complaint: Complaint,
    current_user: User,
    new_status: str,
) -> Complaint:
    """Change case status for admin or assigned investigator."""

    role_name = user_role_name(current_user)
    if role_name == RoleName.ADMIN.value:
        allowed = ADMIN_ALLOWED_STATUS
    elif role_name == RoleName.INVESTIGATOR.value:
        if not is_investigator_assigned(db, complaint_id=complaint.id, investigator_id=current_user.id):
            raise ComplaintAccessError("You are not assigned to this case.")
        allowed = INVESTIGATOR_ALLOWED_STATUS
    else:
        raise ComplaintAccessError("Only admins or assigned investigators can change case status.")

    if new_status not in allowed:
        raise ComplaintUpdateError("This status transition is not allowed for your role.")

    complaint.status = new_status
    db.add(complaint)
    db.flush()
    return complaint


def add_case_note(
    db: Session,
    *,
    complaint: Complaint,
    author: User,
    note_text: str,
    is_internal: bool = True,
) -> InvestigatorNote:
    """Add an internal investigator/admin note."""

    ensure_can_manage_internal_case(db, complaint=complaint, current_user=author)
    note = InvestigatorNote(
        complaint_id=complaint.id,
        author_id=author.id,
        note_text=note_text,
        is_internal=is_internal,
    )
    db.add(note)
    db.flush()
    return note


def list_notes_for_complaint(db: Session, *, complaint: Complaint, current_user: User) -> list[InvestigatorNote]:
    """Return internal notes for admin or assigned investigator."""

    ensure_can_manage_internal_case(db, complaint=complaint, current_user=current_user)
    return list(
        db.scalars(
            select(InvestigatorNote)
            .options(selectinload(InvestigatorNote.author).selectinload(User.role))
            .where(InvestigatorNote.complaint_id == complaint.id)
            .order_by(InvestigatorNote.created_at.desc())
        ).all()
    )


def to_assignment_response(assignment: CaseAssignment, complaint: Complaint) -> AssignmentResponse:
    """Convert assignment ORM row to API response."""

    investigator = assignment.investigator
    assigned_by = assignment.assigned_by
    return AssignmentResponse(
        id=assignment.id,
        complaint_id=assignment.complaint_id,
        case_number=complaint.case_number,
        investigator_id=assignment.investigator_id,
        investigator_name=investigator.full_name if investigator else None,
        investigator_email=investigator.email if investigator else None,
        assigned_by_id=assignment.assigned_by_id,
        assigned_by_name=assigned_by.full_name if assigned_by else None,
        queue_name=assignment.queue_name,
        reason=assignment.reason,
        is_active=assignment.is_active,
        assigned_at=assignment.assigned_at,
        unassigned_at=assignment.unassigned_at,
    )


def to_note_response(note: InvestigatorNote) -> NoteResponse:
    """Convert note ORM row to API response."""

    author = note.author
    return NoteResponse(
        id=note.id,
        complaint_id=note.complaint_id,
        author_id=note.author_id,
        author_name=author.full_name if author else "Unknown user",
        author_role=author.role.name if author and author.role else "UNKNOWN",
        note_text=note.note_text,
        is_internal=note.is_internal,
        created_at=note.created_at,
        updated_at=note.updated_at,
    )
