"""Secure evidence upload and metadata services."""

from pathlib import Path
from uuid import UUID
import hashlib
import secrets

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.complaint import Complaint
from app.models.evidence import Evidence
from app.models.user import User
from app.utils.file_validation import (
    FileValidationError,
    validate_content_type,
    validate_extension,
    validate_file_signature,
)
from app.utils.secure_filename import sanitize_filename

CHUNK_SIZE_BYTES = 1024 * 1024
REPO_ROOT = Path(__file__).resolve().parents[3]


def _resolve_upload_dir() -> Path:
    """Resolve and create the configured upload directory inside the workspace."""

    settings = get_settings()
    upload_dir = Path(settings.upload_dir)
    if not upload_dir.is_absolute():
        upload_dir = REPO_ROOT / upload_dir
    upload_dir = upload_dir.resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def store_evidence_file(
    db: Session,
    *,
    complaint: Complaint,
    current_user: User,
    upload: UploadFile,
) -> Evidence:
    """Validate and store an uploaded evidence file.

    The file is copied to a non-public storage directory. It is not executed,
    imported, or served as a static asset.
    """

    if not upload.filename:
        raise FileValidationError("Uploaded file must have a filename.")

    safe_original_name = sanitize_filename(upload.filename)
    extension = validate_extension(safe_original_name)
    validate_content_type(upload.content_type)

    settings = get_settings()
    max_size_bytes = settings.max_upload_size_mb * 1024 * 1024
    upload_dir = _resolve_upload_dir()
    stored_filename = f"{complaint.id}_{secrets.token_hex(16)}{extension}"
    storage_path = upload_dir / stored_filename

    sha256 = hashlib.sha256()
    total_size = 0
    first_chunk = upload.file.read(CHUNK_SIZE_BYTES)

    if not first_chunk:
        raise FileValidationError("Uploaded file is empty.")

    validate_file_signature(extension, first_chunk)

    try:
        with storage_path.open("wb") as destination:
            chunk = first_chunk
            while chunk:
                total_size += len(chunk)
                if total_size > max_size_bytes:
                    raise FileValidationError(
                        f"Uploaded file exceeds the maximum size of {settings.max_upload_size_mb} MB."
                    )
                if extension == ".txt":
                    validate_file_signature(extension, chunk)
                sha256.update(chunk)
                destination.write(chunk)
                chunk = upload.file.read(CHUNK_SIZE_BYTES)
    except Exception:
        if storage_path.exists():
            storage_path.unlink()
        raise

    evidence = Evidence(
        complaint_id=complaint.id,
        uploaded_by_id=current_user.id,
        original_filename=safe_original_name,
        stored_filename=stored_filename,
        storage_path=str(storage_path),
        content_type=upload.content_type or "application/octet-stream",
        file_size_bytes=total_size,
        sha256_hash=sha256.hexdigest(),
        ocr_status="NOT_PROCESSED",
    )
    db.add(evidence)
    db.flush()
    return evidence


def list_evidence_for_complaint(db: Session, *, complaint_id: UUID) -> list[Evidence]:
    """Return evidence metadata for a complaint."""

    return list(
        db.scalars(
            select(Evidence).where(Evidence.complaint_id == complaint_id).order_by(Evidence.uploaded_at.desc())
        ).all()
    )
