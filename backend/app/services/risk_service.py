"""Risk scoring persistence and response helpers."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.interfaces import RiskAssessment
from app.ai.risk_engine import get_risk_engine
from app.models.complaint import Complaint
from app.models.entity import Entity
from app.schemas.risk import RiskResponse
from app.services.entity_service import list_entities_for_complaint

STRONG_INDICATOR_TYPES = {"PHONE_NUMBER", "EMAIL", "URL", "UPI_ID", "TRANSACTION_ID"}


def calculate_and_store_risk(
    db: Session,
    *,
    complaint: Complaint,
    entities: list[Entity] | None = None,
) -> RiskAssessment:
    """Calculate transparent risk score and persist it on the complaint."""

    entity_rows = entities if entities is not None else list_entities_for_complaint(db, complaint_id=complaint.id)
    related_indicator_count = count_related_indicator_complaints(
        db,
        complaint_id=complaint.id,
        entities=entity_rows,
    )
    assessment = get_risk_engine().assess(
        complaint=complaint,
        entities=entity_rows,
        related_indicator_count=related_indicator_count,
    )

    complaint.risk_score = assessment.score
    complaint.risk_level = assessment.level
    complaint.risk_factors = assessment.factors

    existing_metadata = dict(complaint.extra_metadata or {})
    existing_metadata["risk"] = {
        "engine_version": assessment.version,
        "related_indicator_count": related_indicator_count,
        "disclaimer": "risk score is an explainable triage aid only",
    }
    complaint.extra_metadata = existing_metadata

    db.add(complaint)
    db.flush()
    return assessment


def count_related_indicator_complaints(
    db: Session,
    *,
    complaint_id: UUID,
    entities: list[Entity],
) -> int:
    """Count other complaints sharing strong normalized indicators."""

    normalized_values = {
        entity.normalized_value
        for entity in entities
        if entity.entity_type in STRONG_INDICATOR_TYPES and entity.normalized_value
    }
    if not normalized_values:
        return 0

    count = db.scalar(
        select(func.count(func.distinct(Entity.complaint_id))).where(
            Entity.complaint_id != complaint_id,
            Entity.entity_type.in_(STRONG_INDICATOR_TYPES),
            Entity.normalized_value.in_(normalized_values),
        )
    )
    return int(count or 0)


def to_risk_response(assessment: RiskAssessment) -> RiskResponse:
    """Convert risk assessment to API response schema."""

    return RiskResponse(
        score=assessment.score,
        level=assessment.level,
        factors=assessment.factors,
        engine_version=assessment.version,
    )
