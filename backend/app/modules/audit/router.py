from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.db import SessionDep
from app.core.security import require_requested_with
from app.modules.acl.policy import Permission
from app.modules.audit import service as audit_service
from app.modules.audit.schemas import AuditAnchorOut, AuditListOut, AuditLogOut, AuditVerifyOut
from app.modules.identity.dependencies import AuthContext, require_permission

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs", response_model=AuditListOut)
def list_logs(
    session: SessionDep,
    context: Annotated[AuthContext, Depends(require_permission(Permission.AUDIT_READ))],
    after_seq: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> AuditListOut:
    rows = audit_service.list_audit_logs(
        session, workspace_id=context.workspace_id, after_seq=after_seq, limit=limit
    )
    has_more = len(rows) > limit
    items = rows[:limit]
    next_after = items[-1].seq if items else after_seq
    return AuditListOut(
        items=[AuditLogOut.model_validate(item) for item in items],
        next_after_seq=next_after,
        has_more=has_more,
    )


@router.get("/verify", response_model=AuditVerifyOut)
def verify_chain(
    session: SessionDep,
    context: Annotated[AuthContext, Depends(require_permission(Permission.AUDIT_READ))],
) -> AuditVerifyOut:
    del context  # chain is global across workspaces; permission is still required
    result = audit_service.verify_audit_chain(session)
    return AuditVerifyOut(
        valid=result.valid,
        count=result.count,
        state_seq=result.state_seq,
        first_invalid_seq=result.first_invalid_seq,
        reason=result.reason,
    )


@router.post(
    "/anchors",
    response_model=AuditAnchorOut,
    status_code=201,
    dependencies=[Depends(require_requested_with)],
)
def create_anchor(
    request: Request,
    session: SessionDep,
    context: Annotated[AuthContext, Depends(require_permission(Permission.WORKSPACE_MANAGE))],
) -> AuditAnchorOut:
    settings = request.app.state.settings
    anchor = audit_service.create_anchor(session, settings)
    request_id = str(getattr(request.state, "request_id", "-"))
    ip_address = request.client.host if request.client else "-"
    audit_service.append_audit(
        session,
        audit_service.AuditInput(
            workspace_id=context.workspace_id,
            actor_type="user",
            actor_id=context.user.id,
            action="audit.anchor",
            resource_type="audit_anchor",
            resource_id=anchor.id,
            summary={"seq": anchor.seq, "entry_hash": anchor.entry_hash},
            request_id=request_id,
            ip_address=ip_address,
        ),
    )
    session.commit()
    return AuditAnchorOut.model_validate(anchor)
