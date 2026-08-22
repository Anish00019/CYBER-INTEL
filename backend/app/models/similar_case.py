"""Potentially related complaint model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.complaint import Complaint


class SimilarCase(Base):
    """Similarity result between two complaints.

    This stores AI-detected potential relationships only. It must not be treated
    as a confirmed criminal association.
    """

    __tablename__ = "similar_cases"
    __table_args__ = (
        UniqueConstraint(
            "source_complaint_id",
            "related_complaint_id",
            "similarity_method",
            name="uq_similar_cases_source_related_method",
        ),
        CheckConstraint("source_complaint_id <> related_complaint_id", name="different_complaints"),
        CheckConstraint("similarity_score >= 0 AND similarity_score <= 1", name="similarity_score_range"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    source_complaint_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    related_complaint_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    similarity_score: Mapped[float] = mapped_column(Float, index=True, nullable=False)
    similarity_method: Mapped[str] = mapped_column(String(80), default="sentence-transformer-cosine", nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    source_complaint: Mapped["Complaint"] = relationship(
        back_populates="similar_cases_as_source",
        foreign_keys=[source_complaint_id],
    )
    related_complaint: Mapped["Complaint"] = relationship(
        back_populates="similar_cases_as_related",
        foreign_keys=[related_complaint_id],
    )

    def __repr__(self) -> str:
        return f"SimilarCase(score={self.similarity_score:.3f})"
