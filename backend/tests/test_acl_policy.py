from __future__ import annotations

from app.modules.acl.policy import (
    Grant,
    Permission,
    Subject,
    evaluate_access,
    role_has_permission,
)


def test_role_ceiling() -> None:
    assert role_has_permission("admin", Permission.WORKSPACE_MANAGE)
    assert role_has_permission("editor", Permission.DOCUMENT_WRITE)
    assert not role_has_permission("viewer", Permission.DOCUMENT_WRITE)
    assert role_has_permission("auditor", Permission.AUDIT_READ)
    assert not role_has_permission("auditor", Permission.DOCUMENT_READ)
    assert not role_has_permission("unknown-role", Permission.DOCUMENT_READ)


def test_admin_is_allowed() -> None:
    decision = evaluate_access(Subject("u1", "admin"), Permission.DOCUMENT_DELETE)
    assert decision.allowed
    assert decision.reason == "admin_role"


def test_role_without_resource_grants_is_workspace_wide() -> None:
    decision = evaluate_access(Subject("u1", "viewer"), Permission.DOCUMENT_READ)
    assert decision.allowed
    assert decision.reason == "workspace_role"


def test_resource_grants_restrict_but_cannot_exceed_role() -> None:
    grants = [Grant("user", "u1", "read")]
    viewer_read = evaluate_access(Subject("u1", "viewer"), Permission.DOCUMENT_READ, grants=grants)
    assert viewer_read.allowed

    editor_write = evaluate_access(
        Subject("u1", "editor"), Permission.DOCUMENT_WRITE, grants=grants
    )
    assert not editor_write.allowed
    assert editor_write.reason == "resource_acl_denied"

    viewer_write = evaluate_access(
        Subject("u1", "viewer"), Permission.DOCUMENT_WRITE, grants=[Grant("user", "u1", "manage")]
    )
    assert not viewer_write.allowed
    assert viewer_write.reason == "role_lacks_permission"


def test_group_grant_and_owner_bypass() -> None:
    grant = [Grant("group", "g1", "write")]
    member = Subject("u2", "member", group_ids=frozenset({"g1"}))
    assert evaluate_access(member, Permission.DOCUMENT_WRITE, grants=grant).allowed

    outsider = Subject("u3", "member")
    assert not evaluate_access(outsider, Permission.DOCUMENT_WRITE, grants=grant).allowed

    owner = Subject("u4", "editor")
    assert evaluate_access(owner, Permission.DOCUMENT_WRITE, grants=grant, owner_id="u4").allowed


def test_manage_grant_covers_lower_levels() -> None:
    grants = [Grant("user", "u1", "manage")]
    editor = Subject("u1", "editor")
    assert evaluate_access(editor, Permission.DOCUMENT_WRITE, grants=grants).allowed
    assert evaluate_access(editor, Permission.DOCUMENT_DELETE, grants=grants).allowed
