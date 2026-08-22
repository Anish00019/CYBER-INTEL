"""Complaint creation and management endpoints."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models.evidence import Evidence
from app.models.user import User
from app.schemas.ai import ComplaintAnalysisResponse
from app.schemas.case_management import (
    AssignmentListResponse,
    AssignmentRequest,
    AssignmentResponse,
    NoteCreateRequest,
    NoteListResponse,
    NoteResponse,
    StatusChangeRequest,
)
from app.schemas.complaint import ComplaintCreate, ComplaintListResponse, ComplaintResponse, ComplaintUpdate
from app.schemas.evidence import EvidenceListResponse, EvidenceResponse
from app.schemas.entity import EntityListResponse
from app.schemas.ocr import OCRResponse
from app.schemas.risk import RiskResponse
from app.schemas.similarity import SimilarCasesResponse
from app.schemas.url_analysis import UrlAnalysisListResponse
from app.services.ai_analysis_service import classify_and_store_complaint, to_analysis_response
from app.services.audit_service import AuditAction, record_audit_log
from app.services.case_management_service import (
    InvestigatorNotFoundError,
    add_case_note,
    assign_case,
    can_manage_internal_case,
    change_case_status,
    list_assignments_for_complaint,
    list_notes_for_complaint,
    to_assignment_response,
    to_note_response,
)
from app.services.entity_service import (
    ENTITY_DISCLAIMER,
    extract_and_store_entities,
    list_entities_for_complaint,
    to_entity_response,
)
from app.services.risk_service import calculate_and_store_risk, to_risk_response
from app.services.similarity_service import (
    find_and_store_similar_cases,
    get_or_refresh_similar_cases,
    to_similar_cases_response,
)
from app.services.url_analysis_service import (
    analyze_and_store_urls,
    list_url_analysis_for_complaint,
    to_url_analysis_response,
)
from app.services.complaint_service import (
    ComplaintAccessError,
    ComplaintNotFoundError,
    ComplaintUpdateError,
    create_complaint,
    delete_complaint,
    get_authorized_complaint,
    get_complaint_by_id,
    list_complaints,
    update_complaint,
    user_role_name,
)
from app.services.evidence_service import list_evidence_for_complaint, store_evidence_file
from app.services.ocr_service import process_evidence_ocr
from app.utils.file_validation import FileValidationError

router = APIRouter(prefix="/complaints", tags=["complaints"])


def _not_found_error() -> HTTPException:
    """Return a generic not-found error to avoid leaking inaccessible cases."""

    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "COMPLAINT_NOT_FOUND", "message": "Complaint not found."},
    )


def _access_error(message: str = "You do not have permission to perform this action.") -> HTTPException:
    """Return a structured authorization error."""

    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": "COMPLAINT_ACCESS_DENIED", "message": message},
    )


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def create_complaint_endpoint(
    payload: ComplaintCreate,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ComplaintResponse:
    """Create a new cybercrime complaint and run baseline AI analysis.

    Step 12 performs classification, entity extraction, transparent risk scoring,
    potentially related case detection, and local defensive URL analysis.
    """

    try:
        complaint = create_complaint(db, current_user=current_user, payload=payload)
        classification = classify_and_store_complaint(db, complaint=complaint)
        entities = extract_and_store_entities(db, complaint=complaint)
        url_rows = analyze_and_store_urls(db, complaint=complaint, entities=entities)
        risk = calculate_and_store_risk(db, complaint=complaint, entities=entities)
        similar_cases = find_and_store_similar_cases(db, complaint=complaint)
        record_audit_log(
            db,
            action=AuditAction.COMPLAINT_CREATED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "classification_category": classification.category,
                "classification_confidence": classification.confidence,
                "classification_model": classification.model_name,
                "entity_count": len(entities),
                "risk_score": risk.score,
                "risk_level": risk.level,
                "url_count": len(url_rows),
                "similar_case_count": len(similar_cases),
                "ai_disclaimer": "classification, entities, risk, and similarity are assistance recommendations only",
            },
        )
        db.commit()
        db.refresh(complaint)
        return ComplaintResponse.model_validate(complaint)
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "COMPLAINT_CREATE_FAILED", "message": str(exc)},
        )


@router.get("", response_model=ComplaintListResponse)
def list_complaints_endpoint(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    status_filter: str | None = Query(default=None, alias="status"),
    category: str | None = None,
    risk_level: str | None = None,
    q: str | None = Query(default=None, min_length=2, max_length=200),
    assigned_investigator_id: UUID | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> ComplaintListResponse:
    """List complaints visible to the authenticated user."""

    items, total = list_complaints(
        db,
        current_user=current_user,
        status=status_filter,
        category=category,
        risk_level=risk_level,
        q=q,
        assigned_investigator_id=assigned_investigator_id,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return ComplaintListResponse(
        items=[ComplaintResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{complaint_id}", response_model=ComplaintResponse)
def get_complaint_endpoint(
    complaint_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ComplaintResponse:
    """Get a complaint by ID when authorized."""

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
    except (ComplaintNotFoundError, ComplaintAccessError):
        raise _not_found_error()

    if user_role_name(current_user) != "CITIZEN":
        record_audit_log(
            db,
            action=AuditAction.CASE_VIEWED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={"case_number": complaint.case_number, "role": user_role_name(current_user)},
        )
        db.commit()
        db.refresh(complaint)

    return ComplaintResponse.model_validate(complaint)


@router.post("/{complaint_id}/analyze", response_model=ComplaintAnalysisResponse)
def analyze_complaint_endpoint(
    complaint_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ComplaintAnalysisResponse:
    """Run baseline AI classification for an authorized complaint.

    The response is an assistance recommendation only, not a legal conclusion.
    """

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        classification = classify_and_store_complaint(db, complaint=complaint)
        entities = extract_and_store_entities(db, complaint=complaint)
        url_rows = analyze_and_store_urls(db, complaint=complaint, entities=entities)
        risk = calculate_and_store_risk(db, complaint=complaint, entities=entities)
        similar_cases = find_and_store_similar_cases(db, complaint=complaint)
        record_audit_log(
            db,
            action=AuditAction.AI_CLASSIFICATION_RUN,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "classification_category": classification.category,
                "classification_subcategory": classification.subcategory,
                "classification_confidence": classification.confidence,
                "classification_model": classification.model_name,
                "is_confident": classification.is_confident,
                "entity_count": len(entities),
                "risk_score": risk.score,
                "risk_level": risk.level,
                "url_count": len(url_rows),
                "similar_case_count": len(similar_cases),
                "ai_disclaimer": "classification, entities, risk, and similarity are assistance recommendations only",
            },
        )
        db.commit()
        db.refresh(complaint)
        return to_analysis_response(complaint, classification, entities, risk)
    except (ComplaintNotFoundError, ComplaintAccessError):
        db.rollback()
        raise _not_found_error()


@router.get("/{complaint_id}/entities", response_model=EntityListResponse)
def list_entities_endpoint(
    complaint_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> EntityListResponse:
    """List extracted entities for an authorized complaint."""

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        entities = list_entities_for_complaint(db, complaint_id=complaint.id)
    except (ComplaintNotFoundError, ComplaintAccessError):
        raise _not_found_error()

    return EntityListResponse(
        entities=[to_entity_response(entity) for entity in entities],
        disclaimer=ENTITY_DISCLAIMER,
    )


@router.get("/{complaint_id}/risk", response_model=RiskResponse)
def get_risk_endpoint(
    complaint_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> RiskResponse:
    """Return transparent risk assessment for an authorized complaint.

    If a legacy or imported complaint does not yet have risk fields, the endpoint
    calculates and stores them using the current transparent rules.
    """

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        risk = calculate_and_store_risk(db, complaint=complaint)
        db.commit()
        db.refresh(complaint)
    except (ComplaintNotFoundError, ComplaintAccessError):
        db.rollback()
        raise _not_found_error()

    return to_risk_response(risk)


@router.get("/{complaint_id}/url-analysis", response_model=UrlAnalysisListResponse)
def get_url_analysis_endpoint(
    complaint_id: UUID,
    refresh: bool = Query(default=False),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UrlAnalysisListResponse:
    """Return local defensive URL analysis for an authorized complaint."""

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        rows = list_url_analysis_for_complaint(db, complaint_id=complaint.id)
        if refresh or (complaint.url and not rows):
            rows = analyze_and_store_urls(db, complaint=complaint)
            db.commit()
    except (ComplaintNotFoundError, ComplaintAccessError):
        db.rollback()
        raise _not_found_error()

    return UrlAnalysisListResponse(items=[to_url_analysis_response(row) for row in rows])


@router.get("/{complaint_id}/similar", response_model=SimilarCasesResponse)
def get_similar_cases_endpoint(
    complaint_id: UUID,
    request: Request,
    refresh: bool = Query(default=False),
    limit: int = Query(default=3, ge=1, le=10),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> SimilarCasesResponse:
    """Return AI-detected potentially related complaints.

    These are potential relationships only and do not confirm that cases are
    legally or criminally connected.
    """

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        pairs = get_or_refresh_similar_cases(db, complaint=complaint, limit=limit, refresh=refresh)
        record_audit_log(
            db,
            action=AuditAction.SIMILARITY_DETECTION_RUN,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "match_count": len(pairs),
                "refresh": refresh,
                "ai_disclaimer": "similarity indicates potential relationships only",
            },
        )
        db.commit()
    except (ComplaintNotFoundError, ComplaintAccessError):
        db.rollback()
        raise _not_found_error()

    return to_similar_cases_response(pairs=pairs)


@router.post("/{complaint_id}/assign", response_model=AssignmentResponse)
def assign_case_endpoint(
    complaint_id: UUID,
    payload: AssignmentRequest,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> AssignmentResponse:
    """Assign or reassign a complaint to an investigator and/or queue.

    Only admins can assign cases. Existing active assignments are closed and a
    new active assignment row is created.
    """

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        assignment = assign_case(
            db,
            complaint=complaint,
            assigned_by=current_user,
            investigator_id=payload.investigator_id,
            queue_name=payload.queue_name,
            reason=payload.reason,
        )
        record_audit_log(
            db,
            action=AuditAction.CASE_ASSIGNED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "investigator_id": str(payload.investigator_id) if payload.investigator_id else None,
                "queue_name": payload.queue_name,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(complaint)
        db.refresh(assignment)
        return to_assignment_response(assignment, complaint)
    except ComplaintNotFoundError:
        db.rollback()
        raise _not_found_error()
    except InvestigatorNotFoundError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_INVESTIGATOR", "message": str(exc)},
        )
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))


@router.get("/{complaint_id}/assignments", response_model=AssignmentListResponse)
def list_assignments_endpoint(
    complaint_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> AssignmentListResponse:
    """List assignment history for admins or assigned investigators."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        if not can_manage_internal_case(db, complaint=complaint, current_user=current_user):
            raise ComplaintAccessError("You are not authorized to view assignment history for this case.")
        assignments = list_assignments_for_complaint(db, complaint_id=complaint.id)
        return AssignmentListResponse(
            items=[to_assignment_response(assignment, complaint) for assignment in assignments]
        )
    except ComplaintNotFoundError:
        raise _not_found_error()
    except ComplaintAccessError as exc:
        raise _access_error(str(exc))


