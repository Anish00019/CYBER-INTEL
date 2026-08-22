"""Pydantic schemas for defensive URL analysis."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

URL_ANALYSIS_DISCLAIMER = (
    "URL analysis uses local defensive heuristics only. It does not visit, scan, "
    "exploit, or confirm malicious control of the URL. Results require human review."
)


class UrlAnalysisResponse(BaseModel):
    """URL heuristic analysis response."""

    id: UUID
    complaint_id: UUID
    url: str
    risk: str
    score: int = Field(ge=0, le=100)
    indicators: list[str]
    analyzer_version: str
    created_at: datetime


class UrlAnalysisListResponse(BaseModel):
    """List response for URL analysis rows."""

    items: list[UrlAnalysisResponse]
    disclaimer: str = URL_ANALYSIS_DISCLAIMER
