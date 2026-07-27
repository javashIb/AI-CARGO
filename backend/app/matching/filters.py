"""Layer 1 — hard constraints, executed in PostGIS (CLAUDE.md §6).

The database does the elimination. `candidate_vehicles()` applies capacity,
volume, trailer type, ADR permit, temperature envelope, time feasibility and a
GIST-indexed radius filter, turning thousands of trucks into tens before a
single row reaches Python.

**Never** widen this by loading vehicles and filtering in a loop. If a
constraint can be expressed in SQL, it belongs in the SQL.
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import NotFoundError
from app.matching.geo import Coord

logger = logging.getLogger(__name__)

#: Radii tried in order. We stop as soon as the pool is big enough to rank,
#: so a dense lane never pays for a 600 km scan.
RADIUS_LADDER_KM: tuple[float, ...] = (150.0, 300.0, 600.0)

#: Enough candidates to produce a meaningful top 10 without widening further.
SUFFICIENT_CANDIDATES: int = 15


@dataclass(frozen=True, slots=True)
class Candidate:
    """A vehicle that passed every hard constraint. Ready for scoring."""

    vehicle_id: uuid.UUID
    carrier_id: uuid.UUID
    deadhead_km: float
    capacity_kg: int
    volume_m3: float
    cost_per_km_uzs: int
    carrier_rating: float
    carrier_completed_trips: int
    status: str
    home_base: Coord
    current_location: Coord
    plate_number: str
    v_type: str
    make_model: str | None
    carrier_name: str
    carrier_company: str | None
    fuel_l_per_100km: float
    available_from: datetime

    @property
    def is_returning_empty(self) -> bool:
        """True when this truck is already deadheading back toward its base."""
        return self.status == "RETURNING_EMPTY"


@dataclass(frozen=True, slots=True)
class LoadContext:
    """Everything about a load that scoring needs, fetched once."""

    load_id: uuid.UUID
    shipper_id: uuid.UUID
    title: str
    c_type: str
    weight_kg: int
    volume_m3: float
    route_km: float
    pickup: Coord
    dropoff: Coord
    pickup_city: str
    dropoff_city: str
    pickup_from: datetime
    pickup_until: datetime
    deliver_by: datetime
    budget_min_uzs: int
    budget_max_uzs: int
    status: str


# `candidate_vehicles()` returns geography columns; we decorate its output with
# lat/lng and the carrier fields scoring needs. The hard filtering still happens
# entirely inside the function — this wrapper only projects.
_CANDIDATE_SQL = text(
    """
    SELECT
        c.vehicle_id,
        c.carrier_id,
        c.deadhead_km,
        c.capacity_kg,
        c.volume_m3,
        c.cost_per_km_uzs,
        c.carrier_rating,
        c.status::text                          AS status,
        ST_Y(c.home_base::geometry)             AS home_lat,
        ST_X(c.home_base::geometry)             AS home_lng,
        ST_Y(c.current_location::geometry)      AS pos_lat,
        ST_X(c.current_location::geometry)      AS pos_lng,
        u.completed_trips,
        u.full_name                             AS carrier_name,
        u.company_name                          AS carrier_company,
        v.plate_number,
        v.v_type::text                          AS v_type,
        v.make_model,
        v.fuel_l_per_100km,
        v.available_from
    FROM candidate_vehicles(:load_id, :radius_km) c
    JOIN users    u ON u.id = c.carrier_id
    JOIN vehicles v ON v.id = c.vehicle_id
    """
)

_LOAD_SQL = text(
    """
    SELECT
        id, shipper_id, title, c_type::text AS c_type,
        weight_kg, volume_m3, route_km,
        ST_Y(pickup_location::geometry)  AS pickup_lat,
        ST_X(pickup_location::geometry)  AS pickup_lng,
        ST_Y(dropoff_location::geometry) AS dropoff_lat,
        ST_X(dropoff_location::geometry) AS dropoff_lng,
        pickup_city, dropoff_city,
        pickup_from, pickup_until, deliver_by,
        budget_min_uzs, budget_max_uzs,
        status::text AS status
    FROM cargo_loads
    WHERE id = :load_id
    """
)


async def fetch_load(session: AsyncSession, load_id: uuid.UUID) -> LoadContext:
    """Load the shipment being matched, or raise LOAD_NOT_FOUND."""
    row = (await session.execute(_LOAD_SQL, {"load_id": load_id})).mappings().first()
    if row is None:
        raise NotFoundError(f"Load {load_id} does not exist", code="LOAD_NOT_FOUND")

    return LoadContext(
        load_id=row["id"],
        shipper_id=row["shipper_id"],
        title=row["title"],
        c_type=row["c_type"],
        weight_kg=int(row["weight_kg"]),
        volume_m3=float(row["volume_m3"]),
        route_km=float(row["route_km"]),
        pickup=(float(row["pickup_lat"]), float(row["pickup_lng"])),
        dropoff=(float(row["dropoff_lat"]), float(row["dropoff_lng"])),
        pickup_city=row["pickup_city"],
        dropoff_city=row["dropoff_city"],
        pickup_from=row["pickup_from"],
        pickup_until=row["pickup_until"],
        deliver_by=row["deliver_by"],
        budget_min_uzs=int(row["budget_min_uzs"]),
        budget_max_uzs=int(row["budget_max_uzs"]),
        status=row["status"],
    )


async def fetch_candidates_at(
    session: AsyncSession, load_id: uuid.UUID, radius_km: float
) -> list[Candidate]:
    """Run Layer 1 at exactly one radius."""
    rows = (
        await session.execute(
            _CANDIDATE_SQL, {"load_id": load_id, "radius_km": radius_km}
        )
    ).mappings().all()

    return [
        Candidate(
            vehicle_id=row["vehicle_id"],
            carrier_id=row["carrier_id"],
            deadhead_km=float(row["deadhead_km"]),
            capacity_kg=int(row["capacity_kg"]),
            volume_m3=float(row["volume_m3"]),
            cost_per_km_uzs=int(row["cost_per_km_uzs"]),
            carrier_rating=float(row["carrier_rating"]),
            carrier_completed_trips=int(row["completed_trips"]),
            status=row["status"],
            home_base=(float(row["home_lat"]), float(row["home_lng"])),
            current_location=(float(row["pos_lat"]), float(row["pos_lng"])),
            plate_number=row["plate_number"],
            v_type=row["v_type"],
            make_model=row["make_model"],
            carrier_name=row["carrier_name"],
            carrier_company=row["carrier_company"],
            fuel_l_per_100km=float(row["fuel_l_per_100km"]),
            available_from=row["available_from"],
        )
        for row in rows
    ]


async def fetch_candidates(
    session: AsyncSession,
    load_id: uuid.UUID,
    radius_km: float | None = None,
) -> tuple[list[Candidate], float]:
    """Layer 1 with progressive radius widening.

    Tries 150 km, then 300, then 600, stopping as soon as at least
    `SUFFICIENT_CANDIDATES` trucks qualify. A fixed `radius_km` skips the ladder.

    Returns the candidates and the radius that produced them — the UI quotes
    that radius, so it must be the real one.
    """
    if radius_km is not None:
        return await fetch_candidates_at(session, load_id, radius_km), radius_km

    candidates: list[Candidate] = []
    used_radius = RADIUS_LADDER_KM[-1]

    for radius in RADIUS_LADDER_KM:
        candidates = await fetch_candidates_at(session, load_id, radius)
        used_radius = radius
        logger.info(
            "layer1 load=%s radius=%.0fkm candidates=%d", load_id, radius, len(candidates)
        )
        if len(candidates) >= SUFFICIENT_CANDIDATES:
            break

    return candidates, used_radius


_AFFINITY_SQL = text(
    """
    SELECT t.carrier_id,
           l.c_type::text AS c_type,
           count(*)       AS n
    FROM trips t
    JOIN cargo_loads l ON l.id = t.load_id
    WHERE t.status = 'DELIVERED'
      AND t.carrier_id = ANY(:carrier_ids)
    GROUP BY t.carrier_id, l.c_type
    """
)


async def fetch_cargo_history(
    session: AsyncSession, carrier_ids: list[uuid.UUID]
) -> dict[uuid.UUID, dict[str, int]]:
    """Delivered-trip counts per carrier per cargo type.

    One aggregate for the whole matching run. Querying this per candidate would
    turn a 40 ms match into a 40-query N+1 and blow the latency budget.
    """
    if not carrier_ids:
        return {}

    rows = (
        await session.execute(_AFFINITY_SQL, {"carrier_ids": carrier_ids})
    ).mappings().all()

    history: dict[uuid.UUID, dict[str, int]] = {}
    for row in rows:
        history.setdefault(row["carrier_id"], {})[row["c_type"]] = int(row["n"])
    return history
