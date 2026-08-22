"""Configurable routing rule model."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.db.base import Base
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.user import User


class RoutingRule(TimestampMixin, Base):
    """Admin-editable category-to-queue routing rule."""

    __tablename__ = "routing_rules"
    __table_args__ = (UniqueConstraint("category_id", name="uq_routing_rules_category_id"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    queue_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    priority_level: Mapped[str] = mapped_column(String(20), default="MEDIUM", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    category: Mapped["Category"] = relationship(back_populates="routing_rules")
    created_by: Mapped["User | None"] = relationship(back_populates="routing_rules_created")

    def __repr__(self) -> str:
        return f"RoutingRule(category_id={self.category_id!r}, queue_name={self.queue_name!r})"
