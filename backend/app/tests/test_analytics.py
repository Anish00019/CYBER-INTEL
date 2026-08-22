"""Dashboard analytics API tests."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.db.base import Base
from app.db.init_db import seed_reference_data
from app.db.session import get_db
import app.models  # noqa: F401


def build_test_client(monkeypatch, tmp_path: Path) -> TestClient:
    monkeypatch.setenv("JWT_SECRET_KEY", "analytics-test-secret-value-that-is-long-enough")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "evidence"))
    monkeypatch.setenv("ENABLE_SENTENCE_TRANSFORMER", "false")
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
    client.app = app  # type: ignore[attr-defined]
    return client


def register_and_login(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Analytics Citizen",
            "email": "analytics@cyberintel.in",
            "phone_number": "9999999999",
            "password": "SecurePass123",
        },
    )
    assert response.status_code == 201
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "analytics@cyberintel.in", "password": "SecurePass123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def create_complaint(client: TestClient, token: str, *, title: str, description: str) -> dict:
    response = client.post(
        "/api/v1/complaints",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": title,
            "description": description,
            "incident_type": "Online banking fraud",
            "amount_lost": "25000.00",
            "phone_number": "9999999999",
            "email": "victim@cyberintel.in",
            "url": "http://fake-bank-login.example",
            "upi_id": "demo@upi",
            "transaction_id": "TXN123456789",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_analytics_overview_categories_and_trends(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        token = register_and_login(client)
        create_complaint(
            client,
            token,
            title="Fake bank phishing message",
            description="I received a fake bank message asking me to verify my account and transferred ₹25,000.",
        )
        create_complaint(
            client,
            token,
            title="Bank verification fraud",
            description="A fake bank SMS asked me to verify account details through a URL and money was lost.",
        )

        overview = client.get("/api/v1/analytics/overview", headers={"Authorization": f"Bearer {token}"})
        assert overview.status_code == 200, overview.text
        payload = overview.json()
        assert payload["total_complaints"] == 2
        assert payload["new_complaints"] == 2
        assert payload["pending_cases"] == 2
        assert payload["high_risk_cases"] + payload["critical_cases"] >= 1
        assert payload["category_distribution"]
        assert payload["risk_distribution"]
        assert payload["status_distribution"]
        assert payload["complaint_trends"]
        assert "triage aids" in payload["disclaimer"]

        categories = client.get("/api/v1/analytics/categories", headers={"Authorization": f"Bearer {token}"})
        assert categories.status_code == 200
        assert categories.json()["total"] == 2

        trends = client.get("/api/v1/analytics/trends", headers={"Authorization": f"Bearer {token}"})
        assert trends.status_code == 200
        assert trends.json()["total"] == 2
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()
