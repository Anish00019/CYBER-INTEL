"""Authentication service tests."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.init_db import seed_reference_data
import app.models  # noqa: F401
from app.services.auth_service import (
    DuplicateEmailError,
    authenticate_user,
    create_citizen_user,
    to_user_public,
)


def make_session() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    session = Session(engine)
    seed_reference_data(session)
    return session


def test_create_and_authenticate_citizen_user() -> None:
    db = make_session()
    try:
        user = create_citizen_user(
            db,
            full_name="Demo Citizen",
            email="DEMO@cyberintel.in",
            password="SecurePass123",
            phone_number="9999999999",
        )
        db.commit()

        authenticated = authenticate_user(db, email="demo@cyberintel.in", password="SecurePass123")
        public_user = to_user_public(authenticated)

        assert authenticated.id == user.id
        assert authenticated.password_hash != "SecurePass123"
        assert public_user.role == "CITIZEN"
        assert "complaints:create" in public_user.permissions
    finally:
        db.close()


def test_duplicate_email_is_rejected() -> None:
    db = make_session()
    try:
        create_citizen_user(
            db,
            full_name="First Citizen",
            email="same@cyberintel.in",
            password="SecurePass123",
        )
        db.commit()

        try:
            create_citizen_user(
                db,
                full_name="Second Citizen",
                email="same@cyberintel.in",
                password="SecurePass123",
            )
        except DuplicateEmailError:
            pass
        else:
            raise AssertionError("DuplicateEmailError was not raised")
    finally:
        db.close()
