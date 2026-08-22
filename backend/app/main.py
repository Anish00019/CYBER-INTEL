"""FastAPI application entry point for CYBER-INTEL."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.api import api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.project_name,
    description=(
        "AI-powered cybercrime complaint intelligence and routing system. "
        "Step 1 contains project structure and configuration only."
    ),
    version="0.1.0",
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    """Return a minimal service descriptor."""
    return {
        "service": settings.project_name,
        "status": "ok",
        "api_prefix": settings.api_v1_prefix,
        "documentation": "/docs" if settings.is_development else "disabled",
    }
