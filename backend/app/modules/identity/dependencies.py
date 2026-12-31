from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionDep
from app.core.errors import AppError
from app.core.security import verify_session_token
from app.modules.acl.policy import Permission, Subject, role_has_permission
from app.modules.identity.models import Membership, User, Workspace


@dataclass(frozen=True)
class AuthContext:
    user: User
    workspace: Workspace
    role: str

    @property
    def workspace_id(self) -> str:
        return self.workspace.id

    def subject(self, group_ids: frozenset[str] = frozenset()) -> Subject:
        return Subject(user_id=self.user.id, role=self.role, group_ids=group_ids)


def resolve_context(request: Request, session: Session) -> AuthContext | None:
    settings = request.app.state.settings
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        return None
    user_id = verify_session_token(token, settings.secret_value)
    if user_id is None:
        return None
    user = session.get(User, user_id)
    if user is None or not user.is_active:
        return None
    membership = session.scalars(
        select(Membership)
        .where(Membership.user_id == user.id)
        .order_by(Membership.created_at.asc())
        .limit(1)
    ).first()
    if membership is None:
        raise AppError(403, "no_workspace_membership", "User has no workspace membership")
    workspace = session.get(Workspace, membership.workspace_id)
    if workspace is None:
        raise AppError(403, "no_workspace_membership", "Workspace no longer exists")
    return AuthContext(user=user, workspace=workspace, role=membership.role)


def get_current_context(request: Request, session: SessionDep) -> AuthContext:
    context = resolve_context(request, session)
    if context is None:
        raise AppError(401, "not_authenticated", "Authentication required")
    return context


CurrentContext = AuthContext


def require_permission(permission: Permission) -> Callable[..., AuthContext]:
    def dependency(context: AuthContext = Depends(get_current_context)) -> AuthContext:
        if not role_has_permission(context.role, permission):
            raise AppError(403, "permission_denied", f"Missing permission: {permission.value}")
        return context

    return dependency
