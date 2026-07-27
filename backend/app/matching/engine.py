"""Public API of the matching engine (CLAUDE.md §6).

Three entry points, one per layer combination:

* :func:`match_load`   filter → score → rank → persist   (Layers 1 + 2)
* :func:`match_fleet`  the whole board at once            (Layer 3)
* :func:`match_trade`  goods + transport as one quote     (the differentiator)

Stage timings are logged at INFO so the 400 ms budget is observable in
production rather than assumed.
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import cache_get_json, cache_set_json, match_cache_key
from app.errors import NotFoundError
from app.matching.assignment import FleetAssignment, PairScore, optimize_fleet
from app.matching.filters import (
    Candidate,
    LoadContext,
    fetch_candidates,
    fetch_cargo_history,
    fetch_load,
)
from app.matching.geo import AVG_SPEED_KMH, haversine_km, road_km
from app.matching.scoring import ScoredMatch, score_candidate
from app.matching.weights import DEFAULT_WEIGHTS, MatchWeights
from app.models.matching import Match

logger = logging.getLogger(__name__)

ENGINE_VERSION = "v1"

#: Loads considered per fleet-optimisation run. The Hungarian solver is O(n³);
#: 60 loads against a few hundred trucks stays well inside a click's patience.
FLEET_LOAD_LIMIT = 60

#: Approximate kilograms per trade unit, for sizing the truck a trade needs.
UNIT_KG: dict[str, float] = {
    "kg": 1.0,
    "ton": 1000.0,
    "pallet": 900.0,
    "m3": 400.0,
}


@dataclass(slots=True)
class MatchResult:
    """A ranked, persisted match ready for the API."""

    rank: int
    scored: ScoredMatch

    @property
    def candidate(self) -> Candidate:
        return self.scored.candidate

    def as_dict(self) -> dict[str, Any]:
        candidate = self.scored.candidate
        return {
            "rank": self.rank,
            "vehicle_id": str(candidate.vehicle_id),
            "carrier_id": str(candidate.carrier_id),
            "carrier_name": candidate.carrier_name,
            "carrier_company": candidate.carrier_company,
            "carrier_rating": round(candidate.carrier_rating, 2),
            "carrier_completed_trips": candidate.carrier_completed_trips,
            "plate_number": candidate.plate_number,
            "v_type": candidate.v_type,
            "make_model": candidate.make_model,
            "vehicle_status": candidate.status,
            "vehicle_location": {
                "lat": candidate.current_location[0],
                "lng": candidate.current_location[1],
            },
            "home_base": {
                "lat": candidate.home_base[0],
                "lng": candidate.home_base[1],
            },
            "total_score": self.scored.total_score,
            "score_breakdown": self.scored.score_breakdown,
            "explanation": self.scored.explanation,
            "deadhead_km": self.scored.deadhead_km,
            "total_km": self.scored.total_km,
            "is_backhaul": self.scored.is_backhaul,
            "empty_km_saved": self.scored.empty_km_saved,
            "co2_saved_kg": self.scored.co2_saved_kg,
            "suggested_price_uzs": self.scored.suggested_price_uzs,
            "eta_pickup": self.scored.eta_pickup,
            "eta_delivery": self.scored.eta_delivery,
        }


class MatchRun(list[MatchResult]):
    """The ranked results, carrying the run's own telemetry.

    Subclasses `list` so the documented ``-> list[MatchResult]`` signature stays
    literally true while the match screen can still quote the real candidate
    count and latency rather than inventing them.
    """

    candidates_evaluated: int = 0
    radius_km: float = 0.0
    elapsed_ms: float = 0.0
    filter_ms: float = 0.0
    score_ms: float = 0.0
    persist_ms: float = 0.0
    weights_hash: str = ""

    def stats(self) -> dict[str, Any]:
        return {
            "candidates_evaluated": self.candidates_evaluated,
            "radius_km": self.radius_km,
            "elapsed_ms": round(self.elapsed_ms, 1),
            "filter_ms": round(self.filter_ms, 1),
            "score_ms": round(self.score_ms, 1),
            "persist_ms": round(self.persist_ms, 1),
            "engine_version": ENGINE_VERSION,
            "weights_hash": self.weights_hash,
        }


async def _persist_matches(
    session: AsyncSession,
    load: LoadContext,
    results: list[MatchResult],
) -> None:
    """Upsert the ranked matches and drop any stale rows for this load.

    Re-running the engine must leave exactly the current top N behind, otherwise
    `GET /loads/{id}/matches` accumulates ranks from previous runs.
    """
    if not results:
        await session.execute(delete(Match).where(Match.load_id == load.load_id))
        return

    rows = []
    for result in results:
        scored = result.scored
        rows.append(
            {
                "load_id": load.load_id,
                "vehicle_id": scored.candidate.vehicle_id,
                "carrier_id": scored.candidate.carrier_id,
                "rank": result.rank,
                "total_score": Decimal(f"{scored.total_score:.4f}"),
                "score_breakdown": scored.score_breakdown,
                "explanation": scored.explanation,
                "deadhead_km": Decimal(f"{scored.deadhead_km:.2f}"),
                "total_km": Decimal(f"{scored.total_km:.2f}"),
                "is_backhaul": scored.is_backhaul,
                "empty_km_saved": Decimal(f"{scored.empty_km_saved:.2f}"),
                "suggested_price_uzs": scored.suggested_price_uzs,
                "eta_pickup": scored.eta_pickup,
                "eta_delivery": scored.eta_delivery,
                "engine_version": ENGINE_VERSION,
            }
        )

    statement = pg_insert(Match).values(rows)
    statement = statement.on_conflict_do_update(
        index_elements=[Match.load_id, Match.vehicle_id],
        set_={
            "rank": statement.excluded.rank,
            "total_score": statement.excluded.total_score,
            "score_breakdown": statement.excluded.score_breakdown,
            "explanation": statement.excluded.explanation,
            "deadhead_km": statement.excluded.deadhead_km,
            "total_km": statement.excluded.total_km,
            "is_backhaul": statement.excluded.is_backhaul,
            "empty_km_saved": statement.excluded.empty_km_saved,
            "suggested_price_uzs": statement.excluded.suggested_price_uzs,
            "eta_pickup": statement.excluded.eta_pickup,
            "eta_delivery": statement.excluded.eta_delivery,
            "engine_version": statement.excluded.engine_version,
        },
    )
    await session.execute(statement)

    keep = [result.scored.candidate.vehicle_id for result in results]
    await session.execute(
        delete(Match).where(Match.load_id == load.load_id, Match.vehicle_id.notin_(keep))
    )


async def match_load(
    session: AsyncSession,
    load_id: uuid.UUID,
    *,
    top_n: int = 10,
    weights: MatchWeights = DEFAULT_WEIGHTS,
    radius_km: float | None = None,
    persist: bool = True,
) -> MatchRun:
    """Rank trucks for one load: Layer 1 filter, Layer 2 score, persist top N."""
    weights.validate()
    started = time.perf_counter()

    load = await fetch_load(session, load_id)

    filter_started = time.perf_counter()
    candidates, used_radius = await fetch_candidates(session, load_id, radius_km)
    filter_ms = (time.perf_counter() - filter_started) * 1000.0

    score_started = time.perf_counter()
    history = await fetch_cargo_history(
        session, [candidate.carrier_id for candidate in candidates]
    )
    now = datetime.now(UTC)
    scored = [
        score_candidate(
            candidate,
            load,
            weights=weights,
            cargo_history=history.get(candidate.carrier_id),
            now=now,
        )
        for candidate in candidates
    ]
    # Deterministic ordering: ties break on deadhead, then on vehicle id, so the
    # same inputs always produce the same ranking (a P5 requirement).
    scored.sort(
        key=lambda item: (-item.total_score, item.deadhead_km, str(item.candidate.vehicle_id))
    )
    results = [
        MatchResult(rank=index, scored=item)
        for index, item in enumerate(scored[:top_n], start=1)
    ]
    score_ms = (time.perf_counter() - score_started) * 1000.0

    persist_started = time.perf_counter()
    if persist:
        await _persist_matches(session, load, results)
        await session.commit()
    persist_ms = (time.perf_counter() - persist_started) * 1000.0

    run = MatchRun(results)
    run.candidates_evaluated = len(candidates)
    run.radius_km = used_radius
    run.filter_ms = filter_ms
    run.score_ms = score_ms
    run.persist_ms = persist_ms
    run.elapsed_ms = (time.perf_counter() - started) * 1000.0
    run.weights_hash = weights.weights_hash()

    logger.info(
        "match_load load=%s candidates=%d radius=%.0fkm "
        "filter=%.1fms score=%.1fms persist=%.1fms total=%.1fms",
        load_id, len(candidates), used_radius,
        filter_ms, score_ms, persist_ms, run.elapsed_ms,
    )
    return run


async def match_load_cached(
    session: AsyncSession,
    load_id: uuid.UUID,
    *,
    top_n: int = 10,
    weights: MatchWeights = DEFAULT_WEIGHTS,
) -> dict[str, Any]:
    """`match_load` fronted by the Redis cache keyed `match:{load_id}:{hash}`.

    Returns the serialised API payload. A cache miss recomputes and stores it
    for 120 s; a Redis outage simply means every call recomputes.
    """
    key = match_cache_key(load_id, weights.weights_hash())
    cached = await cache_get_json(key)
    if cached is not None:
        cached["cached"] = True
        return cached

    run = await match_load(session, load_id, top_n=top_n, weights=weights)
    payload: dict[str, Any] = {
        "load_id": str(load_id),
        "matches": [result.as_dict() for result in run],
        "stats": run.stats(),
        "weights": weights.as_dict(),
        "cached": False,
    }
    await cache_set_json(key, payload)
    return payload


async def match_fleet(
    session: AsyncSession,
    load_ids: list[uuid.UUID] | None = None,
    *,
    weights: MatchWeights = DEFAULT_WEIGHTS,
    limit: int = FLEET_LOAD_LIMIT,
) -> FleetAssignment:
    """Solve every open load against the whole fleet at once (Layer 3).

    Scores are computed with the same Layer 1 + Layer 2 path used for a single
    load, so the greedy-vs-optimised comparison is apples to apples.
    """
    weights.validate()

    if load_ids is None:
        rows = (
            await session.execute(
                text(
                    "SELECT id FROM cargo_loads WHERE status = 'OPEN' "
                    "ORDER BY pickup_from LIMIT :limit"
                ),
                {"limit": limit},
            )
        ).scalars().all()
        load_ids = [row for row in rows]
    else:
        load_ids = load_ids[:limit]

    if not load_ids:
        return FleetAssignment()

    scores: dict[tuple[uuid.UUID, uuid.UUID], PairScore] = {}
    vehicle_ids: list[uuid.UUID] = []
    seen_vehicles: set[uuid.UUID] = set()
    now = datetime.now(UTC)

    for load_id in load_ids:
        load = await fetch_load(session, load_id)
        candidates, _ = await fetch_candidates(session, load_id)
        if not candidates:
            continue
        history = await fetch_cargo_history(
            session, [candidate.carrier_id for candidate in candidates]
        )
        for candidate in candidates:
            scored = score_candidate(
                candidate,
                load,
                weights=weights,
                cargo_history=history.get(candidate.carrier_id),
                now=now,
            )
            scores[(load_id, candidate.vehicle_id)] = PairScore(
                score=scored.total_score, deadhead_km=scored.deadhead_km
            )
            if candidate.vehicle_id not in seen_vehicles:
                seen_vehicles.add(candidate.vehicle_id)
                vehicle_ids.append(candidate.vehicle_id)

    return optimize_fleet(list(load_ids), vehicle_ids, scores)


# --------------------------------------------------------------------------- #
# trade: goods and transport priced as one landed cost
# --------------------------------------------------------------------------- #


@dataclass(slots=True)
class TradeMatchResult:
    """A bundled quote: which seller, which truck, what it lands at."""

    listing_id: uuid.UUID
    seller_id: uuid.UUID
    seller_name: str
    title: str
    category: str
    city: str
    unit: str
    unit_price_uzs: int
    available_quantity: float
    matched_quantity: float
    distance_km: float
    goods_cost_uzs: int
    logistics_cost_uzs: int
    total_landed_uzs: int
    score: float
    score_breakdown: dict[str, Any]
    suggested_vehicle_id: uuid.UUID | None
    suggested_vehicle_plate: str | None
    suggested_vehicle_type: str | None
    is_backhaul: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "listing_id": str(self.listing_id),
            "seller_id": str(self.seller_id),
            "seller_name": self.seller_name,
            "title": self.title,
            "category": self.category,
            "city": self.city,
            "unit": self.unit,
            "unit_price_uzs": self.unit_price_uzs,
            "available_quantity": self.available_quantity,
            "matched_quantity": self.matched_quantity,
            "distance_km": round(self.distance_km, 2),
            "goods_cost_uzs": self.goods_cost_uzs,
            "logistics_cost_uzs": self.logistics_cost_uzs,
            "total_landed_uzs": self.total_landed_uzs,
            "score": round(self.score, 4),
            "score_breakdown": self.score_breakdown,
            "suggested_vehicle_id": str(self.suggested_vehicle_id)
            if self.suggested_vehicle_id
            else None,
            "suggested_vehicle_plate": self.suggested_vehicle_plate,
            "suggested_vehicle_type": self.suggested_vehicle_type,
            "is_backhaul": self.is_backhaul,
        }


_TRADE_REQUEST_SQL = text(
    """
    SELECT r.id, r.buyer_id, r.category, r.quantity, r.unit,
           r.max_unit_price_uzs, r.delivery_city, r.needed_by, r.status::text AS status,
           ST_Y(r.delivery_location::geometry) AS lat,
           ST_X(r.delivery_location::geometry) AS lng
    FROM trade_requests r WHERE r.id = :request_id
    """
)

# Candidate sellers: right category, in stock, not over the buyer's ceiling.
# Ordered by distance so the nearest viable supply comes first.
_TRADE_LISTINGS_SQL = text(
    """
    SELECT l.id, l.seller_id, l.title, l.category, l.quantity, l.unit,
           l.unit_price_uzs, l.city,
           ST_Y(l.location::geometry) AS lat,
           ST_X(l.location::geometry) AS lng,
           ST_Distance(l.location, ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography)
               / 1000.0 AS straight_km,
           u.full_name AS seller_name
    FROM trade_listings l
    JOIN users u ON u.id = l.seller_id
    WHERE l.category = :category
      AND l.status = 'ACTIVE'
      AND l.unit_price_uzs <= :max_unit_price
      AND l.available_until >= now()
    ORDER BY straight_km
    LIMIT :limit
    """
)

# Cheapest truck that can actually carry this consignment on this lane.
# RETURNING_EMPTY vehicles heading toward the delivery point are preferred by
# the ordering, because those are the ones with empty km to give back.
_TRADE_VEHICLE_SQL = text(
    """
    SELECT v.id, v.plate_number, v.v_type::text AS v_type, v.cost_per_km_uzs,
           v.status::text AS status,
           ST_Distance(v.current_location,
                       ST_SetSRID(ST_MakePoint(:pickup_lng, :pickup_lat), 4326)::geography)
               / 1000.0 * 1.32 AS deadhead_km,
           ST_Distance(v.home_base,
                       ST_SetSRID(ST_MakePoint(:delivery_lng, :delivery_lat), 4326)::geography)
               / 1000.0 AS home_to_delivery_km
    FROM vehicles v
    WHERE v.status IN ('AVAILABLE', 'RETURNING_EMPTY')
      AND v.current_location IS NOT NULL
      AND v.capacity_kg >= :weight_kg
      AND ST_DWithin(v.current_location,
                     ST_SetSRID(ST_MakePoint(:pickup_lng, :pickup_lat), 4326)::geography,
                     :radius_m)
    ORDER BY (ST_Distance(v.current_location,
                          ST_SetSRID(ST_MakePoint(:pickup_lng, :pickup_lat), 4326)::geography)
              / 1000.0 * 1.32 + :lane_km) * v.cost_per_km_uzs
    LIMIT 1
    """
)


async def match_trade(
    session: AsyncSession,
    request_id: uuid.UUID,
    *,
    top_n: int = 6,
) -> list[TradeMatchResult]:
    """Match a buyer's request to a seller *and* the truck to move it.

    This is the platform's differentiator: every competitor quotes goods and
    freight separately, so the buyer discovers the real landed cost only after
    committing to the seller. Here both halves are priced in one pass, which
    means the cheapest goods do not automatically win — a slightly pricier
    seller 40 km away routinely beats a cheap one 400 km away.
    """
    row = (
        await session.execute(_TRADE_REQUEST_SQL, {"request_id": request_id})
    ).mappings().first()
    if row is None:
        raise NotFoundError(
            f"Trade request {request_id} does not exist", code="TRADE_REQUEST_NOT_FOUND"
        )

    delivery = (float(row["lat"]), float(row["lng"]))
    requested_quantity = float(row["quantity"])
    unit = row["unit"]
    kg_per_unit = UNIT_KG.get(unit, 1000.0)

    listings = (
        await session.execute(
            _TRADE_LISTINGS_SQL,
            {
                "category": row["category"],
                "max_unit_price": int(row["max_unit_price_uzs"]),
                "lat": delivery[0],
                "lng": delivery[1],
                "limit": top_n * 3,
            },
        )
    ).mappings().all()

    results: list[TradeMatchResult] = []
    max_price = max(int(row["max_unit_price_uzs"]), 1)

    for listing in listings:
        origin = (float(listing["lat"]), float(listing["lng"]))
        lane_km = road_km(origin, delivery)
        available = float(listing["quantity"])
        matched_quantity = min(requested_quantity, available)
        if matched_quantity <= 0:
            continue

        weight_kg = int(matched_quantity * kg_per_unit)
        goods_cost = int(matched_quantity * int(listing["unit_price_uzs"]))

        vehicle = (
            await session.execute(
                _TRADE_VEHICLE_SQL,
                {
                    "pickup_lat": origin[0],
                    "pickup_lng": origin[1],
                    "delivery_lat": delivery[0],
                    "delivery_lng": delivery[1],
                    "weight_kg": weight_kg,
                    "lane_km": lane_km,
                    "radius_m": 400_000,
                },
            )
        ).mappings().first()

        if vehicle is None:
            # No truck can carry it — quoting goods alone would be the exact
            # dishonesty this feature exists to remove.
            continue

        deadhead_km = float(vehicle["deadhead_km"])
        logistics_cost = int((deadhead_km + lane_km) * int(vehicle["cost_per_km_uzs"]))
        total_landed = goods_cost + logistics_cost
        is_backhaul = (
            vehicle["status"] == "RETURNING_EMPTY"
            and float(vehicle["home_to_delivery_km"]) <= 100.0
        )

        # Three things a buyer actually cares about, in the order they care.
        price_score = max(0.0, 1.0 - int(listing["unit_price_uzs"]) / max_price)
        proximity_score = max(0.0, 1.0 - min(lane_km, 1200.0) / 1200.0)
        quantity_score = matched_quantity / requested_quantity if requested_quantity else 0.0
        score = 0.45 * price_score + 0.35 * proximity_score + 0.20 * quantity_score
        if is_backhaul:
            score = min(1.0, score * 1.1)

        results.append(
            TradeMatchResult(
                listing_id=listing["id"],
                seller_id=listing["seller_id"],
                seller_name=listing["seller_name"],
                title=listing["title"],
                category=listing["category"],
                city=listing["city"],
                unit=unit,
                unit_price_uzs=int(listing["unit_price_uzs"]),
                available_quantity=available,
                matched_quantity=matched_quantity,
                distance_km=lane_km,
                goods_cost_uzs=goods_cost,
                logistics_cost_uzs=logistics_cost,
                total_landed_uzs=total_landed,
                score=score,
                score_breakdown={
                    "price": {
                        "raw": {"unit_price_uzs": int(listing["unit_price_uzs"])},
                        "norm": round(price_score, 4),
                        "weight": 0.45,
                        "contribution": round(0.45 * price_score, 4),
                    },
                    "proximity": {
                        "raw": {"lane_km": round(lane_km, 2)},
                        "norm": round(proximity_score, 4),
                        "weight": 0.35,
                        "contribution": round(0.35 * proximity_score, 4),
                    },
                    "quantity": {
                        "raw": {
                            "matched": matched_quantity,
                            "requested": requested_quantity,
                        },
                        "norm": round(quantity_score, 4),
                        "weight": 0.20,
                        "contribution": round(0.20 * quantity_score, 4),
                    },
                },
                suggested_vehicle_id=vehicle["id"],
                suggested_vehicle_plate=vehicle["plate_number"],
                suggested_vehicle_type=vehicle["v_type"],
                is_backhaul=is_backhaul,
            )
        )

    results.sort(key=lambda item: (-item.score, item.total_landed_uzs))
    return results[:top_n]


def naive_trade_alternative(results: list[TradeMatchResult]) -> TradeMatchResult | None:
    """The nearest-seller-only choice, for the comparison strip on the trade page.

    A buyer without the platform picks on goods price alone. Showing what that
    would have cost is how the bundling saving becomes concrete.
    """
    if not results:
        return None
    return min(results, key=lambda item: item.unit_price_uzs)


def travel_hours(distance_km: float) -> float:
    """Planning-speed travel time, exposed for ETA display."""
    return distance_km / AVG_SPEED_KMH


def straight_line_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance, for UI readouts that should not include road factor."""
    return haversine_km(a, b)
