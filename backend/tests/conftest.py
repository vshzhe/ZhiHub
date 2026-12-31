from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.main import create_app

TEST_SECRET = "test-secret-that-is-long-enough-for-tests-only"
CSRF_HEADERS = {"X-Requested-With": "ZhiHub"}


@pytest.fixture
def settings(tmp_path: object) -> Settings:
    base = str(tmp_path)
    return Settings(
        environment="test",
        database_url="sqlite+pysqlite:///:memory:",
        session_secret=SecretStr(TEST_SECRET),
        session_cookie_name="zhihub_session",
        cookie_secure=False,
        data_dir=f"{base}/data",
        audit_anchor_dir=f"{base}/anchors",
        cors_origins=["http://testserver"],
        model_profile="light",
    )


@pytest.fixture
def app(settings: Settings):
    application = create_app(settings)
    application.state.db.create_all()
    yield application
    application.state.db.dispose()


@pytest.fixture
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def bootstrap_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "email": "admin@example.com",
        "password": "correct-horse-battery-staple",
        "display_name": "Admin",
        "workspace_name": "Default",
    }
    payload.update(overrides)
    return payload
