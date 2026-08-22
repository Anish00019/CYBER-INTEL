"""Case management workflow tests."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.core.security import get_password_hash
from app.db.base import Base
from app.db.init_db import seed_reference_data
from app.db.session import get_db
from app.models.role import Role
from app.models.user import User
import app.models  # noqa: F401


def build_test_client(monkeypatch, tmp_path: Path) -> TestClient:
    monkeypatch.setenv("JWT_SECRET_KEY", "case-management-secret-value-that-is-long-enough")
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
        create_staff_user(seed_db, email="admin@cyberintel.in", role_name="ADMIN")
        create_staff_user(seed_db, email="investigator@cyberintel.in", role_name="INVESTIGATOR")
        seed_db.commit()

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


def create_staff_user(db: Session, *, email: str, role_name: str) -> User:
    role = db.scalar(select(Role).where(Role.name == role_name))
    assert role is not None
    user = User(
        full_name=role_name.title(),
        email=email,
        phone_number="9999999999",
        password_hash=get_password_hash("SecurePass123"),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SecurePass123"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def register_citizen_and_create_complaint(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Case Citizen",
            "email": "case-citizen@cyberintel.in",
            "phone_number": "9999999999",
            "password": "SecurePass123",
        },
    )
    assert response.status_code == 201
    token = login(client, "case-citizen@cyberintel.in")
    response = client.post(
        "/api/v1/complaints",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Fake bank phishing message",
            "description": "I received a fake bank message asking me to verify my account and transferred ₹25,000.",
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


def test_admin_assigns_case_and_investigator_manages_status_and_notes(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        complaint = register_citizen_and_create_complaint(client)
        admin_token = login(client, "admin@cyberintel.in")
        investigator_token = login(client, "investigator@cyberintel.in")

        investigators = client.get(
            "/api/v1/users/investigators",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert investigators.status_code == 200
        investigator_id = investigators.json()[0]["id"]

        assign_response = client.post(
            f"/api/v1/complaints/{complaint['id']}/assign",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "investigator_id": investigator_id,
                "queue_name": "Financial Fraud Investigation Queue",
                "reason": "High-risk financial phishing case",
            },
        )
        assert assign_response.status_code == 200, assign_response.text
        assignment = assign_response.json()
        assert assignment["is_active"] is True
        assert assignment["investigator_id"] == investigator_id

        investigator_detail = client.get(
            f"/api/v1/complaints/{complaint['id']}",
            headers={"Authorization": f"Bearer {investigator_token}"},
        )
        assert investigator_detail.status_code == 200
        assert investigator_detail.json()["status"] == "ASSIGNED"

        note_response = client.post(
            f"/api/v1/complaints/{complaint['id']}/notes",
            headers={"Authorization": f"Bearer {investigator_token}"},
            json={"note_text": "Reviewed transaction details and contacted citizen."},
        )
        assert note_response.status_code == 201
        assert note_response.json()["author_role"] == "INVESTIGATOR"

        status_response = client.post(
            f"/api/v1/complaints/{complaint['id']}/status",
            headers={"Authorization": f"Bearer {investigator_token}"},
            json={"status": "ESCALATED", "note_text": "Escalated due to high loss and suspicious URL."},
        )
        assert status_response.status_code == 200
        assert status_response.json()["status"] == "ESCALATED"

        notes = client.get(
            f"/api/v1/complaints/{complaint['id']}/notes",
            headers={"Authorization": f"Bearer {investigator_token}"},
        )
        assert notes.status_code == 200
        assert len(notes.json()["items"]) == 2

        assignments = client.get(
            f"/api/v1/complaints/{complaint['id']}/assignments",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert assignments.status_code == 200
        assert len(assignments.json()["items"]) == 1

        audit_logs = client.get("/api/v1/audit-logs", headers={"Authorization": f"Bearer {admin_token}"})
        assert audit_logs.status_code == 200
        actions = {item["action"] for item in audit_logs.json()["items"]}
        assert {"CASE_ASSIGNED", "STATUS_CHANGED", "NOTE_ADDED"}.issubset(actions)
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()


def test_citizen_cannot_add_internal_note(monkeypatch, tmp_path) -> None:
    client = build_test_client(monkeypatch, tmp_path)
    try:
        complaint = register_citizen_and_create_complaint(client)
        citizen_token = login(client, "case-citizen@cyberintel.in")
        response = client.post(
            f"/api/v1/complaints/{complaint['id']}/notes",
            headers={"Authorization": f"Bearer {citizen_token}"},
            json={"note_text": "Citizen should not add internal notes."},
        )
        assert response.status_code == 403
    finally:
        client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
        get_settings.cache_clear()
