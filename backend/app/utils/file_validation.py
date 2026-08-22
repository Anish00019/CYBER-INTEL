"""Evidence file validation utilities."""

from pathlib import Path

ALLOWED_EVIDENCE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".txt"}
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "application/pdf",
    "text/plain",
}


class FileValidationError(Exception):
    """Raised when an evidence file fails validation."""


def validate_extension(filename: str) -> str:
    """Validate and return a lowercase file extension."""

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EVIDENCE_EXTENSIONS:
        raise FileValidationError("Unsupported file type. Allowed types: JPG, PNG, PDF, TXT.")
    return extension


def validate_content_type(content_type: str | None) -> None:
    """Validate declared MIME content type."""

    if content_type not in ALLOWED_CONTENT_TYPES:
        raise FileValidationError("Unsupported file content type. Allowed types: JPG, PNG, PDF, TXT.")


def validate_file_signature(extension: str, first_bytes: bytes) -> None:
    """Validate lightweight file signatures without executing or parsing files."""

    if extension in {".jpg", ".jpeg"} and not first_bytes.startswith(b"\xff\xd8\xff"):
        raise FileValidationError("Uploaded file does not match JPEG signature.")

    if extension == ".png" and not first_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise FileValidationError("Uploaded file does not match PNG signature.")

    if extension == ".pdf" and not first_bytes.startswith(b"%PDF-"):
        raise FileValidationError("Uploaded file does not match PDF signature.")

    if extension == ".txt":
        if b"\x00" in first_bytes:
            raise FileValidationError("Text evidence must not contain binary null bytes.")
        try:
            first_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise FileValidationError("Text evidence must be UTF-8 encoded.") from exc
