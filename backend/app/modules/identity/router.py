from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import Response as FastAPIResponse

from app.core.config import Settings
from app.core.db import SessionDep
from app.core.security import create_session_token, require_requested_with
from app.modules.identity.dependencies import get_current_context, resolve_context
from app.modules.identity.schemas import (
    AuthStatusOut,
    BootstrapRequest,
    LoginRequest,
    MeOut,
    UserOut,
    WorkspaceOut,
)
from app.modules.identity.service import (
    RequestMeta,
    bootstrap_admin,
    count_users,
    login,
    record_logout,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _meta(request: Request) -> RequestMeta:
    request_id = str(getattr(request.state, "request_id", "-"))
    ip_address = request.client.host if request.client else "-"
    return RequestMeta(request_id=request_id, ip_address=ip_address)


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _set_session_cookie(response: Response, user_id: str, settings: Settings) -> None:
    token = create_session_token(user_id, settings.secret_value, settings.session_ttl_seconds)
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@router.get("/status", response_model=AuthStatusOut)
def auth_status(session: SessionDep) -> AuthStatusOut:
    return AuthStatusOut(bootstrapped=count_users(session) > 0)


@router.post(
    "/bootstrap",
    response_model=MeOut,
    status_code=201,
    dependencies=[Depends(require_requested_with)],
)
def auth_bootstrap(
    payload: BootstrapRequest,
    request: Request,
    response: Response,
    session: SessionDep,
) -> MeOut:
    me = bootstrap_admin(session, payload, _meta(request))
    _set_session_cookie(response, me.user.id, _settings(request))
    return me


@router.post("/login", response_model=MeOut, dependencies=[Depends(require_requested_with)])
def auth_login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: SessionDep,
) -> MeOut:
    me = login(session, payload, _meta(request))
    _set_session_cookie(response, me.user.id, _settings(request))
    return me


@router.post(
    "/logout",
    status_code=204,
    dependencies=[Depends(require_requested_with)],
)
def auth_logout(request: Request, session: SessionDep) -> FastAPIResponse:
    settings = _settings(request)
    context = resolve_context(request, session)
    if context is not None:
        record_logout(session, context.user.id, context.workspace_id, _meta(request))
    response = FastAPIResponse(status_code=204)
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return response


@router.get("/me", response_model=MeOut)
def auth_me(request: Request, session: SessionDep) -> MeOut:
    context = get_current_context(request, session)
    return MeOut(
        user=UserOut(
            id=context.user.id,
            email=context.user.email,
            display_name=context.user.display_name,
        ),
        workspace=WorkspaceOut(
            id=context.workspace.id,
            name=context.workspace.name,
            slug=context.workspace.slug,
        ),
        role=context.role,
    )
