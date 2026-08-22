"""Database engine and session management."""

from collections.abc import Generator

from fastapi import HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None

if settings.database_url:
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        future=True,
    )
    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        future=True,
    )


def get_db() -> Generator[Session, None, None]:
    """Yield a database session for FastAPI dependencies."""

    if SessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "DATABASE_NOT_CONFIGURED",
                "message": "Database is not configured. Copy .env.example to .env and set DATABASE_URL.",
            },
        )

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
