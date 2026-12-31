from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    seq: int
    workspace_id: str
    actor_type: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    result: str
    summary: dict[str, Any] | None
    request_id: str
    ip_address: str
    created_at: datetime
    prev_hash: str
    entry_hash: str


class AuditListOut(BaseModel):
    items: list[AuditLogOut]
    next_after_seq: int
    has_more: bool


class AuditVerifyOut(BaseModel):
    valid: bool
    count: int
    state_seq: int | None
    first_invalid_seq: int | None
    reason: str | None


class AuditAnchorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    seq: int
    entry_hash: str
    signature: str
    file_path: str
    created_at: datetime
