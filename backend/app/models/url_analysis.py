"""Suspicious URL analysis model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.complaint import Complaint


class UrlAnalysis(Base):
    """Defensive local heuristic analysis for a URL found in a complaint."""

    __tablename__ = "url_analysis"
    __table_args__ = (CheckConstraint("score >= 0 AND score <= 100", name="url_score_range"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    complaint_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    url: Mapped[str] = mapped_column(Text, nullable=False)
    risk: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    indicators: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    analyzer_version: Mapped[str] = mapped_column(String(50), default="local-heuristic-v1", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    complaint: Mapped["Complaint"] = relationship(back_populates="url_analyses")

    def __repr__(self) -> str:
        return f"UrlAnalysis(risk={self.risk!r}, score={self.score!r})"
