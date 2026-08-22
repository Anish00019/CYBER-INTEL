"""AI-assisted complaint analysis service layer."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.classifier import UNKNOWN_CATEGORY, get_complaint_classifier
from app.ai.interfaces import ClassificationResult, RiskAssessment
from app.models.category import Category
from app.models.complaint import Complaint
from app.models.entity import Entity
from app.schemas.ai import ClassificationOutput, ComplaintAnalysisResponse
from app.services.entity_service import ENTITY_DISCLAIMER, to_entity_response
from app.services.risk_service import to_risk_response

AI_DISCLAIMER = (
    "AI-generated classification is an investigative assistance recommendation only. "
    "It is not a legal conclusion and should be reviewed by authorized personnel."
)


def build_classification_text(complaint: Complaint) -> str:
    """Build classifier input from complaint fields without fabricating facts."""

    parts: list[str] = [complaint.title, complaint.description]
    optional_values = [
        complaint.incident_type,
        complaint.url,
        complaint.upi_id,
        complaint.transaction_id,
    ]
    parts.extend(value for value in optional_values if value)
    if complaint.amount_lost is not None:
        parts.append(f"Reported financial loss amount {complaint.amount_lost}")
    for item in (complaint.extra_metadata or {}).get("ocr_texts", []):
        text = item.get("text") if isinstance(item, dict) else None
        if text:
            parts.append(f"OCR evidence text: {text}")
    return "\n".join(parts)


def classify_complaint_text(text: str) -> ClassificationResult:
    """Classify raw complaint text using the configured baseline classifier."""

    return get_complaint_classifier().predict(text)


def classify_and_store_complaint(db: Session, *, complaint: Complaint) -> ClassificationResult:
    """Run classification and persist category fields on a complaint."""

    result = classify_complaint_text(build_classification_text(complaint))

    complaint.category = result.category
    complaint.subcategory = result.subcategory
    complaint.classification_confidence = result.confidence
    complaint.analysis_version = result.model_name

    if result.category != UNKNOWN_CATEGORY:
        category = db.scalar(select(Category).where(Category.name == result.category))
        complaint.category_id = category.id if category else None
    else:
        complaint.category_id = None

    existing_metadata = dict(complaint.extra_metadata or {})
    existing_metadata["classification"] = {
        "model_name": result.model_name,
        "threshold": result.threshold,
        "is_confident": result.is_confident,
        "disclaimer": AI_DISCLAIMER,
    }
    complaint.extra_metadata = existing_metadata

    db.add(complaint)
    db.flush()
    return result


def to_analysis_response(
    complaint: Complaint,
    result: ClassificationResult,
    entities: list[Entity] | None,
    risk: RiskAssessment,
) -> ComplaintAnalysisResponse:
    """Create an API response for complaint AI analysis."""

    return ComplaintAnalysisResponse(
        complaint_id=complaint.id,
        case_number=complaint.case_number,
        classification=ClassificationOutput(
            category=result.category,
            subcategory=result.subcategory,
            confidence=result.confidence,
            is_confident=result.is_confident,
            model_name=result.model_name,
            threshold=result.threshold,
        ),
        entities=[to_entity_response(entity) for entity in (entities or [])],
        risk=to_risk_response(risk),
        disclaimer=AI_DISCLAIMER,
        entity_disclaimer=ENTITY_DISCLAIMER,
    )
