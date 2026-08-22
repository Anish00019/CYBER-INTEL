"""Pydantic response schemas for service health endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Basic API health response."""

    model_config = ConfigDict(json_schema_extra={"title": "HealthResponse"})

    status: str
    service: str
    environment: str
    api_version: str
    timestamp_utc: datetime
