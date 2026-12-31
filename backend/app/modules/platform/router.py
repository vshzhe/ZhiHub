from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app import __version__

router = APIRouter(tags=["platform"])


@router.get("/")
def root() -> dict[str, str]:
    return {"name": "ZhiHub", "version": __version__, "docs": "/api/docs"}


@router.get("/health/live")
def health_live() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get("/health")
def health(request: Request) -> dict[str, Any]:
    database: Any = request.app.state.db
    try:
        database.ping()
        db_status = "ok"
    except Exception:
        db_status = "error"
    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "version": __version__,
        "checks": {"database": db_status},
    }


@router.get("/health/ready")
def health_ready(request: Request) -> JSONResponse:
    database: Any = request.app.state.db
    try:
        database.ping()
    except Exception:
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "version": __version__, "checks": {"database": "error"}},
        )
    return JSONResponse(
        status_code=200,
        content={"status": "ok", "version": __version__, "checks": {"database": "ok"}},
    )


@router.get("/meta")
def meta(request: Request) -> dict[str, Any]:
    settings = request.app.state.settings
    return {
        "name": settings.app_name,
        "version": __version__,
        "model_profile": settings.model_profile,
        "max_upload_bytes": settings.max_upload_bytes,
    }
