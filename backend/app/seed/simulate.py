"""Demo position simulator (P9).

Run with::

    python -m app.seed.simulate

Advances every moving vehicle a little along its route each tick, writes the
new position, and publishes it to the fleet channel so the live map animates.
A static map during the pitch reads as a mock-up; this is what makes it look
like an operating platform.

Vehicles under way head for their delivery point. Vehicles flagged
RETURNING_EMPTY head for their home base — and watching those crawl home with
nothing aboard is the clearest statement of the problem the product solves.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import random
import signal
from dataclasses import dataclass

from sqlalchemy import text

from app.cache import close_redis, publish_position
from app.db import SessionLocal, engine
from app.matching.geo import Coord, bearing_deg, haversine_km, interpolate_point

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("simulate")

TICK_SECONDS = 2.0

#: Kilometres covered per tick. ~90 km/h compressed so movement is visible on a
#: country-scale map within a five-minute demo rather than imperceptible.
KM_PER_TICK = 3.5

#: How close counts as arrived.
ARRIVAL_KM = 8.0


@dataclass
class Mover:
    vehicle_id: str
    position: Coord
    target: Coord
    status: str
    plate: str


_FETCH_SQL = text(
    """
    SELECT v.id, v.plate_number, v.status::text AS status,
           ST_Y(v.current_location::geometry) AS lat,
           ST_X(v.current_location::geometry) AS lng,
           ST_Y(v.home_base::geometry)        AS home_lat,
           ST_X(v.home_base::geometry)        AS home_lng,
           ST_Y(l.dropoff_location::geometry) AS drop_lat,
           ST_X(l.dropoff_location::geometry) AS drop_lng
    FROM vehicles v
    LEFT JOIN trips t
           ON t.vehicle_id = v.id AND t.status NOT IN ('DELIVERED', 'CANCELLED')
    LEFT JOIN cargo_loads l ON l.id = t.load_id
    WHERE v.status IN ('EN_ROUTE', 'RETURNING_EMPTY')
      AND v.current_location IS NOT NULL
    """
)


async def load_movers() -> list[Mover]:
    """Everything currently in motion, with where it is trying to get to."""
    async with SessionLocal() as session:
        rows = (await session.execute(_FETCH_SQL)).mappings().all()

    movers: list[Mover] = []
    for row in rows:
        position = (float(row["lat"]), float(row["lng"]))

        # En-route trucks aim at their delivery point; if a trip row is missing
        # they fall back to home, which keeps a stale record from freezing.
        if row["status"] == "EN_ROUTE" and row["drop_lat"] is not None:
            target = (float(row["drop_lat"]), float(row["drop_lng"]))
        else:
            target = (float(row["home_lat"]), float(row["home_lng"]))

        movers.append(
            Mover(
                vehicle_id=str(row["id"]),
                position=position,
                target=target,
                status=row["status"],
                plate=row["plate_number"],
            )
        )
    return movers


async def advance(movers: list[Mover], rng: random.Random) -> int:
    """Move everything one tick and persist the new positions."""
    updates: list[dict[str, object]] = []
    published: list[dict[str, object]] = []

    for mover in movers:
        remaining = haversine_km(mover.position, mover.target)
        if remaining <= ARRIVAL_KM:
            # Arrived. Turn it around so the map keeps circulating rather than
            # slowly filling up with parked trucks.
            mover.position, mover.target = mover.target, mover.position
            continue

        step = min(KM_PER_TICK * rng.uniform(0.75, 1.25), remaining)
        fraction = step / remaining
        heading = bearing_deg(mover.position, mover.target)
        mover.position = interpolate_point(mover.position, mover.target, fraction)

        updates.append(
            {
                "id": mover.vehicle_id,
                "wkt": f"SRID=4326;POINT({mover.position[1]} {mover.position[0]})",
                "speed": round(step / (TICK_SECONDS / 3600.0), 1),
                "heading": int(heading),
            }
        )
        published.append(
            {
                "vehicle_id": mover.vehicle_id,
                "lat": mover.position[0],
                "lng": mover.position[1],
                "status": mover.status,
                "plate_number": mover.plate,
                "heading": int(heading),
            }
        )

    if updates:
        async with SessionLocal() as session:
            await session.execute(
                text(
                    "UPDATE vehicles SET current_location = ST_GeogFromText(:wkt), "
                    "location_updated_at = now() WHERE id = CAST(:id AS uuid)"
                ),
                updates,
            )
            # Breadcrumbs are what the trip timeline and heatmap read back.
            await session.execute(
                text(
                    "INSERT INTO vehicle_positions (vehicle_id, location, speed_kmh, heading) "
                    "VALUES (CAST(:id AS uuid), ST_GeogFromText(:wkt), :speed, :heading)"
                ),
                updates,
            )
            await session.commit()

    for payload in published:
        await publish_position(payload)

    return len(updates)


async def run(ticks: int | None = None) -> None:
    rng = random.Random(7)
    movers = await load_movers()
    logger.info("simulating %d vehicles, one tick every %.1fs", len(movers), TICK_SECONDS)
    if not movers:
        logger.warning("nothing is EN_ROUTE or RETURNING_EMPTY — run the seed first")
        return

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop.set)

    tick = 0
    while not stop.is_set() and (ticks is None or tick < ticks):
        moved = await advance(movers, rng)
        tick += 1
        if tick % 10 == 0:
            logger.info("tick %d — %d vehicles moved", tick, moved)
        with contextlib.suppress(asyncio.TimeoutError):
            await asyncio.wait_for(stop.wait(), timeout=TICK_SECONDS)

    logger.info("stopped after %d ticks", tick)
    await close_redis()
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="YUKAI fleet position simulator")
    parser.add_argument(
        "--ticks", type=int, default=None, help="Stop after N ticks (default: run forever)"
    )
    args = parser.parse_args()
    asyncio.run(run(args.ticks))


if __name__ == "__main__":
    main()