@router.post("/{complaint_id}/notes", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def add_note_endpoint(
    complaint_id: UUID,
    payload: NoteCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> NoteResponse:
    """Add an internal investigator/admin note to a case."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        note = add_case_note(
            db,
            complaint=complaint,
            author=current_user,
            note_text=payload.note_text,
            is_internal=payload.is_internal,
        )
        record_audit_log(
            db,
            action=AuditAction.NOTE_ADDED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={"case_number": complaint.case_number, "is_internal": payload.is_internal},
        )
        db.commit()
        db.refresh(note)
        return to_note_response(note)
    except ComplaintNotFoundError:
        db.rollback()
        raise _not_found_error()
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))


@router.get("/{complaint_id}/notes", response_model=NoteListResponse)
def list_notes_endpoint(
    complaint_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> NoteListResponse:
    """List internal notes for admins or assigned investigators."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        notes = list_notes_for_complaint(db, complaint=complaint, current_user=current_user)
        return NoteListResponse(items=[to_note_response(note) for note in notes])
    except ComplaintNotFoundError:
        raise _not_found_error()
    except ComplaintAccessError as exc:
        raise _access_error(str(exc))


@router.post("/{complaint_id}/status", response_model=ComplaintResponse)
def change_status_endpoint(
    complaint_id: UUID,
    payload: StatusChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ComplaintResponse:
    """Change case status, optionally adding an internal note."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        before_status = complaint.status
        complaint = change_case_status(
            db,
            complaint=complaint,
            current_user=current_user,
            new_status=payload.status,
        )
        if payload.note_text:
            add_case_note(
                db,
                complaint=complaint,
                author=current_user,
                note_text=payload.note_text,
                is_internal=True,
            )
        record_audit_log(
            db,
            action=AuditAction.STATUS_CHANGED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "before_status": before_status,
                "after_status": complaint.status,
                "note_added": bool(payload.note_text),
            },
        )
        db.commit()
        db.refresh(complaint)
        return ComplaintResponse.model_validate(complaint)
    except ComplaintNotFoundError:
        db.rollback()
        raise _not_found_error()
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))
    except ComplaintUpdateError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "STATUS_CHANGE_REJECTED", "message": str(exc)},
        )


@router.put("/{complaint_id}", response_model=ComplaintResponse)
def update_complaint_endpoint(
    complaint_id: UUID,
    payload: ComplaintUpdate,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ComplaintResponse:
    """Update complaint details or status according to role rules."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        before_status = complaint.status
        updated_fields = sorted(payload.model_dump(exclude_unset=True).keys())
        complaint = update_complaint(db, complaint=complaint, current_user=current_user, payload=payload)
        classification_fields = {
            "title",
            "description",
            "incident_type",
            "amount_lost",
            "url",
            "upi_id",
            "transaction_id",
        }
        classification = None
        entities = None
        risk = None
        if classification_fields.intersection(updated_fields):
            classification = classify_and_store_complaint(db, complaint=complaint)
            entities = extract_and_store_entities(db, complaint=complaint)
            url_rows = analyze_and_store_urls(db, complaint=complaint, entities=entities)
            risk = calculate_and_store_risk(db, complaint=complaint, entities=entities)
            similar_cases = find_and_store_similar_cases(db, complaint=complaint)
        record_audit_log(
            db,
            action=AuditAction.COMPLAINT_UPDATED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "before_status": before_status,
                "after_status": complaint.status,
                "updated_fields": updated_fields,
                "classification_rerun": classification is not None,
                "classification_category": classification.category if classification else None,
                "classification_confidence": classification.confidence if classification else None,
                "entity_count": len(entities) if entities is not None else None,
                "risk_score": risk.score if risk else None,
                "risk_level": risk.level if risk else None,
                "url_count": len(url_rows) if classification else None,
                "similar_case_count": len(similar_cases) if classification else None,
            },
        )
        db.commit()
        db.refresh(complaint)
        return ComplaintResponse.model_validate(complaint)
    except ComplaintNotFoundError:
        db.rollback()
        raise _not_found_error()
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))
    except ComplaintUpdateError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "COMPLAINT_UPDATE_REJECTED", "message": str(exc)},
        )


