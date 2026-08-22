"""RBAC helper tests."""

from app.core.permissions import get_permissions_for_role, is_valid_role, normalize_role_name


def test_role_normalization_and_validation() -> None:
    assert normalize_role_name(" investigator ") == "INVESTIGATOR"
    assert is_valid_role("admin")
    assert not is_valid_role("unknown")


def test_role_permissions_are_scoped() -> None:
    citizen_permissions = set(get_permissions_for_role("CITIZEN"))
    investigator_permissions = set(get_permissions_for_role("INVESTIGATOR"))
    admin_permissions = set(get_permissions_for_role("ADMIN"))

    assert "complaints:create" in citizen_permissions
    assert "complaints:read_all" not in citizen_permissions
    assert "ai_analysis:read_assigned" in investigator_permissions
    assert "users:manage" in admin_permissions
