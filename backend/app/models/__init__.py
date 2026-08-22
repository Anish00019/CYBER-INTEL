"""ORM model registry.

Importing this module registers all SQLAlchemy models with Base.metadata for
Alembic autogeneration and metadata validation.
"""

from app.models.audit_log import AuditLog
from app.models.case_assignment import CaseAssignment
from app.models.category import Category
from app.models.complaint import Complaint
from app.models.entity import Entity
from app.models.evidence import Evidence
from app.models.investigator_note import InvestigatorNote
from app.models.role import Role
from app.models.routing_rule import RoutingRule
from app.models.similar_case import SimilarCase
from app.models.url_analysis import UrlAnalysis
from app.models.user import User

__all__ = [
    "AuditLog",
    "CaseAssignment",
    "Category",
    "Complaint",
    "Entity",
    "Evidence",
    "InvestigatorNote",
    "Role",
    "RoutingRule",
    "SimilarCase",
    "UrlAnalysis",
    "User",
]
