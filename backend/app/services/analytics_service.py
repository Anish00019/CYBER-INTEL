"""Dashboard analytics service.

Analytics are derived from database records visible to the current authenticated
user. No synthetic chart data is generated here.
"""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.complaint import Complaint
from app.models.similar_case import SimilarCase
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    DistributionPoint,
    DistributionResponse,
    RelatedCaseCluster,
    TrendsResponse,
    TrendPoint,
)
from app.services.complaint_service import list_complaints

MAX_ANALYTICS_ROWS = 10_000
RESOLVED_STATUSES = {"RESOLVED", "CLOSED"}


def build_analytics_overview(
    db: Session,
    *,
    current_user: User,
    status: str | None = None,
    category: str | None = None,
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> AnalyticsOverviewResponse:
    """Build a full dashboard overview for the visible complaint scope."""

    complaints = _visible_filtered_complaints(
        db,
        current_user=current_user,
        status=status,
        category=category,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
    )

    total = len(complaints)
    new_cases = sum(1 for complaint in complaints if complaint.status == "NEW")
    resolved_cases = sum(1 for complaint in complaints if complaint.status in RESOLVED_STATUSES)
    pending_cases = total - resolved_cases
    high_risk_cases = sum(1 for complaint in complaints if complaint.risk_level == "HIGH")
    critical_cases = sum(1 for complaint in complaints if complaint.risk_level == "CRITICAL")

    return AnalyticsOverviewResponse(
        total_complaints=total,
        new_complaints=new_cases,
        pending_cases=pending_cases,
        high_risk_cases=high_risk_cases,
        critical_cases=critical_cases,
        resolved_cases=resolved_cases,
        category_distribution=_distribution(
            complaint.category or "Unclassified" for complaint in complaints
        ),
        risk_distribution=_distribution(
            complaint.risk_level or "Not Scored" for complaint in complaints
        ),
        status_distribution=_distribution(complaint.status for complaint in complaints),
        complaint_trends=_trend_distribution(complaints),
        related_case_clusters=_related_case_clusters(db, complaints),
        generated_at_utc=datetime.now(timezone.utc),
    )


def build_category_distribution(
    db: Session,
    *,
    current_user: User,
    status: str | None = None,
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> DistributionResponse:
    """Return category distribution for visible complaints."""

    complaints = _visible_filtered_complaints(
        db,
        current_user=current_user,
        status=status,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
    )
    items = _distribution(complaint.category or "Unclassified" for complaint in complaints)
    return DistributionResponse(items=items, total=len(complaints), generated_at_utc=datetime.now(timezone.utc))


def build_trends(
    db: Session,
    *,
    current_user: User,
    status: str | None = None,
    category: str | None = None,
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> TrendsResponse:
    """Return daily complaint trend for visible complaints."""

    complaints = _visible_filtered_complaints(
        db,
        current_user=current_user,
        status=status,
        category=category,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
    )
    items = _trend_distribution(complaints)
    return TrendsResponse(items=items, total=len(complaints), generated_at_utc=datetime.now(timezone.utc))


def _visible_filtered_complaints(
    db: Session,
    *,
    current_user: User,
    status: str | None = None,
    category: str | None = None,
    risk_level: str | None = None,
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[Complaint]:
    """Fetch visible complaints using the same role scope as complaint listing."""

    complaints, _ = list_complaints(
        db,
        current_user=current_user,
        status=status,
        category=category,
        risk_level=risk_level,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
        limit=MAX_ANALYTICS_ROWS,
        offset=0,
    )
    return complaints


def _distribution(values) -> list[DistributionPoint]:  # type: ignore[no-untyped-def]
    counter = Counter(value for value in values if value)
    return [
        DistributionPoint(name=name, count=count)
        for name, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    ]


def _trend_distribution(complaints: list[Complaint]) -> list[TrendPoint]:
    counter: Counter[str] = Counter()
    for complaint in complaints:
        created_at = complaint.created_at
        if created_at is None:
            continue
        counter[created_at.date().isoformat()] += 1
    return [TrendPoint(date=date, count=counter[date]) for date in sorted(counter)]


def _related_case_clusters(db: Session, complaints: list[Complaint]) -> list[RelatedCaseCluster]:
    visible_by_id = {complaint.id: complaint for complaint in complaints}
    if not visible_by_id:
        return []

    rows = db.execute(
        select(SimilarCase).where(SimilarCase.source_complaint_id.in_(list(visible_by_id.keys())))
    ).scalars()

    grouped: dict[UUID, list[float]] = defaultdict(list)
    for row in rows:
        grouped[row.source_complaint_id].append(float(row.similarity_score))

    clusters: list[RelatedCaseCluster] = []
    for complaint_id, scores in grouped.items():
        complaint = visible_by_id.get(complaint_id)
        if complaint is None or not scores:
            continue
        clusters.append(
            RelatedCaseCluster(
                complaint_id=complaint.id,
                case_number=complaint.case_number,
                title=complaint.title,
                related_count=len(scores),
                average_similarity=round(sum(scores) / len(scores), 4),
                max_similarity=round(max(scores), 4),
            )
        )

    clusters.sort(key=lambda cluster: (cluster.related_count, cluster.max_similarity), reverse=True)
    return clusters[:8]
