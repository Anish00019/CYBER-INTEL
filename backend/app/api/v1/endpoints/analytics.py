"""Dashboard analytics endpoints."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsOverviewResponse, DistributionResponse, TrendsResponse
from app.services.analytics_service import (
    build_analytics_overview,
    build_category_distribution,
    build_trends,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = None,
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> AnalyticsOverviewResponse:
    """Return dashboard analytics for complaints visible to the current user."""

    return build_analytics_overview(
        db,
        current_user=current_user,
        status=status_filter,
        category=category,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/categories", response_model=DistributionResponse)
def analytics_categories(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    status_filter: str | None = Query(default=None, alias="status"),
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> DistributionResponse:
    """Return category distribution for visible complaints."""

    return build_category_distribution(
        db,
        current_user=current_user,
        status=status_filter,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/trends", response_model=TrendsResponse)
def analytics_trends(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = None,
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> TrendsResponse:
    """Return daily complaint trend for visible complaints."""

    return build_trends(
        db,
        current_user=current_user,
        status=status_filter,
        category=category,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
    )
