"""Audit logging helpers."""

from typing import Any
from uuid import UUID

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


class AuditAction:
    """Known audit action names.

    This class keeps action strings centralized while preserving simple database
    storage as text.
    """

    USER_REGISTERED = "USER_REGISTERED"
    USER_LOGIN = "USER_LOGIN"
    USER_LOGOUT = "USER_LOGOUT"
    COMPLAINT_CREATED = "COMPLAINT_CREATED"
    COMPLAINT_UPDATED = "COMPLAINT_UPDATED"
    COMPLAINT_DELETED = "COMPLAINT_DELETED"
    CASE_VIEWED = "CASE_VIEWED"
    EVIDENCE_UPLOADED = "EVIDENCE_UPLOADED"
    AI_CLASSIFICATION_RUN = "AI_CLASSIFICATION_RUN"
    SIMILARITY_DETECTION_RUN = "SIMILARITY_DETECTION_RUN"
    CASE_ASSIGNED = "CASE_ASSIGNED"
    STATUS_CHANGED = "STATUS_CHANGED"
    NOTE_ADDED = "NOTE_ADDED"
    EVIDENCE_OCR_PROCESSED = "EVIDENCE_OCR_PROCESSED"


def record_audit_log(
    db: Session,
    *,
    action: str,
    user_id: UUID | None = None,
    complaint_id: UUID | None = None,
    request: Request | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Add an audit log row to the current transaction.

    The caller controls commit/rollback so audit records remain consistent with
    the business action being performed.
    """

    ip_address = request.client.host if request and request.client else None
    user_agent = request.headers.get("user-agent") if request else None

    audit_log = AuditLog(
        user_id=user_id,
        complaint_id=complaint_id,
        action=action,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata_json=metadata or {},
    )
    db.add(audit_log)
    return audit_log
