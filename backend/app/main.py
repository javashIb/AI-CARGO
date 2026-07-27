"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.config import settings
from app.db import dispose_engine
from app.errors import register_exception_handlers


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Own the lifetime of process-wide resources."""
    yield
    await dispose_engine()


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "YUKAI — AI freight marketplace for Uzbekistan. "
            "Matches cargo loads to trucks, prioritising backhaul so trucks stop "
            "driving home empty."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/health", tags=["meta"], summary="Liveness probe")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "demo_mode": settings.demo_mode}

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    return app


app = create_app()
