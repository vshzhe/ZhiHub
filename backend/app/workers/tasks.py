from __future__ import annotations

from app.workers.celery_app import celery_app


@celery_app.task(name="zhihub.ping")  # type: ignore[untyped-decorator]
def ping() -> str:
    """Trivial task used by health checks and local setup verification."""
    return "pong"
