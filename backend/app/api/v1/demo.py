"""Demo-mode controls (P14).

Between judging sessions the platform has to return to a known-good state in
seconds. This endpoint exists so that never depends on someone finding a
terminal.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from fastapi import APIRouter

from app.api.deps import DbSession
from app.cache import cache_delete_prefix
from app.config import settings
from app.errors import ForbiddenError

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/demo/reset",
    tags=["demo"],
    summary="Re-seed the platform to a clean demo state",
    description=(
        "Truncates and regenerates the whole dataset from the fixed seed, and "
        "clears cached match results. Available only while DEMO_MODE is on."
    ),
)
async def reset(session: DbSession) -> dict[str, Any]:
    if not settings.demo_mode:
        raise ForbiddenError("Demo rejimi o'chirilgan", code="DEMO_MODE_DISABLED")

    started = time.perf_counter()

    # Imported lazily: the seed module pulls in the whole model layer and the
    # scoring engine, which the API does not otherwise need at import time.
    from app.seed.seed import seed as run_seed

    await cache_delete_prefix("match:*")
    await asyncio.to_thread(lambda: None)  # yield before the long write
    await run_seed()

    elapsed = (time.perf_counter() - started) * 1000.0
    logger.info("demo reset completed in %.0fms", elapsed)
    return {"ok": True, "elapsed_ms": round(elapsed, 1)}


@router.get("/demo/personas", tags=["demo"], summary="The seeded demo accounts")
async def personas(session: DbSession) -> dict[str, Any]:
    """Phone numbers for the role switcher, read from the database.

    Read rather than hardcoded, so a changed seed cannot leave the stage UI
    pointing at accounts that no longer exist.
    """
    from sqlalchemy import text

    rows = (
        await session.execute(
            text(
                "SELECT phone, full_name, company_name, roles::text[] AS roles "
                "FROM users WHERE phone IN "
                "('+998901111111', '+998902222222', '+998903333333') ORDER BY phone"
            )
        )
    ).mappings().all()

    return {
        "demo_mode": settings.demo_mode,
        "otp_code": "000000" if settings.demo_mode else None,
        "personas": [
            {
                "phone": row["phone"],
                "name": row["full_name"],
                "company": row["company_name"],
                "roles": list(row["roles"]),
            }
            for row in rows
        ],
    }
