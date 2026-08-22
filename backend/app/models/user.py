"""User account model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.case_assignment import CaseAssignment
    from app.models.complaint import Complaint
    from app.models.evidence import Evidence
    from app.models.investigator_note import InvestigatorNote
    from app.models.role import Role
    from app.models.routing_rule import RoutingRule


class User(TimestampMixin, Base):
    """Application user.

    Passwords are stored only as password hashes. Authentication behavior will be
    implemented in Step 3.
    """

    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    role: Mapped["Role"] = relationship(back_populates="users")
    complaints: Mapped[list["Complaint"]] = relationship(
        back_populates="citizen",
        foreign_keys="Complaint.citizen_id",
    )
    uploaded_evidence: Mapped[list["Evidence"]] = relationship(back_populates="uploaded_by")
    assigned_cases: Mapped[list["CaseAssignment"]] = relationship(
        back_populates="investigator",
        foreign_keys="CaseAssignment.investigator_id",
    )
    assignments_made: Mapped[list["CaseAssignment"]] = relationship(
        back_populates="assigned_by",
        foreign_keys="CaseAssignment.assigned_by_id",
    )
    investigator_notes: Mapped[list["InvestigatorNote"]] = relationship(back_populates="author")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")
    routing_rules_created: Mapped[list["RoutingRule"]] = relationship(back_populates="created_by")

    def __repr__(self) -> str:
        return f"User(id={self.id!s}, email={self.email!r})"
