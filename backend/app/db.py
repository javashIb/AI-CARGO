"""Async SQLAlchemy engine, session factory, and the FastAPI session dependency."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings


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
    if not settings.serverless:
        return {"pool_pre_ping": True, "pool_size": 10, "max_overflow": 20}

    return {
        "poolclass": NullPool,
        # asyncpg caches prepared statements per connection; through a
        # transaction-pooling proxy the connection underneath changes between
        # statements and the cache goes stale.
        "connect_args": {"statement_cache_size": 0, "prepared_statement_cache_size": 0},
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
