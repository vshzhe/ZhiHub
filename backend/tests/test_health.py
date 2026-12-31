from __future__ import annotations

from fastapi.testclient import TestClient

from app import __version__
from app.main import create_app


def test_live_health_and_request_id(client: TestClient) -> None:
    response = client.get("/api/v1/health/live", headers={"X-Request-ID": "req-abc_123"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}
    assert response.headers["x-request-id"] == "req-abc_123"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/api/v1/health/live", headers={"X-Request-ID": "bad id<script>"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] != "bad id<script>"
    assert len(response.headers["x-request-id"]) == 32


def test_ready_health_checks_database(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "ok"

    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ok"


def test_unknown_route_is_problem_json(client: TestClient) -> None:
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "not_found"
    assert body["status"] == 404
    assert "request_id" in body


def test_validation_error_is_problem_json(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "not-an-email"},
        headers={"X-Requested-With": "ZhiHub"},
    )
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "validation_error"
    assert isinstance(body["details"], list)


def test_production_rejects_default_secret() -> None:
    from pydantic import SecretStr

    from app.core.config import Settings

    settings = Settings(
        environment="production", session_secret=SecretStr("short"), cookie_secure=True
    )
    try:
        create_app(settings)
    except RuntimeError as exc:
        assert "SESSION_SECRET" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("production must reject an unsafe session secret")
