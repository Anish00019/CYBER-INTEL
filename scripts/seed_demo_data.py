"""Seed DEMO / SYNTHETIC DATA for CYBER-INTEL.

This script creates demo users and at least 50 synthetic complaints. It does not
use real victim data. Passwords are provided through DEMO_USER_PASSWORD or are
generated at runtime and printed once.

Run:
    PYTHONPATH=backend python scripts/seed_demo_data.py
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import os
import random
import secrets

from sqlalchemy import select

from app.core.security import get_password_hash
from app.db.init_db import seed_reference_data
from app.db.session import SessionLocal
from app.models.complaint import Complaint
from app.models.role import Role
from app.models.user import User
from app.services.ai_analysis_service import classify_and_store_complaint
from app.services.case_management_service import assign_case, add_case_note
from app.services.entity_service import extract_and_store_entities
from app.services.risk_service import calculate_and_store_risk
from app.services.similarity_service import find_and_store_similar_cases
from app.services.url_analysis_service import analyze_and_store_urls

CATEGORIES = [
    (
        "Phishing",
        "Fake bank verification message",
        "DEMO / SYNTHETIC DATA: I received a fake bank message from alert@fakebank.example asking me to verify my account at http://secure-login-fakebank.example/verify.",
    ),
    (
        "Financial Fraud",
        "UPI transfer fraud",
        "DEMO / SYNTHETIC DATA: A caller convinced me to scan a QR code and transfer ₹25,000 to demo@upi. Transaction ID TXNDEMO12345.",
    ),
    (
        "Identity Theft",
        "Identity document misuse",
        "DEMO / SYNTHETIC DATA: My Aadhaar and PAN details were used to create a fake profile and apply for a loan without permission.",
    ),
    (
        "Account Takeover",
        "Email account takeover",
        "DEMO / SYNTHETIC DATA: My email account password was changed and recovery phone number 9876543210 was replaced after a suspicious login.",
    ),
    (
        "Cyberstalking",
        "Repeated online stalking",
        "DEMO / SYNTHETIC DATA: A person repeatedly tracks my posts, sends threats from @demo_stalker, and keeps creating new accounts.",
    ),
    (
        "Online Harassment",
        "Abusive social media harassment",
        "DEMO / SYNTHETIC DATA: Multiple accounts are posting abusive comments and morphed images to harass me online.",
    ),
    (
        "Malware",
        "Malicious attachment infection",
        "DEMO / SYNTHETIC DATA: After opening an attachment, my laptop displayed popups and files appeared locked by ransomware.",
    ),
    (
        "Social Engineering",
        "Remote support impersonation",
        "DEMO / SYNTHETIC DATA: A caller impersonated customer support and made me install a screen sharing app to reveal OTP details.",
    ),
    (
        "Fake Website",
        "Cloned shopping website",
        "DEMO / SYNTHETIC DATA: A cloned ecommerce website at http://mega-discount-shop.example collected payment for a product never delivered.",
    ),
    (
        "Data Theft",
        "Customer record leak",
        "DEMO / SYNTHETIC DATA: Confidential customer records including emails and phone numbers were exported from cloud storage without authorization.",
    ),
]


def main() -> None:
    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured. Copy .env.example to .env first.")

    demo_password = os.getenv("DEMO_USER_PASSWORD")
    generated = False
    if not demo_password or demo_password.startswith("replace-"):
        demo_password = f"Demo{secrets.token_urlsafe(10)}1"
        generated = True

    with SessionLocal() as db:
        seed_reference_data(db)
        roles = {role.name: role for role in db.scalars(select(Role)).all()}
        admin = ensure_user(db, roles, "DEMO Admin", "demo.admin@cyberintel.demo.in", "ADMIN", demo_password)
        investigators = [
            ensure_user(db, roles, "DEMO Investigator One", "demo.investigator1@cyberintel.demo.in", "INVESTIGATOR", demo_password),
            ensure_user(db, roles, "DEMO Investigator Two", "demo.investigator2@cyberintel.demo.in", "INVESTIGATOR", demo_password),
        ]
        citizens = [
            ensure_user(db, roles, f"DEMO Citizen {index}", f"demo.citizen{index}@cyberintel.demo.in", "CITIZEN", demo_password)
            for index in range(1, 6)
        ]
        db.flush()

        existing_demo_count = db.scalar(select(Complaint).where(Complaint.title.like("DEMO / SYNTHETIC DATA:%")).limit(1))
        if existing_demo_count:
            print("Demo complaints already exist; skipping duplicate seed.")
        else:
            complaints: list[Complaint] = []
            for index in range(50):
                category, title, description = CATEGORIES[index % len(CATEGORIES)]
                citizen = citizens[index % len(citizens)]
                amount = Decimal(random.choice([0, 2500, 10000, 25000, 75000, 150000])) if category in {"Financial Fraud", "Phishing", "Fake Website"} else None
                complaint = Complaint(
                    case_number=f"CYB-DEMO-{index + 1:04d}",
                    citizen_id=citizen.id,
                    title=f"DEMO / SYNTHETIC DATA: {title} #{index + 1}",
                    description=f"{description} Shared demo phone 9876543210 and URL http://demo-related-{index % 5}.example/login for clustering.",
                    incident_date=datetime.now(timezone.utc) - timedelta(days=index % 30),
                    incident_type=category,
                    amount_lost=amount,
                    contact_info="DEMO contact only; not real personal information.",
                    phone_number="9876543210",
                    email=f"demo.victim{index + 1}@example.demo.in",
                    url=f"http://demo-related-{index % 5}.example/login",
                    upi_id=f"demo{index % 7}@upi",
                    transaction_id=f"TXNDEMO{index + 1:06d}",
                    status="NEW",
                    risk_factors=[],
                    extra_metadata={"demo_data": True, "label": "DEMO / SYNTHETIC DATA"},
                )
                db.add(complaint)
                db.flush()

                classification = classify_and_store_complaint(db, complaint=complaint)
                entities = extract_and_store_entities(db, complaint=complaint)
                analyze_and_store_urls(db, complaint=complaint, entities=entities)
                calculate_and_store_risk(db, complaint=complaint, entities=entities)
                complaints.append(complaint)

                if index < 20:
                    assignment = assign_case(
                        db,
                        complaint=complaint,
                        assigned_by=admin,
                        investigator_id=investigators[index % len(investigators)].id,
                        queue_name=f"{classification.category} Investigation Queue",
                        reason="DEMO / SYNTHETIC DATA assignment for SIH workflow demonstration.",
                    )
                    add_case_note(
                        db,
                        complaint=complaint,
                        author=investigators[index % len(investigators)],
                        note_text=f"DEMO / SYNTHETIC DATA internal note for {assignment.queue_name}.",
                    )

            for complaint in complaints:
                find_and_store_similar_cases(db, complaint=complaint)

        db.commit()

    print("Seeded DEMO / SYNTHETIC DATA users and complaints.")
    print("Demo accounts:")
    print("  demo.admin@cyberintel.demo.in")
    print("  demo.investigator1@cyberintel.demo.in")
    print("  demo.investigator2@cyberintel.demo.in")
    print("  demo.citizen1@cyberintel.demo.in ... demo.citizen5@cyberintel.demo.in")
    if generated:
        print(f"Generated DEMO_USER_PASSWORD for this run: {demo_password}")
    else:
        print("Password: value from DEMO_USER_PASSWORD environment variable")


def ensure_user(db, roles: dict[str, Role], full_name: str, email: str, role_name: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        return user
    user = User(
        full_name=full_name,
        email=email,
        phone_number="9999999999",
        password_hash=get_password_hash(password),
        role_id=roles[role_name].id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


if __name__ == "__main__":
    main()
