"""Pydantic schemas for transparent risk scoring."""

from pydantic import BaseModel, Field

RISK_DISCLAIMER = (
    "Risk score is an explainable triage aid only. It is not a legal conclusion, "
    "does not confirm criminality, and should be reviewed by authorized personnel."
)


class RiskResponse(BaseModel):
    """Risk score response."""

    score: int = Field(ge=0, le=100)
    level: str
    factors: list[str]
    engine_version: str
    disclaimer: str = RISK_DISCLAIMER
