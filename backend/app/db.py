"""Async SQLAlchemy engine, session factory, and the FastAPI session dependency."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings

#: Hosts we treat as a local database — everything else is a managed provider.
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "postgres", "db", "database"}


def database_host() -> str:
    """`host:port` of the configured database, with credentials stripped.

    Safe to log and to expose on the health endpoint: without it, "cannot reach
    the database" gives no clue whether the URL is wrong or the server is down.
    """
    parsed = urlparse(settings.database_url)
    return f"{parsed.hostname or '?'}:{parsed.port or 5432}"


def needs_tls() -> bool:
    """Managed Postgres requires TLS; a container on the compose network does not.

    This matters because provider URLs carry `?sslmode=require`, which asyncpg
    does not accept as a query parameter — it is stripped during config
    normalisation, and without re-enabling TLS here the connection is refused.
    """
    host = (urlparse(settings.database_url).hostname or "").lower()
    return host not in LOCAL_HOSTS


def tls_connect_args() -> dict[str, Any]:
    """Connection arguments a managed provider needs, and a container does not.

    Shared with `alembic/env.py`: migrations connect to the same database as
    the app, so the two must not disagree about whether TLS is required —
    Neon refuses a plaintext connection outright, which reads as an
    unexplained timeout at exactly the moment you are trying to deploy.
    """
    return {"ssl": "require"} if needs_tls() else {}


def _engine_options() -> dict[str, Any]:
    """Pooling strategy, which differs fundamentally between the two runtimes.

    On a long-lived server a connection pool is exactly right: connections are
    expensive to open and get reused across requests.

    On serverless it is actively harmful. Each invocation is a fresh, short-lived
    process, so a pool never gets reused — it just holds Postgres connections
    open that nothing will claim, and a burst of concurrent invocations
    exhausts the server's connection limit. NullPool opens one connection and
    closes it with the request, which is what a per-invocation runtime needs.

    Managed Postgres (Neon, Supabase) also offers a pgbouncer endpoint; point
    DATABASE_URL at that and prepared-statement caching must be off, which
    `statement_cache_size=0` handles.
    """
    connect_args = tls_connect_args()

    if not settings.serverless:
        return {
            "pool_pre_ping": True,
            "pool_size": 10,
            "max_overflow": 20,
            "connect_args": connect_args,
        }

    return {
        "poolclass": NullPool,
        # asyncpg caches prepared statements per connection; through a
        # transaction-pooling proxy the connection underneath changes between
        # statements and the cache goes stale.
        "connect_args": {
            **connect_args,
            "statement_cache_size": 0,
            "prepared_statement_cache_size": 0,
        },
    }


engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=False,
    **_engine_options(),
)

SessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding a session that rolls back on error."""
    async with SessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def dispose_engine() -> None:
    """Close all pooled connections. Called on application shutdown."""
    await engine.dispose()
