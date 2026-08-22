"""Seed non-sensitive reference data for CYBER-INTEL.

Run after applying Alembic migrations:

    PYTHONPATH=backend python scripts/seed_reference_data.py

This creates default roles, categories, and editable routing rules. It does not
create user accounts or demo complaints.
"""

from app.db.init_db import seed_reference_data
from app.db.session import SessionLocal


def main() -> None:
    """Seed reference data using the configured DATABASE_URL."""

    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured. Copy .env.example to .env first.")

    with SessionLocal() as db:
        seed_reference_data(db)

    print("Reference data seeded: roles, categories, and routing rules.")


if __name__ == "__main__":
    main()
