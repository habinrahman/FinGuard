"""RBAC: ``ROLE_PERMISSIONS`` is the permission map; routes use exported constants."""

from collections.abc import Callable

from fastapi import Depends

from app.core.http_errors import forbidden
from app.models.enums import RoleEnum
from app.models.user import User

# Permission names (use these in Depends(require_permission(...)) to avoid typos)
READ = "read"
WRITE = "write"
DELETE = "delete"
MANAGE_USERS = "manage_users"
ANALYTICS = "analytics"

ALL_PERMISSIONS: frozenset[str] = frozenset(
    {READ, WRITE, DELETE, MANAGE_USERS, ANALYTICS},
)

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    RoleEnum.VIEWER.value: frozenset({READ}),
    RoleEnum.ANALYST.value: frozenset({READ, ANALYTICS}),
    RoleEnum.ADMIN.value: ALL_PERMISSIONS,
}

assert ROLE_PERMISSIONS[RoleEnum.ADMIN.value] == ALL_PERMISSIONS, (
    "ADMIN must list every permission explicitly"
)
assert ROLE_PERMISSIONS[RoleEnum.VIEWER.value] <= ALL_PERMISSIONS
assert ROLE_PERMISSIONS[RoleEnum.ANALYST.value] <= ALL_PERMISSIONS


def user_has_permission(role: RoleEnum, permission: str) -> bool:
    perms = ROLE_PERMISSIONS.get(role.value)
    if perms is None:
        return False
    return permission in perms


def require_permission(permission: str) -> Callable[..., User]:
    """Dependency: authenticated user must have `permission` per ROLE_PERMISSIONS."""

    if permission not in ALL_PERMISSIONS:
        raise ValueError(
            f"Unknown permission {permission!r}; "
            "add it to ALL_PERMISSIONS and ROLE_PERMISSIONS",
        )

    from app.api.deps import get_current_user

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if not user_has_permission(current_user.role, permission):
            raise forbidden("Insufficient permissions")
        return current_user

    return _checker
