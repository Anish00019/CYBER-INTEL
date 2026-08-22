"""OCR orchestration service."""

from app.ai.ocr import get_ocr_service
from app.models.complaint import Complaint
from app.models.evidence import Evidence


def process_evidence_ocr(*, complaint: Complaint, evidence: Evidence) -> tuple[Evidence, bool, str, str | None, str]:
    """Run OCR/read text for evidence and attach extracted text to complaint metadata.

    Returns evidence, whether downstream analysis should refresh, status, text,
    and message.
    """

    result = get_ocr_service().extract_text(file_path=evidence.storage_path, content_type=evidence.content_type)
    evidence.ocr_status = result.status
    evidence.extracted_text = result.extracted_text

    analysis_refreshed = False
    if result.status == "COMPLETED" and result.extracted_text:
        metadata = dict(complaint.extra_metadata or {})
        ocr_texts = list(metadata.get("ocr_texts") or [])
        entry = {"evidence_id": str(evidence.id), "text": result.extracted_text[:5000]}
        ocr_texts = [item for item in ocr_texts if item.get("evidence_id") != str(evidence.id)]
        ocr_texts.append(entry)
        metadata["ocr_texts"] = ocr_texts
        complaint.extra_metadata = metadata
        analysis_refreshed = True

    return evidence, analysis_refreshed, result.status, result.extracted_text, result.message
