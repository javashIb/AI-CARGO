"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import api_router
from app.cache import get_redis
from app.config import settings
from app.db import database_host, dispose_engine, engine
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

    @app.get("/health", tags=["meta"], summary="Liveness and dependency probe")
    async def health(response: Response) -> dict[str, Any]:
        """Report whether the API can actually serve requests.

        A health check that returns "ok" while the database is unreachable is
        worse than none — it sends you looking at the frontend when the problem
        is one missing environment variable. This reports each dependency and
        answers 503 when the database is down, because without it every route
        that matters fails.
        """
        checks: dict[str, str] = {}

        try:
            async with engine.connect() as connection:
                await connection.exec_driver_sql("SELECT 1")
                # Reachable is not the same as usable. A fresh managed database
                # accepts connections happily and then fails every query,
                # because nobody has run the migrations against it yet.
                schema = await connection.exec_driver_sql(
                    "SELECT to_regclass('public.users')"
                )
                if schema.scalar() is None:
                    checks["database"] = (
                        "connected, but no schema — run `alembic upgrade head`"
                    )
                else:
                    seeded = await connection.exec_driver_sql(
                        "SELECT count(*) FROM users"
                    )
                    count = seeded.scalar() or 0
                    checks["database"] = (
                        "ok"
                        if count
                        else "schema present but empty — run `python -m app.seed.seed`"
                    )
        except Exception as exc:  # noqa: BLE001 — the reason is the payload
            checks["database"] = f"unreachable: {type(exc).__name__}: {exc}"[:200]

        # Redis is optional: without it matches are recomputed rather than
        # cached, so it never makes the service unhealthy.
        try:
            await get_redis().ping()
            checks["redis"] = "ok"
        except Exception:
            checks["redis"] = "unavailable (caching disabled)"

        healthy = checks["database"] == "ok"
        if not healthy:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

        return {
            "status": "ok" if healthy else "degraded",
            "demo_mode": settings.demo_mode,
            "serverless": settings.serverless,
            # Host only, never credentials. If this reads "postgres:5432" in a
            # deployment, DATABASE_URL was never set and the app fell back to
            # the compose default — which is the single most common cause of a
            # backend that boots but cannot serve anything.
            "database_host": database_host(),
            "checks": checks,
        }

    # Locally stored documents are served back by the API. Only mounted when
    # there is no blob token, because with one the URLs point at blob storage
    # and this route would be dead weight — and on serverless the directory does
    # not survive the invocation that wrote it.
    if not settings.blob_read_write_token and not settings.serverless:
        upload_root = Path(settings.upload_dir)
        upload_root.mkdir(parents=True, exist_ok=True)
        app.mount("/uploads", StaticFiles(directory=upload_root), name="uploads")

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    return app


app = create_app()
