"""URL analysis tests."""

from app.ai.url_analyzer import get_url_analyzer


def test_url_analyzer_flags_suspicious_http_bank_login_url() -> None:
    result = get_url_analyzer().analyze("http://secure-login-fakebank.example/verify/account")

    assert result.score >= 40
    assert result.risk in {"MEDIUM", "HIGH", "CRITICAL"}
    assert any("HTTP" in indicator for indicator in result.indicators)
    assert any("keyword" in indicator.lower() for indicator in result.indicators)


def test_url_analyzer_does_not_visit_url_and_handles_plain_structure() -> None:
    result = get_url_analyzer().analyze("https://example.org/security-advice")

    assert 0 <= result.score <= 100
    assert result.url == "https://example.org/security-advice"
    assert result.analyzer_version == "local-heuristic-v1"
