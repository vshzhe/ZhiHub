from __future__ import annotations

from app.modules.audit.chain import (
    GENESIS_HASH,
    build_record,
    compute_entry_hash,
    sign_anchor,
    verify_anchor_signature,
    verify_hash_chain,
)

SECRET = "anchor-test-secret"


def test_hash_chain_linkage_and_tamper_detection() -> None:
    first = build_record(
        seq=1,
        workspace_id="w1",
        actor_type="user",
        actor_id="u1",
        action="auth.login",
        resource_type="session",
        resource_id="u1",
        result="success",
        summary={},
        request_id="r1",
        ip_address="127.0.0.1",
        created_at="2026-01-01T00:00:00.000000+00:00",
    )
    first_hash = compute_entry_hash(GENESIS_HASH, first)
    second = {
        **first,
        "seq": 2,
        "action": "document.read",
        "summary": {"document_id": "d1"},
    }
    second_hash = compute_entry_hash(first_hash, second)

    valid, bad = verify_hash_chain([(1, GENESIS_HASH, first_hash), (2, first_hash, second_hash)])
    assert valid and bad is None

    # Linkage helper catches gaps/relinks, while full content verification needs
    # recomputation from the record (covered by the DB service test as well).
    valid, bad = verify_hash_chain([(1, GENESIS_HASH, first_hash), (3, first_hash, second_hash)])
    assert not valid
    assert bad == 3

    tampered = {**second, "action": "document.delete"}
    assert compute_entry_hash(first_hash, tampered) != second_hash


def test_anchor_signature_detects_tampering() -> None:
    created_at = "2026-01-01T00:00:00.000000+00:00"
    signature = sign_anchor(seq=3, entry_hash="a" * 64, created_at=created_at, secret=SECRET)
    assert verify_anchor_signature(
        seq=3, entry_hash="a" * 64, created_at=created_at, signature=signature, secret=SECRET
    )
    assert not verify_anchor_signature(
        seq=3, entry_hash="b" * 64, created_at=created_at, signature=signature, secret=SECRET
    )
    assert not verify_anchor_signature(
        seq=4, entry_hash="a" * 64, created_at=created_at, signature=signature, secret=SECRET
    )
