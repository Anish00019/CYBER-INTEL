"""API v1 router for CYBER-INTEL."""

from datetime import datetime, timezone

from fastapi import APIRouter

from app.api.v1.endpoints import analytics, audit_logs, auth, complaints, graph, users
from app.core.config import get_settings
from app.schemas.health import HealthResponse

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(complaints.router)
api_router.include_router(analytics.router)
api_router.include_router(users.router)
api_router.include_router(graph.router)
api_router.include_router(audit_logs.router)


@api_router.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    """Return API health and configuration status without exposing secrets."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.project_name,
        environment=settings.environment,
        api_version="v1",
        timestamp_utc=datetime.now(timezone.utc),
    )
