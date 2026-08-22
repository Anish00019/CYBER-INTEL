"""Admin audit log endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit_log import AuditLogListResponse, AuditLogResponse

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
    action: str | None = None,
    complaint_id: UUID | None = None,
    user_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> AuditLogListResponse:
    """List audit logs for administrators."""

    query = select(AuditLog)
    if action:
        query = query.where(AuditLog.action == action.strip().upper())
    if complaint_id:
        query = query.where(AuditLog.complaint_id == complaint_id)
    if user_id:
        query = query.where(AuditLog.user_id == user_id)

    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery())) or 0
    logs = db.scalars(query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)).all()
    return AuditLogListResponse(
        items=[
            AuditLogResponse(
                id=log.id,
                user_id=log.user_id,
                complaint_id=log.complaint_id,
                action=log.action,
                ip_address=log.ip_address,
                user_agent=log.user_agent,
                metadata=log.metadata_json,
                created_at=log.created_at,
            )
            for log in logs
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
