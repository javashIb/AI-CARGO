"""Matching endpoints — the routes the demo actually presses (CLAUDE.md §7)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.errors import NotFoundError
from app.matching.engine import match_fleet, match_load_cached, match_trade
from app.matching.weights import DEFAULT_WEIGHTS, MatchWeights

router = APIRouter()


@router.post(
    "/loads/{load_id}/match",
    tags=["matches"],
    summary="Run the AI matching engine for a load",
    description=(
        "Executes all three layers: PostGIS hard filtering, weighted explainable "
        "scoring, and persistence of the ranked top N. Returns each match with a "
        "full `score_breakdown` and a non-empty `explanation` list, plus the real "
        "candidate count and latency in `stats`."
    ),
)
async def run_match(
    load_id: uuid.UUID,
    top_n: int = Query(10, ge=1, le=50, description="How many ranked matches to return"),
    backhaul_weight: float | None = Query(
        None,
        ge=0.0,
        le=0.6,
        description="Override the backhaul weight; the rest rebalance to sum to 1.0",
    ),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    weights: MatchWeights = DEFAULT_WEIGHTS
    if backhaul_weight is not None:
        weights = DEFAULT_WEIGHTS.rebalanced(backhaul=backhaul_weight)
    return await match_load_cached(session, load_id, top_n=top_n, weights=weights)


@router.get(
    "/loads/{load_id}/matches",
    tags=["matches"],
    summary="Read previously computed matches for a load",
)
async def list_matches(
    load_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    exists = (
        await session.execute(
            text("SELECT 1 FROM cargo_loads WHERE id = :id"), {"id": load_id}
        )
    ).scalar()
    if not exists:
        raise NotFoundError(f"Load {load_id} does not exist", code="LOAD_NOT_FOUND")

    rows = (
        await session.execute(
            text(
                """
                SELECT m.rank, m.vehicle_id, m.carrier_id, m.total_score,
                       m.score_breakdown, m.explanation, m.deadhead_km, m.total_km,
                       m.is_backhaul, m.empty_km_saved, m.suggested_price_uzs,
                       m.eta_pickup, m.eta_delivery, m.status::text AS status,
                       m.engine_version, m.created_at, m.expires_at,
                       u.full_name AS carrier_name, u.company_name AS carrier_company,
                       u.rating AS carrier_rating, u.completed_trips,
                       v.plate_number, v.v_type::text AS v_type, v.make_model,
                       v.status::text AS vehicle_status,
                       ST_Y(v.current_location::geometry) AS vehicle_lat,
                       ST_X(v.current_location::geometry) AS vehicle_lng,
                       ST_Y(v.home_base::geometry) AS home_lat,
                       ST_X(v.home_base::geometry) AS home_lng
                FROM matches m
                JOIN users u    ON u.id = m.carrier_id
                JOIN vehicles v ON v.id = m.vehicle_id
                WHERE m.load_id = :load_id
                ORDER BY m.rank
                """
            ),
            {"load_id": load_id},
        )
    ).mappings().all()

    return {
        "load_id": str(load_id),
        "matches": [
            {
                "rank": row["rank"],
                "vehicle_id": str(row["vehicle_id"]),
                "carrier_id": str(row["carrier_id"]),
                "carrier_name": row["carrier_name"],
                "carrier_company": row["carrier_company"],
                "carrier_rating": float(row["carrier_rating"]),
                "carrier_completed_trips": row["completed_trips"],
                "plate_number": row["plate_number"],
                "v_type": row["v_type"],
                "make_model": row["make_model"],
                "vehicle_status": row["vehicle_status"],
                "vehicle_location": {
                    "lat": row["vehicle_lat"],
                    "lng": row["vehicle_lng"],
                },
                "home_base": {"lat": row["home_lat"], "lng": row["home_lng"]},
                "total_score": float(row["total_score"]),
                "score_breakdown": row["score_breakdown"],
                "explanation": list(row["explanation"]),
                "deadhead_km": float(row["deadhead_km"]),
                "total_km": float(row["total_km"]),
                "is_backhaul": row["is_backhaul"],
                "empty_km_saved": float(row["empty_km_saved"]),
                "suggested_price_uzs": row["suggested_price_uzs"],
                "eta_pickup": row["eta_pickup"],
                "eta_delivery": row["eta_delivery"],
                "status": row["status"],
                "engine_version": row["engine_version"],
                "expires_at": row["expires_at"],
            }
            for row in rows
        ],
        "count": len(rows),
    }


@router.post(
    "/trade/requests/{request_id}/match",
    tags=["trade"],
    summary="Bundled goods + transport quote for a buyer request",
    description=(
        "Matches category and quantity, ranks sellers by landed cost rather than "
        "sticker price, and attaches the cheapest feasible truck for the lane."
    ),
)
async def run_trade_match(
    request_id: uuid.UUID,
    top_n: int = Query(6, ge=1, le=20),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    quotes = await match_trade(session, request_id, top_n=top_n)

    # The counterfactual is "buy from the nearest seller and sort out transport
    # afterwards" — that is what a buyer without the platform actually does.
    # (Cheapest *goods* is the wrong baseline: for high-value freight like
    # cotton, transport is under 1% of landed cost, so the cheapest goods are
    # almost always the cheapest landed too and the comparison reads as zero.)
    nearest = min(quotes, key=lambda q: q.distance_km) if quotes else None
    best_landed = min(quotes, key=lambda q: q.total_landed_uzs) if quotes else None
    saving = (
        nearest.total_landed_uzs - best_landed.total_landed_uzs
        if nearest and best_landed
        else 0
    )

    return {
        "request_id": str(request_id),
        "quotes": [quote.as_dict() for quote in quotes],
        "count": len(quotes),
        "comparison": {
            "naive_nearest_seller": {
                "city": nearest.city if nearest else None,
                "distance_km": round(nearest.distance_km, 1) if nearest else None,
                "landed_uzs": nearest.total_landed_uzs if nearest else None,
            },
            "bundled_best": {
                "city": best_landed.city if best_landed else None,
                "distance_km": round(best_landed.distance_km, 1) if best_landed else None,
                "landed_uzs": best_landed.total_landed_uzs if best_landed else None,
            },
            "saving_uzs": saving,
            "saving_pct": round(
                saving / nearest.total_landed_uzs * 100.0, 2
            )
            if nearest and nearest.total_landed_uzs
            else 0.0,
        },
    }


@router.post(
    "/analytics/optimizer",
    tags=["analytics"],
    summary="Fleet-wide optimisation: greedy vs globally optimal",
    description=(
        "Scores every open load against every feasible truck, then solves the "
        "assignment problem with the Hungarian algorithm. `improvement_pct` "
        "compares deadhead **per placed load**, because greedy silently strands "
        "loads it cannot fit and comparing raw totals would measure different "
        "amounts of freight. Loads greedy failed to place are reported via "
        "`greedy_assigned_count` versus `assigned_count`."
    ),
)
async def run_optimizer(
    limit: int = Query(40, ge=2, le=60, description="Open loads to include"),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    assignment = await match_fleet(session, None, limit=limit)
    return assignment.as_dict()
