"""Optional local OCR integration for evidence files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings

OCR_INSTALL_MESSAGE = (
    "OCR is optional. Set ENABLE_OCR=true and install Tesseract OCR. "
    "On Windows, install UB-Mannheim Tesseract and set TESSERACT_CMD if needed."
)


@dataclass(frozen=True)
class OCRResult:
    """OCR processing result."""

    status: str
    extracted_text: str | None
    message: str
    engine: str = "tesseract-local"


class LocalOCRService:
    """Local OCR service using pytesseract when enabled."""

    def extract_text(self, *, file_path: str, content_type: str) -> OCRResult:
        settings = get_settings()
        if not settings.enable_ocr:
            return OCRResult(status="UNAVAILABLE", extracted_text=None, message=OCR_INSTALL_MESSAGE)

        path = Path(file_path)
        if not path.exists() or not path.is_file():
            return OCRResult(status="FAILED", extracted_text=None, message="Evidence file was not found in secure storage.")

        if content_type == "text/plain":
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
                return OCRResult(status="COMPLETED", extracted_text=text.strip(), message="Text evidence read successfully.")
            except OSError as exc:
                return OCRResult(status="FAILED", extracted_text=None, message=f"Unable to read text evidence: {exc}")

        if content_type not in {"image/jpeg", "image/png"}:
            return OCRResult(
                status="UNSUPPORTED",
                extracted_text=None,
                message="OCR currently supports JPG and PNG screenshots. PDF OCR can be added with a local PDF rendering dependency.",
            )

        try:
            from PIL import Image
            import pytesseract
        except Exception:
            return OCRResult(status="UNAVAILABLE", extracted_text=None, message=OCR_INSTALL_MESSAGE)

        if settings.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd

        try:
            with Image.open(path) as image:
                text = pytesseract.image_to_string(image)
            return OCRResult(status="COMPLETED", extracted_text=text.strip(), message="OCR completed successfully.")
        except Exception as exc:
            return OCRResult(status="FAILED", extracted_text=None, message=f"OCR failed: {exc}")


def get_ocr_service() -> LocalOCRService:
    """Return local OCR service."""

    return LocalOCRService()
