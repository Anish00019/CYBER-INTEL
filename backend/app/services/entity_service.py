"""Entity extraction persistence and response helpers."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.interfaces import ExtractedEntity
from app.ai.ner import get_entity_extractor
from app.models.complaint import Complaint
from app.models.entity import Entity
from app.schemas.entity import EntityResponse

ENTITY_DISCLAIMER = (
    "Extracted entities are AI/rule-assisted investigative indicators only. "
    "They may contain false positives and should be reviewed by authorized personnel."
)

MANAGED_ENTITY_SOURCES = {"RULES", "SPACY"}


def build_entity_text(complaint: Complaint) -> str:
    """Build entity-extraction text from complaint details and structured fields."""

    parts = [complaint.title, complaint.description]
    if complaint.incident_type:
        parts.append(f"Incident type: {complaint.incident_type}")
    if complaint.amount_lost is not None:
        amount = _format_decimal(complaint.amount_lost)
        parts.append(f"Amount lost: ₹{amount}")
    if complaint.phone_number:
        parts.append(f"Phone number: {complaint.phone_number}")
    if complaint.email:
        parts.append(f"Email: {complaint.email}")
    if complaint.url:
        parts.append(f"URL: {complaint.url}")
    if complaint.upi_id:
        parts.append(f"UPI ID: {complaint.upi_id}")
    if complaint.transaction_id:
        parts.append(f"Transaction ID: {complaint.transaction_id}")
    if complaint.incident_date:
        parts.append(f"Incident date: {complaint.incident_date.date().isoformat()}")
    for item in (complaint.extra_metadata or {}).get("ocr_texts", []):
        text = item.get("text") if isinstance(item, dict) else None
        if text:
            parts.append(f"OCR evidence text: {text}")
    return "\n".join(part for part in parts if part)


def extract_entities_from_text(text: str) -> list[ExtractedEntity]:
    """Extract entities from arbitrary text without persisting them."""

    return get_entity_extractor().extract(text)


def extract_and_store_entities(db: Session, *, complaint: Complaint) -> list[Entity]:
    """Extract entities for a complaint and replace prior managed NER rows."""

    db.execute(
        delete(Entity).where(
            Entity.complaint_id == complaint.id,
            Entity.source.in_(MANAGED_ENTITY_SOURCES),
        )
    )

    extracted = extract_entities_from_text(build_entity_text(complaint))
    entities: list[Entity] = []
    for item in extracted:
        entity = Entity(
            complaint_id=complaint.id,
            entity_type=item.type,
            value=item.value,
            normalized_value=item.normalized_value,
            confidence=item.confidence,
            source=item.source,
            start_char=item.start_char,
            end_char=item.end_char,
        )
        db.add(entity)
        entities.append(entity)

    db.flush()
    return entities


def list_entities_for_complaint(db: Session, *, complaint_id: UUID) -> list[Entity]:
    """Return extracted entities for a complaint in display order."""

    return list(
        db.scalars(
            select(Entity)
            .where(Entity.complaint_id == complaint_id)
            .order_by(Entity.entity_type.asc(), Entity.created_at.asc())
        ).all()
    )


def to_entity_response(entity: Entity) -> EntityResponse:
    """Convert an ORM entity row to an API response."""

    return EntityResponse(
        id=entity.id,
        complaint_id=entity.complaint_id,
        type=entity.entity_type,
        value=entity.value,
        normalized_value=entity.normalized_value,
        confidence=entity.confidence,
        source=entity.source,
        start_char=entity.start_char,
        end_char=entity.end_char,
        created_at=entity.created_at,
    )


def _format_decimal(value: Decimal) -> str:
    return format(value, "f")
