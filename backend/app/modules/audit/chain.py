"""Canonicalisation and hash-chain primitives for append-only audit logs."""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping, Sequence
from typing import Any

GENESIS_HASH = "0" * 64
AUDIT_HASH_FIELDS = (
    "seq",
    "workspace_id",
    "actor_type",
    "actor_id",
    "action",
    "resource_type",
    "resource_id",
    "result",
    "summary",
    "request_id",
    "ip_address",
    "created_at",
)


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def build_record(**fields: Any) -> dict[str, Any]:
    missing = [name for name in AUDIT_HASH_FIELDS if name not in fields]
    if missing:
        raise ValueError(f"audit record missing fields: {missing}")
    return {name: fields[name] for name in AUDIT_HASH_FIELDS}


def compute_entry_hash(prev_hash: str, record: Mapping[str, Any]) -> str:
    material = canonical_json({"prev_hash": prev_hash, "record": record})
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def verify_hash_chain(records: Sequence[tuple[int, str, str]]) -> tuple[bool, int | None]:
    """Verify (seq, prev_hash, entry_hash) tuples in seq order.

    Returns (valid, first_invalid_seq). Callers must also recompute entry hashes
    from the full records; this helper covers linkage and contiguity.
    """
    expected_prev = GENESIS_HASH
    expected_seq = 1
    for seq, prev_hash, entry_hash in records:
        if seq != expected_seq or prev_hash != expected_prev or len(entry_hash) != 64:
            return False, seq
        expected_prev = entry_hash
        expected_seq += 1
    return True, None


def sign_anchor(*, seq: int, entry_hash: str, created_at: str, secret: str) -> str:
    message = canonical_json({"seq": seq, "entry_hash": entry_hash, "created_at": created_at})
    return hmac.new(
        secret.encode("utf-8"),
        b"zhihub-audit-anchor:" + message.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_anchor_signature(
    *, seq: int, entry_hash: str, created_at: str, signature: str, secret: str
) -> bool:
    expected = sign_anchor(seq=seq, entry_hash=entry_hash, created_at=created_at, secret=secret)
    return hmac.compare_digest(signature, expected)
