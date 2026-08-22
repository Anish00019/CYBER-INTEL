"""Authentication security unit tests."""

from uuid import uuid4

from app.core.config import get_settings
from app.core.security import create_access_token, decode_access_token, get_password_hash, verify_password


def test_password_hash_is_not_plaintext() -> None:
    password = "StrongPass123"
    password_hash = get_password_hash(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("WrongPass123", password_hash)


def test_access_token_contains_subject_and_role(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-secret-value-that-is-long-enough-for-jwt")
    get_settings.cache_clear()

    user_id = uuid4()
    token, expires_at = create_access_token(subject=user_id, role="CITIZEN")
    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["role"] == "CITIZEN"
    assert payload["type"] == "access"
    assert expires_at.timestamp() > payload["iat"]

    get_settings.cache_clear()
