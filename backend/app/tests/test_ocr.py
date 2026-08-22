"""Optional OCR behavior tests."""

from app.ai.ocr import OCR_INSTALL_MESSAGE, get_ocr_service
from app.core.config import get_settings


def test_ocr_returns_clear_message_when_disabled(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("ENABLE_OCR", "false")
    get_settings.cache_clear()
    evidence = tmp_path / "sms.txt"
    evidence.write_text("Fake SMS text", encoding="utf-8")

    result = get_ocr_service().extract_text(file_path=str(evidence), content_type="text/plain")

    assert result.status == "UNAVAILABLE"
    assert result.extracted_text is None
    assert OCR_INSTALL_MESSAGE in result.message
    get_settings.cache_clear()
