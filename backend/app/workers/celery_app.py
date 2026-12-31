from __future__ import annotations

from celery import Celery

from app.core.config import Settings

settings = Settings()

celery_app = Celery(
    "zhihub",
    broker=settings.valkey_url,
    backend=settings.valkey_url,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_default_queue="zhihub",
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    task_track_started=True,
    result_expires=60 * 60 * 24,
    beat_schedule={},
)
