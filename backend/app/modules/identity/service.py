from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.ids import new_id, utcnow
from app.core.security import hash_password, verify_password
from app.modules.audit.service import AuditInput, append_audit
from app.modules.identity.models import Membership, User, Workspace
from app.modules.identity.schemas import (
    BootstrapRequest,
    LoginRequest,
    MeOut,
    UserOut,
    WorkspaceOut,
    slugify,
)


@dataclass(frozen=True)
class RequestMeta:
    request_id: str = "-"
    ip_address: str = "-"


def count_users(session: Session) -> int:
    return int(session.scalar(select(func.count()).select_from(User)) or 0)


def _me_out(user: User, workspace: Workspace, role: str) -> MeOut:
    return MeOut(
        user=UserOut(id=user.id, email=user.email, display_name=user.display_name),
        workspace=WorkspaceOut(id=workspace.id, name=workspace.name, slug=workspace.slug),
        role=role,
    )


def _unique_slug(session: Session, base: str) -> str:
    candidate = slugify(base)
    suffix = 2
    while session.scalar(select(Workspace.id).where(Workspace.slug == candidate)) is not None:
        tail = f"-{suffix}"
        candidate = slugify(base)[: 80 - len(tail)] + tail
        suffix += 1
    return candidate


def _first_membership(session: Session, user_id: str) -> Membership | None:
    return session.scalars(
        select(Membership)
        .where(Membership.user_id == user_id)
        .order_by(Membership.created_at.asc())
        .limit(1)
    ).first()


def bootstrap_admin(session: Session, payload: BootstrapRequest, meta: RequestMeta) -> MeOut:
    """Create the first user, workspace and admin membership.

    Only allowed while no users exist, so it cannot be used to mint extra admins
    after setup. The caller commits through this function.
    """
    if count_users(session) > 0:
        raise AppError(409, "bootstrap_completed", "ZhiHub has already been initialised")

    now = utcnow()
    workspace = Workspace(
        id=new_id(),
        name=payload.workspace_name.strip(),
        slug=_unique_slug(session, payload.workspace_slug or payload.workspace_name),
        created_at=now,
        updated_at=now,
    )
    user = User(
        id=new_id(),
        email=payload.email,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    membership = Membership(
        id=new_id(),
        workspace_id=workspace.id,
        user_id=user.id,
        role="admin",
        created_at=now,
    )
    # Flush parents first. PostgreSQL enforces the membership foreign keys, and
    # SQLAlchemy does not know the insert order without ORM relationships.
    session.add_all([workspace, user])
    session.flush()
    session.add(membership)
    session.flush()
    append_audit(
        session,
        AuditInput(
            workspace_id=workspace.id,
            actor_type="user",
            actor_id=user.id,
            action="auth.bootstrap",
            resource_type="user",
            resource_id=user.id,
            summary={"workspace_slug": workspace.slug, "role": "admin"},
            request_id=meta.request_id,
            ip_address=meta.ip_address,
        ),
    )
    session.commit()
    return _me_out(user, workspace, membership.role)


def login(session: Session, payload: LoginRequest, meta: RequestMeta) -> MeOut:
    user = session.scalars(select(User).where(User.email == payload.email).limit(1)).first()
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise AppError(401, "invalid_credentials", "Email or password is incorrect")

    membership = _first_membership(session, user.id)
    if membership is None:
        raise AppError(403, "no_workspace_membership", "User has no workspace membership")
    workspace = session.get(Workspace, membership.workspace_id)
    if workspace is None:
        raise AppError(403, "no_workspace_membership", "Workspace no longer exists")

    now = utcnow()
    user.last_login_at = now
    user.updated_at = now
    append_audit(
        session,
        AuditInput(
            workspace_id=workspace.id,
            actor_type="user",
            actor_id=user.id,
            action="auth.login",
            resource_type="session",
            resource_id=user.id,
            summary={},
            request_id=meta.request_id,
            ip_address=meta.ip_address,
        ),
    )
    session.commit()
    return _me_out(user, workspace, membership.role)


def record_logout(session: Session, user_id: str, workspace_id: str, meta: RequestMeta) -> None:
    append_audit(
        session,
        AuditInput(
            workspace_id=workspace_id,
            actor_type="user",
            actor_id=user_id,
            action="auth.logout",
            resource_type="session",
            resource_id=user_id,
            summary={},
            request_id=meta.request_id,
            ip_address=meta.ip_address,
        ),
    )
    session.commit()
