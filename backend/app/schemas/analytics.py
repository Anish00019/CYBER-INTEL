"""Pydantic schemas for dashboard analytics."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

ANALYTICS_DISCLAIMER = (
    "Analytics are generated from complaints visible to the current authorized user. "
    "AI-assisted counts, risks, and relationship clusters are triage aids only."
)
RELATIONSHIP_LABEL = "AI-detected potential relationship"


class DistributionPoint(BaseModel):
    """Named count used by chart distributions."""

    name: str
    count: int = Field(ge=0)


class TrendPoint(BaseModel):
    """Daily complaint trend point."""

    date: str
    count: int = Field(ge=0)


class RelatedCaseCluster(BaseModel):
    """Dashboard summary of a potential related-case cluster."""

    complaint_id: UUID
    case_number: str
    title: str
    related_count: int = Field(ge=0)
    average_similarity: float = Field(ge=0, le=1)
    max_similarity: float = Field(ge=0, le=1)
    relationship_label: str = RELATIONSHIP_LABEL


class AnalyticsOverviewResponse(BaseModel):
    """Dashboard overview response."""

    total_complaints: int = Field(ge=0)
    new_complaints: int = Field(ge=0)
    pending_cases: int = Field(ge=0)
    high_risk_cases: int = Field(ge=0)
    critical_cases: int = Field(ge=0)
    resolved_cases: int = Field(ge=0)
    category_distribution: list[DistributionPoint]
    risk_distribution: list[DistributionPoint]
    status_distribution: list[DistributionPoint]
    complaint_trends: list[TrendPoint]
    related_case_clusters: list[RelatedCaseCluster]
    generated_at_utc: datetime
    disclaimer: str = ANALYTICS_DISCLAIMER


class DistributionResponse(BaseModel):
    """Standalone distribution endpoint response."""

    items: list[DistributionPoint]
    total: int = Field(ge=0)
    generated_at_utc: datetime
    disclaimer: str = ANALYTICS_DISCLAIMER


class TrendsResponse(BaseModel):
    """Standalone trend endpoint response."""

    items: list[TrendPoint]
    total: int = Field(ge=0)
    generated_at_utc: datetime
    disclaimer: str = ANALYTICS_DISCLAIMER
