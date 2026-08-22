"""Authentication API integration tests."""

from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.db.base import Base
from app.db.init_db import seed_reference_data
from app.db.session import get_db
import app.models  # noqa: F401


def test_register_login_me_and_logout_flow(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "integration-test-secret-value-that-is-long-enough")
    get_settings.cache_clear()

    from app.main import app

    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    testing_session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(engine)
    with testing_session_local() as seed_db:
        seed_reference_data(seed_db)

    def override_get_db() -> Generator[Session, None, None]:
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Demo Citizen",
                "email": "citizen@cyberintel.in",
                "phone_number": "9999999999",
                "password": "SecurePass123",
            },
        )
        assert register_response.status_code == 201
        assert register_response.json()["user"]["role"] == "CITIZEN"

        login_response = client.post(
            "/api/v1/auth/login",
            json={"email": "citizen@cyberintel.in", "password": "SecurePass123"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        assert token

        form_login_response = client.post(
            "/api/v1/auth/token",
            data={"username": "citizen@cyberintel.in", "password": "SecurePass123"},
        )
        assert form_login_response.status_code == 200
        assert form_login_response.json()["access_token"]

        me_response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_response.status_code == 200
        assert me_response.json()["email"] == "citizen@cyberintel.in"
        assert "complaints:create" in me_response.json()["permissions"]

        logout_response = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
        assert logout_response.status_code == 200
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
