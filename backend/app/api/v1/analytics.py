"""Impact analytics (CLAUDE.md §7).

Every figure here is a query result. Nothing is hardcoded, because the whole
point of the impact dashboard is that a judge can ask "where does that number
come from?" and get an answer.

Methodology, stated once so the footnote on the page can quote it:
  * empty km saved  — accumulated per trip by the matching engine, as
    road(vehicle→home) − (deadhead + road(dropoff→home))
  * CO₂ avoided     — empty_km_saved / 100 × fuel_l_per_100km × 2.68 kg/L
  * sum to carriers — empty_km_saved × the vehicle's own cost_per_km_uzs
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy import text

from app.api.deps import DbSession

router = APIRouter()

#: kg of CO₂ per litre of diesel burned.
CO2_KG_PER_LITRE_DIESEL = 2.68


@router.get(
    "/analytics/impact",
    tags=["analytics"],
    summary="Platform impact: empty km eliminated, CO₂ avoided, sum returned",
)
async def impact(
    session: DbSession,
    days: int = Query(30, ge=7, le=180, description="Window for the daily series"),
) -> dict[str, Any]:
    totals = (
        await session.execute(
            text(
                """
                SELECT
                  COALESCE(SUM(t.empty_km_saved), 0)                    AS empty_km_saved,
                  COALESCE(SUM(t.co2_saved_kg), 0)                      AS co2_saved_kg,
                  COALESCE(SUM(t.empty_km_saved * v.cost_per_km_uzs),0) AS uzs_returned,
                  COALESCE(SUM(l.weight_kg / 1000.0 * t.planned_km), 0) AS ton_km,
                  COALESCE(SUM(t.planned_km), 0)                        AS total_km,
                  COUNT(*)                                              AS trips
                FROM trips t
                JOIN vehicles v    ON v.id = t.vehicle_id
                JOIN cargo_loads l ON l.id = t.load_id
                WHERE t.status = 'DELIVERED'
                """
            )
        )
    ).mappings().one()

    # Seconds from a load being posted to its first AI match appearing.
    speed = (
        await session.execute(
            text(
                """
                SELECT COALESCE(AVG(EXTRACT(EPOCH FROM (first_match - l.created_at))), 0)
                         AS avg_match_seconds
                FROM cargo_loads l
                JOIN LATERAL (
                  SELECT MIN(m.created_at) AS first_match
                  FROM matches m WHERE m.load_id = l.id
                ) fm ON TRUE
                WHERE fm.first_match IS NOT NULL
                """
            )
        )
    ).mappings().one()

    acceptance = (
        await session.execute(
            text(
                """
                SELECT
                  COUNT(*) FILTER (WHERE status = 'ACCEPTED')::float
                    / NULLIF(COUNT(*), 0) AS rate,
                  COUNT(*)                AS total
                FROM matches
                """
            )
        )
    ).mappings().one()

    daily = (
        await session.execute(
            text(
                """
                SELECT d::date AS day,
                       COALESCE(SUM(t.empty_km_saved), 0) AS empty_km_saved,
                       COALESCE(SUM(t.planned_km), 0)     AS moved_km,
                       COUNT(t.id)                        AS trips
                FROM generate_series(
                       (now() - make_interval(days => :days))::date,
                       now()::date, '1 day'
                     ) AS d
                LEFT JOIN trips t
                       ON t.completed_at::date = d::date
                      AND t.status = 'DELIVERED'
                GROUP BY d ORDER BY d
                """
            ),
            {"days": days},
        )
    ).mappings().all()

    corridors = (
        await session.execute(
            text(
                """
                SELECT l.pickup_city, l.dropoff_city,
                       COUNT(*) AS trips,
                       COALESCE(SUM(l.weight_kg) / 1000.0, 0) AS tons,
                       COALESCE(SUM(t.empty_km_saved), 0)     AS empty_km_saved
                FROM trips t
                JOIN cargo_loads l ON l.id = t.load_id
                WHERE t.status = 'DELIVERED'
                GROUP BY l.pickup_city, l.dropoff_city
                ORDER BY trips DESC
                LIMIT 8
                """
            )
        )
    ).mappings().all()

    utilization = (
        await session.execute(
            text(
                """
                SELECT status::text AS status, COUNT(*) AS n
                FROM vehicles GROUP BY status ORDER BY n DESC
                """
            )
        )
    ).mappings().all()

    # Does a higher engine score actually predict acceptance? The scatter this
    # feeds is the honest answer, whichever way it comes out.
    score_vs_acceptance = (
        await session.execute(
            text(
                """
                SELECT width_bucket(total_score, 0, 1, 10) AS bucket,
                       ROUND(AVG(total_score)::numeric, 3) AS avg_score,
                       COUNT(*)                            AS n,
                       COUNT(*) FILTER (WHERE status = 'ACCEPTED')::float
                         / NULLIF(COUNT(*), 0)             AS acceptance_rate
                FROM matches
                GROUP BY bucket HAVING COUNT(*) > 0
                ORDER BY bucket
                """
            )
        )
    ).mappings().all()

    live_empty = (
        await session.execute(
            text(
                """
                SELECT COUNT(*) AS trucks,
                       COALESCE(SUM(
                         ST_Distance(current_location, home_base) / 1000.0 * 1.32
                       ), 0) AS empty_km_now
                FROM vehicles
                WHERE status = 'RETURNING_EMPTY' AND current_location IS NOT NULL
                """
            )
        )
    ).mappings().one()

    return {
        "totals": {
            "empty_km_saved": round(float(totals["empty_km_saved"]), 1),
            "co2_saved_kg": round(float(totals["co2_saved_kg"]), 1),
            "uzs_returned_to_carriers": int(totals["uzs_returned"]),
            "ton_km": round(float(totals["ton_km"]), 1),
            "total_km_moved": round(float(totals["total_km"]), 1),
            "delivered_trips": int(totals["trips"]),
            "avg_match_seconds": round(float(speed["avg_match_seconds"]), 1),
            "match_acceptance_rate": round(float(acceptance["rate"] or 0.0), 4),
            "matches_total": int(acceptance["total"]),
        },
        "live": {
            "trucks_returning_empty": int(live_empty["trucks"]),
            "empty_km_on_the_road_now": round(float(live_empty["empty_km_now"]), 1),
        },
        # Two real series. `empty_km_saved` is what the engine eliminated;
        # `moved_km` is loaded distance actually driven. The chart stacks them
        # as "kilometres that earned" vs "kilometres we stopped wasting".
        # There is deliberately no synthetic "without platform" line — we do not
        # store per-trip actual deadhead, so any such figure would be invented.
        "daily": [
            {
                "day": row["day"].isoformat(),
                "empty_km_saved": round(float(row["empty_km_saved"]), 1),
                "moved_km": round(float(row["moved_km"]), 1),
                "trips": int(row["trips"]),
            }
            for row in daily
        ],
        "corridors": [
            {
                "from": row["pickup_city"],
                "to": row["dropoff_city"],
                "trips": int(row["trips"]),
                "tons": round(float(row["tons"]), 1),
                "empty_km_saved": round(float(row["empty_km_saved"]), 1),
            }
            for row in corridors
        ],
        "fleet_status": [
            {"status": row["status"], "count": int(row["n"])} for row in utilization
        ],
        "score_vs_acceptance": [
            {
                "avg_score": float(row["avg_score"]),
                "acceptance_rate": round(float(row["acceptance_rate"] or 0.0), 4),
                "n": int(row["n"]),
            }
            for row in score_vs_acceptance
        ],
        "methodology": {
            "co2_kg_per_litre_diesel": CO2_KG_PER_LITRE_DIESEL,
            "road_factor": 1.32,
            "empty_km_formula": (
                "road(vehicle→home) − (deadhead + road(dropoff→home)), floored at 0"
            ),
            # Stated in the payload so it reaches the screen rather than living
            # only in a commit message. `score_vs_acceptance` describes seeded
            # history, not observed field behaviour, and must not be presented
            # as validation of the engine.
            "data_basis": (
                "Figures are computed from the seeded demo dataset. "
                "score_vs_acceptance reflects simulated history and is a "
                "demonstration of the metric, not empirical validation."
            ),
        },
    }


@router.get(
    "/analytics/public",
    tags=["analytics"],
    summary="Headline figures for the public landing page",
)
async def public_stats(session: DbSession) -> dict[str, Any]:
    """A small, fast subset — the landing page must load in under two seconds."""
    row = (
        await session.execute(
            text(
                """
                SELECT
                  (SELECT COUNT(*) FROM vehicles)                                AS vehicles,
                  (SELECT COUNT(*) FROM cargo_loads WHERE status = 'OPEN')       AS open_loads,
                  (SELECT COUNT(*) FROM users WHERE 'CARRIER' = ANY(roles))      AS carriers,
                  (SELECT COALESCE(SUM(empty_km_saved), 0) FROM trips
                     WHERE status = 'DELIVERED')                                 AS empty_km_saved,
                  (SELECT COALESCE(SUM(co2_saved_kg), 0) FROM trips
                     WHERE status = 'DELIVERED')                                 AS co2_saved_kg,
                  (SELECT COUNT(*) FROM vehicles WHERE status = 'RETURNING_EMPTY')
                                                                                 AS empty_now
                """
            )
        )
    ).mappings().one()

    return {
        "vehicles": int(row["vehicles"]),
        "open_loads": int(row["open_loads"]),
        "carriers": int(row["carriers"]),
        "empty_km_saved": round(float(row["empty_km_saved"]), 1),
        "co2_saved_kg": round(float(row["co2_saved_kg"]), 1),
        "trucks_returning_empty_now": int(row["empty_now"]),
    }
