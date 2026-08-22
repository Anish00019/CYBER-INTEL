"""Complaint creation and management API tests."""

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
    """Create a TestClient with isolated SQLite storage and temp uploads."""

    monkeypatch.setenv("JWT_SECRET_KEY", "complaints-test-secret-value-that-is-long-enough")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "evidence"))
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


def register_and_login(client: TestClient, *, email: str) -> str:
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Demo Citizen",
            "email": email,
            "phone_number": "9999999999",
            "password": "SecurePass123",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePass123"},
    )
    assert login_response.status_code == 200
    return login_response.json()["access_token"]


def create_sample_complaint(client: TestClient, token: str) -> dict:
    response = client.post(
        "/api/v1/complaints",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Fake bank phishing message",
            "description": "I received a fake bank message asking me to verify my account and share details.",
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


def test_citizen_can_create_list_get_update_delete_own_complaint(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        token = register_and_login(client, email="citizen1@cyberintel.in")
        complaint = create_sample_complaint(client, token)

        assert complaint["case_number"].startswith("CYB-")
        assert complaint["status"] == "NEW"
        assert complaint["category"] in {"Phishing", "Financial Fraud", "Unknown / Needs Manual Review"}
        assert complaint["classification_confidence"] is not None
        assert complaint["risk_score"] is not None
        assert complaint["risk_level"] in {"HIGH", "CRITICAL"}
        assert len(complaint["risk_factors"]) >= 3

        list_response = client.get("/api/v1/complaints", headers={"Authorization": f"Bearer {token}"})
        assert list_response.status_code == 200
        assert list_response.json()["total"] == 1

        detail_response = client.get(
            f"/api/v1/complaints/{complaint['id']}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert detail_response.status_code == 200
        assert detail_response.json()["id"] == complaint["id"]

        analyze_response = client.post(
            f"/api/v1/complaints/{complaint['id']}/analyze",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert analyze_response.status_code == 200
        analysis = analyze_response.json()
        assert analysis["classification"]["model_name"] == "tfidf-logistic-regression-v1"
        assert 0 <= analysis["classification"]["confidence"] <= 1
        assert "assistance recommendation" in analysis["disclaimer"]
        assert analysis["risk"]["level"] in {"HIGH", "CRITICAL"}
        assert analysis["risk"]["score"] >= 61
        assert "triage aid" in analysis["risk"]["disclaimer"]
        assert "reviewed by authorized personnel" in analysis["entity_disclaimer"]
        entity_types = {entity["type"] for entity in analysis["entities"]}
        assert {"PHONE_NUMBER", "EMAIL", "URL", "MONEY_AMOUNT", "UPI_ID", "TRANSACTION_ID"}.issubset(entity_types)

        entities_response = client.get(
            f"/api/v1/complaints/{complaint['id']}/entities",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert entities_response.status_code == 200
        assert len(entities_response.json()["entities"]) >= 6

        risk_response = client.get(
            f"/api/v1/complaints/{complaint['id']}/risk",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert risk_response.status_code == 200
        assert risk_response.json()["level"] in {"HIGH", "CRITICAL"}
        assert len(risk_response.json()["factors"]) >= 3

        related_complaint = create_sample_complaint(client, token)
        similar_response = client.get(
            f"/api/v1/complaints/{related_complaint['id']}/similar?refresh=true",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert similar_response.status_code == 200
        similar_payload = similar_response.json()
        assert similar_payload["label"] == "Potentially Related Cases"
        assert similar_payload["items"]
        assert similar_payload["items"][0]["relationship_label"] == "AI-detected potential relationship"
        assert "does not confirm" in similar_payload["disclaimer"]

        update_response = client.put(
            f"/api/v1/complaints/{complaint['id']}",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Updated fake bank complaint title"},
        )
        assert update_response.status_code == 200
        assert update_response.json()["title"] == "Updated fake bank complaint title"

        delete_response = client.delete(
            f"/api/v1/complaints/{complaint['id']}",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert delete_response.status_code == 204
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()


def test_citizen_cannot_read_another_citizens_complaint(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        owner_token = register_and_login(client, email="owner@cyberintel.in")
        other_token = register_and_login(client, email="other@cyberintel.in")
        complaint = create_sample_complaint(client, owner_token)

        response = client.get(
            f"/api/v1/complaints/{complaint['id']}",
            headers={"Authorization": f"Bearer {other_token}"},
        )
        assert response.status_code == 404
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()


def test_evidence_upload_validation_and_listing(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        token = register_and_login(client, email="evidence-owner@cyberintel.in")
        complaint = create_sample_complaint(client, token)

        upload_response = client.post(
            f"/api/v1/complaints/{complaint['id']}/evidence",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("sms.txt", b"Fake SMS: verify account at http://fake.example", "text/plain")},
        )
        assert upload_response.status_code == 201, upload_response.text
        evidence = upload_response.json()
        assert evidence["original_filename"] == "sms.txt"
        assert evidence["content_type"] == "text/plain"
        assert evidence["file_size_bytes"] > 0
        assert "storage_path" not in evidence

        list_response = client.get(
            f"/api/v1/complaints/{complaint['id']}/evidence",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert list_response.status_code == 200
        assert len(list_response.json()["items"]) == 1

        invalid_response = client.post(
            f"/api/v1/complaints/{complaint['id']}/evidence",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("malware.exe", b"MZ fake binary", "application/octet-stream")},
        )
        assert invalid_response.status_code == 400
        assert invalid_response.json()["detail"]["code"] == "INVALID_EVIDENCE_FILE"
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()
