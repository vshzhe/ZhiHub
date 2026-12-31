"""Pure authorization policy shared by API, search and future graph/code modules.

Roles define the maximum capability in a workspace. Resource ACLs can further
restrict a resource, but can never grant more than the role allows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Permission(StrEnum):
    WORKSPACE_READ = "workspace:read"
    WORKSPACE_MANAGE = "workspace:manage"
    SPACE_READ = "space:read"
    SPACE_WRITE = "space:write"
    DOCUMENT_READ = "document:read"
    DOCUMENT_WRITE = "document:write"
    DOCUMENT_DELETE = "document:delete"
    GRAPH_READ = "graph:read"
    CODE_READ = "code:read"
    SOURCE_MANAGE = "source:manage"
    API_KEY_MANAGE = "api_key:manage"
    EXTERNAL_ACTION_INVOKE = "external_action:invoke"
    MODEL_MANAGE = "model:manage"
    AUDIT_READ = "audit:read"


class AccessLevel(StrEnum):
    READ = "read"
    WRITE = "write"
    MANAGE = "manage"


_LEVEL_RANK = {AccessLevel.READ: 1, AccessLevel.WRITE: 2, AccessLevel.MANAGE: 3}

ROLE_PERMISSIONS: dict[str, frozenset[Permission]] = {
    "admin": frozenset(Permission),
    "editor": frozenset(
        {
            Permission.WORKSPACE_READ,
            Permission.SPACE_READ,
            Permission.SPACE_WRITE,
            Permission.DOCUMENT_READ,
            Permission.DOCUMENT_WRITE,
            Permission.DOCUMENT_DELETE,
            Permission.GRAPH_READ,
            Permission.CODE_READ,
        }
    ),
    "member": frozenset(
        {
            Permission.WORKSPACE_READ,
            Permission.SPACE_READ,
            Permission.DOCUMENT_READ,
            Permission.DOCUMENT_WRITE,
            Permission.GRAPH_READ,
            Permission.CODE_READ,
        }
    ),
    "viewer": frozenset(
        {
            Permission.WORKSPACE_READ,
            Permission.SPACE_READ,
            Permission.DOCUMENT_READ,
            Permission.GRAPH_READ,
            Permission.CODE_READ,
        }
    ),
    "auditor": frozenset(
        {
            Permission.WORKSPACE_READ,
            Permission.AUDIT_READ,
        }
    ),
}

ROLE_ACCESS_LEVEL: dict[str, AccessLevel] = {
    "admin": AccessLevel.MANAGE,
    "editor": AccessLevel.WRITE,
    "member": AccessLevel.WRITE,
    "viewer": AccessLevel.READ,
    "auditor": AccessLevel.READ,
}


@dataclass(frozen=True)
class Subject:
    user_id: str
    role: str
    group_ids: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class Grant:
    principal_type: str
    principal_id: str
    permission: AccessLevel | str

    def __post_init__(self) -> None:
        # Accept plain strings from API payloads while keeping a typed level.
        object.__setattr__(self, "permission", AccessLevel(self.permission))


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


def role_has_permission(role: str, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def evaluate_access(
    subject: Subject,
    permission: Permission,
    *,
    grants: list[Grant] | None = None,
    owner_id: str | None = None,
) -> Decision:
    """Decide whether ``subject`` may perform ``permission`` on a resource.

    - Unknown roles are denied.
    - The role must grant the requested permission (ceiling).
    - If no resource grants exist, the role ceiling is sufficient (workspace-wide).
    - If grants exist, the subject must match one with an adequate access level,
      unless they are the resource owner or an admin.
    """
    if not role_has_permission(subject.role, permission):
        return Decision(False, "role_lacks_permission")
    if subject.role == "admin":
        return Decision(True, "admin_role")
    if owner_id is not None and owner_id == subject.user_id:
        return Decision(True, "resource_owner")
    if not grants:
        return Decision(True, "workspace_role")

    required = _required_level(permission)
    if required is None:
        return Decision(True, "role_level_not_restricted")

    for grant in grants:
        if not _matches(subject, grant):
            continue
        level = AccessLevel(grant.permission)
        if _LEVEL_RANK[level] >= _LEVEL_RANK[required]:
            return Decision(True, f"grant:{level.value}")

    return Decision(False, "resource_acl_denied")


def _matches(subject: Subject, grant: Grant) -> bool:
    if grant.principal_type == "user":
        return grant.principal_id == subject.user_id
    if grant.principal_type == "group":
        return grant.principal_id in subject.group_ids
    return False


def _required_level(permission: Permission) -> AccessLevel | None:
    if permission in {
        Permission.WORKSPACE_READ,
        Permission.SPACE_READ,
        Permission.DOCUMENT_READ,
        Permission.GRAPH_READ,
        Permission.CODE_READ,
        Permission.AUDIT_READ,
    }:
        return AccessLevel.READ
    if permission in {
        Permission.SPACE_WRITE,
        Permission.DOCUMENT_WRITE,
        Permission.DOCUMENT_DELETE,
        Permission.SOURCE_MANAGE,
        Permission.EXTERNAL_ACTION_INVOKE,
    }:
        return AccessLevel.WRITE
    if permission in {
        Permission.WORKSPACE_MANAGE,
        Permission.API_KEY_MANAGE,
        Permission.MODEL_MANAGE,
    }:
        return AccessLevel.MANAGE
    return None
