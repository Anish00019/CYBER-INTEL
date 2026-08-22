"""Cybercrime complaint model."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.case_assignment import CaseAssignment
    from app.models.category import Category
    from app.models.entity import Entity
    from app.models.evidence import Evidence
    from app.models.investigator_note import InvestigatorNote
    from app.models.similar_case import SimilarCase
    from app.models.url_analysis import UrlAnalysis
    from app.models.user import User


class Complaint(TimestampMixin, Base):
    """Unstructured citizen complaint plus AI-assisted structured fields."""

    __tablename__ = "complaints"
    __table_args__ = (
        CheckConstraint("amount_lost IS NULL OR amount_lost >= 0", name="amount_lost_non_negative"),
        CheckConstraint(
            "classification_confidence IS NULL OR "
            "(classification_confidence >= 0 AND classification_confidence <= 1)",
            name="classification_confidence_range",
        ),
        CheckConstraint("risk_score IS NULL OR (risk_score >= 0 AND risk_score <= 100)", name="risk_score_range"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    case_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    citizen_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    incident_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    incident_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    amount_lost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    contact_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    upi_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    transaction_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    status: Mapped[str] = mapped_column(String(32), default="NEW", index=True, nullable=False)

    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    category: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)
    subcategory: Mapped[str | None] = mapped_column(String(120), nullable=True)
    classification_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(20), index=True, nullable=True)
    risk_factors: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    routing_queue: Mapped[str | None] = mapped_column(String(120), index=True, nullable=True)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    analysis_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    extra_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    citizen: Mapped["User"] = relationship(back_populates="complaints", foreign_keys=[citizen_id])
    category_ref: Mapped["Category | None"] = relationship(back_populates="complaints")
    entities: Mapped[list["Entity"]] = relationship(back_populates="complaint", cascade="all, delete-orphan")
    evidence: Mapped[list["Evidence"]] = relationship(back_populates="complaint", cascade="all, delete-orphan")
    similar_cases_as_source: Mapped[list["SimilarCase"]] = relationship(
        back_populates="source_complaint",
        foreign_keys="SimilarCase.source_complaint_id",
        cascade="all, delete-orphan",
    )
    similar_cases_as_related: Mapped[list["SimilarCase"]] = relationship(
        back_populates="related_complaint",
        foreign_keys="SimilarCase.related_complaint_id",
        cascade="all, delete-orphan",
    )
    assignments: Mapped[list["CaseAssignment"]] = relationship(back_populates="complaint", cascade="all, delete-orphan")
    investigator_notes: Mapped[list["InvestigatorNote"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="complaint")
    url_analyses: Mapped[list["UrlAnalysis"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"Complaint(case_number={self.case_number!r}, status={self.status!r})"
