"""Reference-data initialization for a fresh CYBER-INTEL database.

This file intentionally seeds only non-sensitive lookup/configuration data.
User accounts and passwords will be handled in later authentication and demo-data
steps.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.role import Role
from app.models.routing_rule import RoutingRule

DEFAULT_ROLES = [
    {"name": "CITIZEN", "description": "Complaint submitter with access to own cases."},
    {"name": "INVESTIGATOR", "description": "Authorized investigator for assigned cases."},
    {"name": "ADMIN", "description": "System administrator with management permissions."},
]

DEFAULT_CATEGORIES = [
    "Phishing",
    "Financial Fraud",
    "Identity Theft",
    "Account Takeover",
    "Cyberstalking",
    "Online Harassment",
    "Malware",
    "Social Engineering",
    "Fake Website",
    "Data Theft",
]

DEFAULT_QUEUES = {
    "Phishing": "Phishing Investigation Queue",
    "Financial Fraud": "Financial Fraud Investigation Queue",
    "Identity Theft": "Identity Investigation Queue",
    "Account Takeover": "Account Security Investigation Queue",
    "Cyberstalking": "Cyber Harassment Investigation Queue",
    "Online Harassment": "Cyber Harassment Investigation Queue",
    "Malware": "Malware Analysis Queue",
    "Social Engineering": "Social Engineering Investigation Queue",
    "Fake Website": "Fake Website Investigation Queue",
    "Data Theft": "Data Protection Investigation Queue",
}


def seed_reference_data(db: Session) -> None:
    """Create default roles, complaint categories, and editable routing rules."""

    existing_roles = {role.name for role in db.scalars(select(Role)).all()}
    for role_data in DEFAULT_ROLES:
        if role_data["name"] not in existing_roles:
            db.add(Role(**role_data))

    db.flush()

    existing_categories = {category.name: category for category in db.scalars(select(Category)).all()}
    for display_order, category_name in enumerate(DEFAULT_CATEGORIES, start=1):
        if category_name not in existing_categories:
            category = Category(name=category_name, display_order=display_order)
            db.add(category)
            existing_categories[category_name] = category

    db.flush()

    existing_rule_category_ids = {
        rule.category_id for rule in db.scalars(select(RoutingRule)).all() if rule.category_id is not None
    }
    for category_name, queue_name in DEFAULT_QUEUES.items():
        category = existing_categories[category_name]
        if category.id not in existing_rule_category_ids:
            db.add(
                RoutingRule(
                    category_id=category.id,
                    queue_name=queue_name,
                    priority_level="MEDIUM",
                    is_active=True,
                )
            )

    db.commit()
