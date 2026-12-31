from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.modules.audit.models import AuditLog
from tests.conftest import CSRF_HEADERS, bootstrap_payload


def _bootstrap(client: TestClient) -> None:
    response = client.post("/api/v1/auth/bootstrap", json=bootstrap_payload(), headers=CSRF_HEADERS)
    assert response.status_code == 201, response.text


def test_bootstrap_login_logout_flow(client: TestClient) -> None:
    assert client.get("/api/v1/auth/status").json() == {"bootstrapped": False}
    assert client.get("/api/v1/auth/me").status_code == 401

    # Missing custom header is rejected to harden cookie-authenticated writes.
    missing_header = client.post("/api/v1/auth/bootstrap", json=bootstrap_payload())
    assert missing_header.status_code == 403
    assert missing_header.json()["code"] == "csrf_header_required"

    created = client.post("/api/v1/auth/bootstrap", json=bootstrap_payload(), headers=CSRF_HEADERS)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["user"]["email"] == "admin@example.com"
    assert body["workspace"]["slug"] == "default"
    assert body["role"] == "admin"

    status = client.get("/api/v1/auth/status")
    assert status.json() == {"bootstrapped": True}
    assert client.get("/api/v1/auth/me").status_code == 200

    duplicate = client.post(
        "/api/v1/auth/bootstrap",
        json=bootstrap_payload(email="other@example.com"),
        headers=CSRF_HEADERS,
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "bootstrap_completed"

    logout = client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "wrong-password"},
        headers=CSRF_HEADERS,
    )
    assert bad.status_code == 401
    assert bad.json()["code"] == "invalid_credentials"

    logged_in = client.post(
        "/api/v1/auth/login",
        json={"email": "ADMIN@example.com", "password": "correct-horse-battery-staple"},
        headers=CSRF_HEADERS,
    )
    assert logged_in.status_code == 200, logged_in.text
    assert client.get("/api/v1/auth/me").json()["user"]["display_name"] == "Admin"


def test_bootstrap_rejects_short_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/bootstrap",
        json=bootstrap_payload(password="short"),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 422
    assert response.json()["code"] == "validation_error"


def test_audit_chain_is_recorded_verifiable_and_anchorable(
    client: TestClient, app, settings
) -> None:
    _bootstrap(client)
    client.post("/api/v1/auth/logout", headers=CSRF_HEADERS)
    client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "correct-horse-battery-staple"},
        headers=CSRF_HEADERS,
    )

    logs = client.get("/api/v1/audit/logs")
    assert logs.status_code == 200, logs.text
    body = logs.json()
    actions = [item["action"] for item in body["items"]]
    assert actions == ["auth.bootstrap", "auth.logout", "auth.login"]
    assert body["has_more"] is False
    assert all(len(item["entry_hash"]) == 64 for item in body["items"])

    verify = client.get("/api/v1/audit/verify")
    assert verify.status_code == 200
    assert verify.json()["valid"] is True
    assert verify.json()["count"] == 3

    anchor = client.post("/api/v1/audit/anchors", headers=CSRF_HEADERS)
    assert anchor.status_code == 201, anchor.text
    anchor_body = anchor.json()
    assert anchor_body["seq"] == 3
    assert len(anchor_body["signature"]) == 64
    anchor_file = Path(anchor_body["file_path"])
    assert anchor_file.exists()
    assert anchor_file.parent == Path(settings.audit_anchor_dir)

    # Creating the anchor is itself audited.
    after_anchor = client.get("/api/v1/audit/verify").json()
    assert after_anchor["valid"] is True
    assert after_anchor["count"] == 4

    # Tamper directly in the database and confirm verification catches it.
    with app.state.db.session() as session:
        row = session.scalars(select(AuditLog).where(AuditLog.seq == 2)).one()
        row.action = "auth.tampered"
        session.commit()

    tampered = client.get("/api/v1/audit/verify").json()
    assert tampered["valid"] is False
    assert tampered["first_invalid_seq"] == 2
    assert tampered["reason"] == "entry_hash_mismatch"


def test_audit_requires_permission(client: TestClient, app) -> None:
    _bootstrap(client)
    with app.state.db.session() as session:
        from app.modules.identity.models import Membership

        membership = session.scalars(select(Membership)).one()
        membership.role = "viewer"
        session.commit()

    response = client.get("/api/v1/audit/logs")
    assert response.status_code == 403
    assert response.json()["code"] == "permission_denied"
