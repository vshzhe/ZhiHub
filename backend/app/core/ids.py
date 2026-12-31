from __future__ import annotations

import uuid
from datetime import UTC, datetime


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    """Naive UTC timestamp.

    SQLite drops timezone information; storing naive UTC everywhere keeps hash
    canonicalisation identical between SQLite tests and PostgreSQL.
    """
    return datetime.now(UTC).replace(tzinfo=None)


def iso_utc(value: datetime) -> str:
    return value.isoformat(timespec="microseconds") + "+00:00"
