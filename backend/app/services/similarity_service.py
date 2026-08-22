"""Similarity detection persistence and response helpers."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.ai.similarity import build_similarity_text, get_similarity_engine
from app.core.config import get_settings
from app.models.complaint import Complaint
from app.models.similar_case import SimilarCase
from app.schemas.similarity import SimilarCaseResponse, SimilarCasesResponse


def ensure_complaint_embedding(db: Session, *, complaint: Complaint) -> list[float]:
    """Ensure a complaint has an embedding for the active similarity model."""

    engine = get_similarity_engine()
    if complaint.embedding and complaint.embedding_model == engine.model_name:
        return [float(value) for value in complaint.embedding]

    embedding = engine.embed(build_similarity_text(complaint))
    complaint.embedding = embedding
    complaint.embedding_model = engine.model_name
    db.add(complaint)
    db.flush()
    return embedding


def find_and_store_similar_cases(
    db: Session,
    *,
    complaint: Complaint,
    limit: int = 3,
    threshold: float | None = None,
) -> list[SimilarCase]:
    """Find and persist top potentially related complaints for a source case."""

    settings = get_settings()
    active_threshold = threshold if threshold is not None else settings.similarity_threshold
    engine = get_similarity_engine()
    source_embedding = ensure_complaint_embedding(db, complaint=complaint)

    candidates = list(
        db.scalars(
            select(Complaint)
            .where(Complaint.id != complaint.id)
            .order_by(Complaint.created_at.desc())
            .limit(500)
        ).all()
    )

    scored: list[tuple[Complaint, float, str]] = []
    for candidate in candidates:
        candidate_embedding = ensure_complaint_embedding(db, complaint=candidate)
        score = engine.similarity(source_embedding, candidate_embedding)
        score = _apply_small_context_boost(source=complaint, candidate=candidate, score=score)
        if score >= active_threshold:
            scored.append((candidate, round(score, 4), _explain_similarity(complaint, candidate, score)))

    scored.sort(key=lambda item: item[1], reverse=True)
    scored = scored[:limit]

    db.execute(delete(SimilarCase).where(SimilarCase.source_complaint_id == complaint.id))
    stored: list[SimilarCase] = []
    for candidate, score, explanation in scored:
        similar_case = SimilarCase(
            source_complaint_id=complaint.id,
            related_complaint_id=candidate.id,
            similarity_score=score,
            similarity_method=engine.method_name,
            explanation=explanation,
        )
        db.add(similar_case)
        stored.append(similar_case)

    existing_metadata = dict(complaint.extra_metadata or {})
    existing_metadata["similarity"] = {
        "method": engine.method_name,
        "embedding_model": engine.model_name,
        "threshold": active_threshold,
        "match_count": len(stored),
        "disclaimer": "similar cases are potential relationships only",
    }
    complaint.extra_metadata = existing_metadata
    db.add(complaint)
    db.flush()
    return stored


def get_similar_case_pairs(db: Session, *, complaint_id: UUID) -> list[tuple[SimilarCase, Complaint]]:
    """Return stored similar cases with related complaint details."""

    return list(
        db.execute(
            select(SimilarCase, Complaint)
            .join(Complaint, SimilarCase.related_complaint_id == Complaint.id)
            .where(SimilarCase.source_complaint_id == complaint_id)
            .order_by(SimilarCase.similarity_score.desc())
        ).all()
    )


def get_or_refresh_similar_cases(
    db: Session,
    *,
    complaint: Complaint,
    limit: int = 3,
    refresh: bool = False,
) -> list[tuple[SimilarCase, Complaint]]:
    """Return stored similar cases, optionally refreshing them first."""

    if refresh or not get_similar_case_pairs(db, complaint_id=complaint.id):
        find_and_store_similar_cases(db, complaint=complaint, limit=limit)
    return get_similar_case_pairs(db, complaint_id=complaint.id)[:limit]


def to_similar_cases_response(
    *,
    pairs: list[tuple[SimilarCase, Complaint]],
) -> SimilarCasesResponse:
    """Convert similar-case rows to API response."""

    settings = get_settings()
    engine = get_similarity_engine()
    return SimilarCasesResponse(
        threshold=settings.similarity_threshold,
        method=engine.method_name,
        embedding_model=engine.model_name,
        items=[
            SimilarCaseResponse(
                complaint_id=complaint.id,
                case_number=complaint.case_number,
                title=complaint.title,
                status=complaint.status,
                category=complaint.category,
                risk_level=complaint.risk_level,
                similarity_score=similar_case.similarity_score,
                similarity_percentage=int(round(similar_case.similarity_score * 100)),
                explanation=similar_case.explanation,
                created_at=similar_case.created_at,
            )
            for similar_case, complaint in pairs
        ],
    )


def _apply_small_context_boost(*, source: Complaint, candidate: Complaint, score: float) -> float:
    """Add small transparent boosts for matching category/context.

    The embedding similarity remains the main signal. Boosts are intentionally
    capped so cases are still only labeled as potential relationships.
    """

    boosted = score
    if source.category and candidate.category and source.category == candidate.category:
        boosted += 0.05
    if source.incident_type and candidate.incident_type and source.incident_type == candidate.incident_type:
        boosted += 0.03
    if bool(source.amount_lost) and bool(candidate.amount_lost):
        boosted += 0.02
    return max(0.0, min(1.0, boosted))


def _explain_similarity(source: Complaint, candidate: Complaint, score: float) -> str:
    reasons: list[str] = [f"Embedding cosine similarity {score:.2f}"]
    if source.category and candidate.category and source.category == candidate.category:
        reasons.append(f"same AI-assisted category: {source.category}")
    if source.incident_type and candidate.incident_type and source.incident_type == candidate.incident_type:
        reasons.append("same reported incident type")
    if bool(source.amount_lost) and bool(candidate.amount_lost):
        reasons.append("both mention financial loss")
    return "; ".join(reasons)
