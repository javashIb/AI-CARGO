"""v1 router aggregate.

Domain routers are mounted here as each phase lands (auth P3, loads/matches P4,
vehicles/bids/trips/analytics P6, trade P10, ws P9).
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import analytics, auth, loads, matches

api_router = APIRouter()


@api_router.get("/ping", tags=["meta"], summary="Versioned readiness probe")
async def ping() -> dict[str, str]:
    return {"pong": "v1"}


api_router.include_router(auth.router)
api_router.include_router(loads.router)
api_router.include_router(matches.router)
api_router.include_router(analytics.router)
