"""Role and permission helpers for CYBER-INTEL RBAC."""

from enum import StrEnum


class RoleName(StrEnum):
    """Supported built-in roles."""

    CITIZEN = "CITIZEN"
    INVESTIGATOR = "INVESTIGATOR"
    ADMIN = "ADMIN"


ROLE_PERMISSIONS: dict[str, list[str]] = {
    RoleName.CITIZEN.value: [
        "complaints:create",
        "complaints:read_own",
        "complaints:track_own",
        "evidence:upload_own",
        "profile:read_own",
    ],
    RoleName.INVESTIGATOR.value: [
        "complaints:read_assigned",
        "complaints:search_assigned",
        "complaints:update_status_assigned",
        "ai_analysis:read_assigned",
        "entities:read_assigned",
        "similar_cases:read_assigned",
        "notes:create_assigned",
        "analytics:read_investigator",
        "profile:read_own",
    ],
    RoleName.ADMIN.value: [
        "users:manage",
        "complaints:read_all",
        "complaints:assign",
        "complaints:update_any",
        "categories:manage",
        "routing_rules:manage",
        "audit_logs:read",
        "analytics:read_all",
        "profile:read_own",
    ],
}


def normalize_role_name(role_name: str) -> str:
    """Normalize user/DB role names for consistent authorization checks."""

    return role_name.strip().upper()


def get_permissions_for_role(role_name: str) -> list[str]:
    """Return permissions for a role name.

    Unknown roles intentionally receive no permissions.
    """

    return ROLE_PERMISSIONS.get(normalize_role_name(role_name), [])


def is_valid_role(role_name: str) -> bool:
    """Return whether the provided role is a built-in role."""

    return normalize_role_name(role_name) in ROLE_PERMISSIONS
