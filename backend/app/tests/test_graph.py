"""Intelligence graph API tests."""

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
    monkeypatch.setenv("JWT_SECRET_KEY", "graph-test-secret-value-that-is-long-enough")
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


def test_graph_endpoint_returns_complaint_and_indicator_nodes(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        register = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Graph Citizen",
                "email": "graph@cyberintel.in",
                "phone_number": "9999999999",
                "password": "SecurePass123",
            },
        )
        assert register.status_code == 201
        login = client.post(
            "/api/v1/auth/login",
            json={"email": "graph@cyberintel.in", "password": "SecurePass123"},
        )
        token = login.json()["access_token"]
        complaint = client.post(
            "/api/v1/complaints",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "title": "Fake bank phishing message",
                "description": "Message from fakebank@example.com asked me to verify at http://fake-bank-login.example and pay demo@upi.",
                "incident_type": "Online banking fraud",
                "amount_lost": "25000.00",
                "phone_number": "9999999999",
                "email": "victim@cyberintel.in",
                "url": "http://fake-bank-login.example",
                "upi_id": "demo@upi",
                "transaction_id": "TXN123456789",
            },
        )
        assert complaint.status_code == 201

        graph = client.get("/api/v1/graph/intelligence", headers={"Authorization": f"Bearer {token}"})
        assert graph.status_code == 200, graph.text
        payload = graph.json()
        assert any(node["type"] == "COMPLAINT" for node in payload["nodes"])
        assert any(node["type"] == "URL" for node in payload["nodes"])
        assert payload["edges"]
        assert "potential relationships" in payload["disclaimer"]
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()
