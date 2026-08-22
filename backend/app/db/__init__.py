"""Database package exports.

Keep this module side-effect light: importing `app.db.base` for Alembic/model
registration should not create database engines or require runtime settings.
"""

from app.db.base import Base

__all__ = ["Base"]
