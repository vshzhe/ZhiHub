from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.core.config import Settings
from app.core.db import Database
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.modules.audit.router import router as audit_router
from app.modules.identity.router import router as identity_router
from app.modules.platform.router import router as platform_router

logger = logging.getLogger("zhihub.app")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    settings.validate_for_runtime()
    configure_logging()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "app_startup", extra={"environment": settings.environment, "version": __version__}
        )
        try:
            yield
        finally:
            application.state.db.dispose()
            logger.info("app_shutdown")

    app = FastAPI(
        title="ZhiHub API",
        version=__version__,
        description="Knowledge base, knowledge graph and code graph platform.",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = Database(settings.database_url)

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "Idempotency-Key",
            "If-Match",
            "X-Request-ID",
            "X-Requested-With",
        ],
    )
    register_error_handlers(app)

    app.include_router(platform_router, prefix="/api/v1")
    app.include_router(identity_router, prefix="/api/v1")
    app.include_router(audit_router, prefix="/api/v1")
    return app


app = create_app()
