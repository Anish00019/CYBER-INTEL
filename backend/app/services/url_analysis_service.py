"""URL analysis persistence and response helpers."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.url_analyzer import get_url_analyzer
from app.models.complaint import Complaint
from app.models.entity import Entity
from app.models.url_analysis import UrlAnalysis
from app.schemas.url_analysis import UrlAnalysisResponse
from app.services.entity_service import list_entities_for_complaint


def analyze_and_store_urls(
    db: Session,
    *,
    complaint: Complaint,
    entities: list[Entity] | None = None,
) -> list[UrlAnalysis]:
    """Analyze URLs from complaint fields/entities and replace previous rows."""

    entity_rows = entities if entities is not None else list_entities_for_complaint(db, complaint_id=complaint.id)
    urls = _collect_urls(complaint, entity_rows)

    db.execute(delete(UrlAnalysis).where(UrlAnalysis.complaint_id == complaint.id))

    analyzer = get_url_analyzer()
    rows: list[UrlAnalysis] = []
    for url in urls:
        result = analyzer.analyze(url)
        row = UrlAnalysis(
            complaint_id=complaint.id,
            url=result.url,
            risk=result.risk,
            score=result.score,
            indicators=result.indicators,
            analyzer_version=result.analyzer_version,
        )
        db.add(row)
        rows.append(row)

    db.flush()
    return rows


def list_url_analysis_for_complaint(db: Session, *, complaint_id: UUID) -> list[UrlAnalysis]:
    """Return URL analysis rows for a complaint."""

    return list(
        db.scalars(
            select(UrlAnalysis)
            .where(UrlAnalysis.complaint_id == complaint_id)
            .order_by(UrlAnalysis.created_at.desc())
        ).all()
    )


def to_url_analysis_response(row: UrlAnalysis) -> UrlAnalysisResponse:
    """Convert ORM URL analysis to API response."""

    return UrlAnalysisResponse(
        id=row.id,
        complaint_id=row.complaint_id,
        url=row.url,
        risk=row.risk,
        score=row.score,
        indicators=row.indicators,
        analyzer_version=row.analyzer_version,
        created_at=row.created_at,
    )


def _collect_urls(complaint: Complaint, entities: list[Entity]) -> list[str]:
    seen: set[str] = set()
    urls: list[str] = []

    def add_url(value: str | None) -> None:
        if not value:
            return
        normalized = value.strip()
        if not normalized or normalized in seen:
            return
        seen.add(normalized)
        urls.append(normalized)

    add_url(complaint.url)
    for entity in entities:
        if entity.entity_type == "URL":
            add_url(entity.value)
    return urls