@router.delete("/{complaint_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_complaint_endpoint(
    complaint_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a complaint when authorized."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        case_number = complaint.case_number
        record_audit_log(
            db,
            action=AuditAction.COMPLAINT_DELETED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={"case_number": case_number},
        )
        delete_complaint(db, complaint=complaint, current_user=current_user)
        db.commit()
    except ComplaintNotFoundError:
        db.rollback()
        raise _not_found_error()
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))
    except ComplaintUpdateError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "COMPLAINT_DELETE_REJECTED", "message": str(exc)},
        )


@router.post("/{complaint_id}/evidence", response_model=EvidenceResponse, status_code=status.HTTP_201_CREATED)
def upload_evidence_endpoint(
    complaint_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> EvidenceResponse:
    """Upload validated evidence for an authorized complaint.

    Allowed file types are JPG, PNG, PDF, and TXT. Files are stored in a
    non-public directory and only metadata is returned.
    """

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        evidence = store_evidence_file(db, complaint=complaint, current_user=current_user, upload=file)
        record_audit_log(
            db,
            action=AuditAction.EVIDENCE_UPLOADED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "original_filename": evidence.original_filename,
                "content_type": evidence.content_type,
                "file_size_bytes": evidence.file_size_bytes,
            },
        )
        db.commit()
        db.refresh(evidence)
        return EvidenceResponse.model_validate(evidence)
    except (ComplaintNotFoundError, ComplaintAccessError):
        db.rollback()
        raise _not_found_error()
    except FileValidationError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_EVIDENCE_FILE", "message": str(exc)},
        )


