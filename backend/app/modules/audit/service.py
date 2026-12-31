from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.ids import iso_utc, new_id, utcnow
from app.modules.audit.chain import (
    GENESIS_HASH,
    build_record,
    compute_entry_hash,
    sign_anchor,
    verify_hash_chain,
)
from app.modules.audit.models import AuditAnchor, AuditChainState, AuditLog


@dataclass(frozen=True)
class AuditInput:
    workspace_id: str
    actor_type: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    result: str = "success"
    summary: dict[str, Any] | None = None
    request_id: str = "-"
    ip_address: str = "-"


@dataclass(frozen=True)
class VerificationResult:
    valid: bool
    count: int
    state_seq: int | None
    first_invalid_seq: int | None
    reason: str | None


def _get_or_create_state(session: Session) -> AuditChainState:
    state = session.get(AuditChainState, 1, with_for_update=True)
    if state is None:
        state = AuditChainState(id=1, last_seq=0, last_hash=GENESIS_HASH)
        session.add(state)
        session.flush()
    return state


def _record_for(
    *,
    seq: int,
    workspace_id: str,
    actor_type: str,
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    result: str,
    summary: dict[str, Any] | None,
    request_id: str,
    ip_address: str,
    created_at: Any,
) -> dict[str, Any]:
    return build_record(
        seq=seq,
        workspace_id=workspace_id,
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        result=result,
        summary=summary,
        request_id=request_id,
        ip_address=ip_address,
        created_at=iso_utc(created_at),
    )


def append_audit(session: Session, event: AuditInput) -> AuditLog:
    """Append one record to the chain inside the caller's transaction.

    The caller owns commit/rollback so business state and its audit trail are
    atomic.
    """
    state = _get_or_create_state(session)
    seq = state.last_seq + 1
    created_at = utcnow()
    record = _record_for(
        seq=seq,
        workspace_id=event.workspace_id,
        actor_type=event.actor_type,
        actor_id=event.actor_id,
        action=event.action,
        resource_type=event.resource_type,
        resource_id=event.resource_id,
        result=event.result,
        summary=event.summary,
        request_id=event.request_id,
        ip_address=event.ip_address,
        created_at=created_at,
    )
    entry_hash = compute_entry_hash(state.last_hash, record)
    log = AuditLog(
        id=new_id(),
        seq=seq,
        workspace_id=event.workspace_id,
        actor_type=event.actor_type,
        actor_id=event.actor_id,
        action=event.action,
        resource_type=event.resource_type,
        resource_id=event.resource_id,
        result=event.result,
        summary=event.summary,
        request_id=event.request_id,
        ip_address=event.ip_address,
        created_at=created_at,
        prev_hash=state.last_hash,
        entry_hash=entry_hash,
    )
    session.add(log)
    state.last_seq = seq
    state.last_hash = entry_hash
    state.updated_at = created_at
    session.flush()
    return log


def list_audit_logs(
    session: Session,
    *,
    workspace_id: str | None = None,
    after_seq: int = 0,
    limit: int = 50,
) -> list[AuditLog]:
    limit = max(1, min(limit, 200))
    statement = select(AuditLog).where(AuditLog.seq > after_seq)
    if workspace_id is not None:
        statement = statement.where(AuditLog.workspace_id == workspace_id)
    statement = statement.order_by(AuditLog.seq.asc()).limit(limit + 1)
    return list(session.scalars(statement).all())


def verify_audit_chain(session: Session) -> VerificationResult:
    logs = list(session.scalars(select(AuditLog).order_by(AuditLog.seq.asc())).all())
    state = session.get(AuditChainState, 1)
    if not logs:
        valid = state is None or state.last_seq == 0
        return VerificationResult(
            valid=valid,
            count=0,
            state_seq=state.last_seq if state else None,
            first_invalid_seq=None if valid else 0,
            reason=None if valid else "state_nonzero_without_logs",
        )

    expected_prev = GENESIS_HASH
    expected_seq = 1
    for log in logs:
        if log.seq != expected_seq:
            return VerificationResult(
                False, len(logs), state.last_seq if state else None, log.seq, "seq_gap"
            )
        if log.prev_hash != expected_prev:
            return VerificationResult(
                False, len(logs), state.last_seq if state else None, log.seq, "prev_hash_mismatch"
            )
        record = _record_for(
            seq=log.seq,
            workspace_id=log.workspace_id,
            actor_type=log.actor_type,
            actor_id=log.actor_id,
            action=log.action,
            resource_type=log.resource_type,
            resource_id=log.resource_id,
            result=log.result,
            summary=log.summary,
            request_id=log.request_id,
            ip_address=log.ip_address,
            created_at=log.created_at,
        )
        if compute_entry_hash(expected_prev, record) != log.entry_hash:
            return VerificationResult(
                False, len(logs), state.last_seq if state else None, log.seq, "entry_hash_mismatch"
            )
        expected_prev = log.entry_hash
        expected_seq += 1

    # Linkage-only check as a cheap second guard (also exercises shared helper).
    linked, bad = verify_hash_chain([(log.seq, log.prev_hash, log.entry_hash) for log in logs])
    if not linked:
        return VerificationResult(
            False, len(logs), state.last_seq if state else None, bad, "chain_link_mismatch"
        )

    if state is None or state.last_seq != logs[-1].seq or state.last_hash != logs[-1].entry_hash:
        return VerificationResult(
            False, len(logs), state.last_seq if state else None, logs[-1].seq, "state_mismatch"
        )
    return VerificationResult(True, len(logs), state.last_seq, None, None)


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def create_anchor(session: Session, settings: Settings) -> AuditAnchor:
    """Sign the current chain head and write a portable anchor file.

    The anchor is only trustworthy if the file is copied outside the database
    (for example into a separate backup directory or external log sink).
    """
    head = session.scalars(select(AuditLog).order_by(AuditLog.seq.desc()).limit(1)).first()
    if head is None:
        raise AppError(409, "audit_empty", "No audit records exist yet")
    created_at = iso_utc(utcnow())
    signature = sign_anchor(
        seq=head.seq,
        entry_hash=head.entry_hash,
        created_at=created_at,
        secret=settings.secret_value,
    )
    payload = {
        "version": 1,
        "seq": head.seq,
        "entry_hash": head.entry_hash,
        "created_at": created_at,
        "signature": signature,
    }
    file_path = Path(settings.audit_anchor_dir) / f"anchor-{head.seq:012d}.json"
    _atomic_write(file_path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    anchor = AuditAnchor(
        id=new_id(),
        seq=head.seq,
        entry_hash=head.entry_hash,
        signature=signature,
        file_path=str(file_path),
        created_at=utcnow(),
    )
    session.add(anchor)
    session.flush()
    return anchor


def anchor_file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