@router.post("/{complaint_id}/evidence/{evidence_id}/ocr", response_model=OCRResponse)
def process_evidence_ocr_endpoint(
    complaint_id: UUID,
    evidence_id: UUID,
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> OCRResponse:
    """Run optional local OCR for evidence and refresh downstream analysis when text is extracted."""

    try:
        complaint = get_complaint_by_id(db, complaint_id)
        if not can_manage_internal_case(db, complaint=complaint, current_user=current_user):
            raise ComplaintAccessError("Only admins or assigned investigators can process OCR for evidence.")
        evidence = db.get(Evidence, evidence_id)
        if evidence is None or evidence.complaint_id != complaint.id:
            raise ComplaintNotFoundError("Evidence not found.")

        evidence, analysis_refreshed, ocr_status, extracted_text, message = process_evidence_ocr(
            complaint=complaint,
            evidence=evidence,
        )
        if analysis_refreshed:
            classification = classify_and_store_complaint(db, complaint=complaint)
            entities = extract_and_store_entities(db, complaint=complaint)
            analyze_and_store_urls(db, complaint=complaint, entities=entities)
            calculate_and_store_risk(db, complaint=complaint, entities=entities)
            find_and_store_similar_cases(db, complaint=complaint)
            metadata = {"classification_category": classification.category, "analysis_refreshed": True}
        else:
            metadata = {"analysis_refreshed": False}

        record_audit_log(
            db,
            action=AuditAction.EVIDENCE_OCR_PROCESSED,
            user_id=current_user.id,
            complaint_id=complaint.id,
            request=request,
            metadata={
                "case_number": complaint.case_number,
                "evidence_id": str(evidence.id),
                "ocr_status": ocr_status,
                "message": message,
                **metadata,
            },
        )
        db.add(evidence)
        db.add(complaint)
        db.commit()
        db.refresh(evidence)
        return OCRResponse(
            evidence_id=evidence.id,
            complaint_id=complaint.id,
            status=ocr_status,
            extracted_text=extracted_text,
            message=message,
            engine="tesseract-local",
            analysis_refreshed=analysis_refreshed,
        )
    except ComplaintNotFoundError:
        db.rollback()
        raise _not_found_error()
    except ComplaintAccessError as exc:
        db.rollback()
        raise _access_error(str(exc))


@router.get("/{complaint_id}/evidence", response_model=EvidenceListResponse)
def list_evidence_endpoint(
    complaint_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> EvidenceListResponse:
    """List evidence metadata for an authorized complaint."""

    try:
        complaint = get_authorized_complaint(db, complaint_id=complaint_id, current_user=current_user)
        evidence_items = list_evidence_for_complaint(db, complaint_id=complaint.id)
    except (ComplaintNotFoundError, ComplaintAccessError):
        raise _not_found_error()

    return EvidenceListResponse(items=[EvidenceResponse.model_validate(item) for item in evidence_items])
