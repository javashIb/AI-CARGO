"""Trip execution and its status state machine (CLAUDE.md §7)."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import CurrentUser, DbSession
from app.errors import AppError, ForbiddenError, NotFoundError
from app.models.enums import TripStatus, UserRole
from app.schemas.common import GeoPoint

router = APIRouter()

#: Legal status transitions. A driver can abandon at any point, but cannot skip
#: forward — you do not get to be AT_DROPOFF without having LOADED.
ALLOWED_TRANSITIONS: dict[TripStatus, set[TripStatus]] = {
    TripStatus.ASSIGNED: {TripStatus.AT_PICKUP, TripStatus.CANCELLED},
    TripStatus.AT_PICKUP: {TripStatus.LOADED, TripStatus.CANCELLED},
    TripStatus.LOADED: {TripStatus.IN_TRANSIT, TripStatus.CANCELLED},
    TripStatus.IN_TRANSIT: {TripStatus.AT_DROPOFF, TripStatus.CANCELLED},
    TripStatus.AT_DROPOFF: {TripStatus.DELIVERED, TripStatus.CANCELLED},
    TripStatus.DELIVERED: set(),
    TripStatus.CANCELLED: set(),
}

#: Trip status -> the load status it implies.
LOAD_STATUS_FOR_TRIP: dict[TripStatus, str] = {
    TripStatus.IN_TRANSIT: "IN_TRANSIT",
    TripStatus.DELIVERED: "DELIVERED",
    TripStatus.CANCELLED: "CANCELLED",
}


class TripEventIn(BaseModel):
    status: TripStatus
    location: GeoPoint | None = None
    note: str | None = Field(default=None, max_length=2000)
    photo_url: str | None = None


_TRIP_SQL = """
    SELECT t.id, t.status::text AS status, t.agreed_price_uzs, t.planned_km,
           t.actual_km, t.empty_km_saved, t.co2_saved_kg,
           t.started_at, t.completed_at, t.created_at,
           t.carrier_id, t.shipper_id,
           l.id AS load_id, l.title, l.pickup_city, l.dropoff_city, l.route_km,
           ST_Y(l.pickup_location::geometry)  AS pickup_lat,
           ST_X(l.pickup_location::geometry)  AS pickup_lng,
           ST_Y(l.dropoff_location::geometry) AS dropoff_lat,
           ST_X(l.dropoff_location::geometry) AS dropoff_lng,
           v.id AS vehicle_id, v.plate_number, v.v_type::text AS v_type,
           ST_Y(v.current_location::geometry) AS vehicle_lat,
           ST_X(v.current_location::geometry) AS vehicle_lng,
           u.full_name AS carrier_name, u.company_name AS carrier_company,
           s.full_name AS shipper_name, s.company_name AS shipper_company
    FROM trips t
    JOIN cargo_loads l ON l.id = t.load_id
    JOIN vehicles v    ON v.id = t.vehicle_id
    JOIN users u       ON u.id = t.carrier_id
    JOIN users s       ON s.id = t.shipper_id
"""


def _serialize_trip(row: Any) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "status": row["status"],
        "agreed_price_uzs": row["agreed_price_uzs"],
        "planned_km": float(row["planned_km"]),
        "actual_km": float(row["actual_km"]) if row["actual_km"] is not None else None,
        "empty_km_saved": float(row["empty_km_saved"]),
        "co2_saved_kg": float(row["co2_saved_kg"]),
        "started_at": row["started_at"],
        "completed_at": row["completed_at"],
        "load": {
            "id": str(row["load_id"]),
            "title": row["title"],
            "pickup_city": row["pickup_city"],
            "dropoff_city": row["dropoff_city"],
            "route_km": float(row["route_km"]),
            "pickup": GeoPoint.from_row(row["pickup_lat"], row["pickup_lng"]),
            "dropoff": GeoPoint.from_row(row["dropoff_lat"], row["dropoff_lng"]),
        },
        "vehicle": {
            "id": str(row["vehicle_id"]),
            "plate_number": row["plate_number"],
            "v_type": row["v_type"],
            "location": GeoPoint.from_row(row["vehicle_lat"], row["vehicle_lng"]),
        },
        "carrier": {"name": row["carrier_name"], "company": row["carrier_company"]},
        "shipper": {"name": row["shipper_name"], "company": row["shipper_company"]},
    }


@router.get("/trips/active", tags=["trips"], summary="Trips currently in execution")
async def active_trips(
    session: DbSession, user: CurrentUser, limit: int = 100
) -> dict[str, Any]:
    rows = (
        await session.execute(
            text(
                f"""
                {_TRIP_SQL}
                WHERE t.status NOT IN ('DELIVERED', 'CANCELLED')
                  AND (t.carrier_id = :uid OR t.shipper_id = :uid OR :is_admin)
                ORDER BY t.created_at DESC LIMIT :limit
                """
            ),
            {
                "uid": user.id,
                "is_admin": user.has_role(UserRole.ADMIN),
                "limit": limit,
            },
        )
    ).mappings().all()
    return {"items": [_serialize_trip(row) for row in rows], "count": len(rows)}


@router.get(
    "/trips",
    tags=["trips"],
    summary="The caller's trips, scoped to how they participate",
    description=(
        "`scope=carrier` returns the jobs this user hauled — their work history. "
        "`scope=shipper` returns the shipments they paid for, which is what a "
        "cargo owner tracks. `scope=any` returns both."
    ),
)
async def list_trips(
    session: DbSession,
    user: CurrentUser,
    scope: str = Query("any", pattern="^(carrier|shipper|any)$"),
    status: str | None = Query(None, description="Filter by trip status"),
    active_only: bool = Query(False, description="Exclude delivered and cancelled"),
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, Any]:
    clauses: list[str] = []
    params: dict[str, Any] = {"uid": user.id, "limit": limit}

    # Scope by participation, never by role name — a user can legitimately be
    # both carrier and shipper, and each side sees a different list.
    if scope == "carrier":
        clauses.append("t.carrier_id = :uid")
    elif scope == "shipper":
        clauses.append("t.shipper_id = :uid")
    else:
        clauses.append("(t.carrier_id = :uid OR t.shipper_id = :uid)")

    if status:
        clauses.append("t.status = CAST(:status AS trip_status)")
        params["status"] = status
    if active_only:
        clauses.append("t.status NOT IN ('DELIVERED', 'CANCELLED')")

    rows = (
        await session.execute(
            text(
                f"""
                {_TRIP_SQL}
                WHERE {' AND '.join(clauses)}
                ORDER BY
                  -- Live work first; finished work reads as history below it.
                  (t.status NOT IN ('DELIVERED','CANCELLED')) DESC,
                  COALESCE(t.completed_at, t.created_at) DESC
                LIMIT :limit
                """
            ),
            params,
        )
    ).mappings().all()

    items = [_serialize_trip(row) for row in rows]
    active = [item for item in items if item["status"] not in ("DELIVERED", "CANCELLED")]

    return {
        "items": items,
        "count": len(items),
        "active_count": len(active),
        "scope": scope,
    }


@router.get("/trips/{trip_id}", tags=["trips"], summary="One trip with its event trail")
async def get_trip(trip_id: uuid.UUID, session: DbSession) -> dict[str, Any]:
    row = (
        await session.execute(text(f"{_TRIP_SQL} WHERE t.id = :id"), {"id": trip_id})
    ).mappings().first()
    if row is None:
        raise NotFoundError(f"Trip {trip_id} does not exist", code="TRIP_NOT_FOUND")

    events = (
        await session.execute(
            text(
                "SELECT status::text AS status, note, photo_url, created_at, "
                "ST_Y(location::geometry) AS lat, ST_X(location::geometry) AS lng "
                "FROM trip_events WHERE trip_id = :id ORDER BY created_at"
            ),
            {"id": trip_id},
        )
    ).mappings().all()

    # Recent GPS breadcrumbs, so the tracking screen can draw where the truck
    # has actually been rather than a straight line between two endpoints.
    trail = (
        await session.execute(
            text(
                """
                SELECT ST_Y(location::geometry) AS lat,
                       ST_X(location::geometry) AS lng,
                       speed_kmh, heading, recorded_at
                FROM vehicle_positions
                WHERE vehicle_id = (SELECT vehicle_id FROM trips WHERE id = :id)
                  AND recorded_at >= COALESCE(
                        (SELECT started_at FROM trips WHERE id = :id), now() - interval '2 days')
                ORDER BY recorded_at DESC
                LIMIT 300
                """
            ),
            {"id": trip_id},
        )
    ).mappings().all()

    trip = _serialize_trip(row)
    trip["events"] = [
        {
            "status": event["status"],
            "note": event["note"],
            "photo_url": event["photo_url"],
            "created_at": event["created_at"],
            "location": GeoPoint.from_row(event["lat"], event["lng"]),
        }
        for event in events
    ]
    # Oldest first — the map draws it as a path.
    trip["trail"] = [
        {
            "lat": float(point["lat"]),
            "lng": float(point["lng"]),
            "speed_kmh": float(point["speed_kmh"]) if point["speed_kmh"] is not None else None,
            "heading": point["heading"],
            "recorded_at": point["recorded_at"],
        }
        for point in reversed(trail)
    ]

    # How far along the planned route the truck currently is.
    progress = (
        await session.execute(
            text(
                """
                SELECT
                  ST_Distance(v.current_location, l.pickup_location)  / 1000.0 AS from_pickup_km,
                  ST_Distance(v.current_location, l.dropoff_location) / 1000.0 AS to_dropoff_km
                FROM trips t
                JOIN vehicles v    ON v.id = t.vehicle_id
                JOIN cargo_loads l ON l.id = t.load_id
                WHERE t.id = :id AND v.current_location IS NOT NULL
                """
            ),
            {"id": trip_id},
        )
    ).mappings().first()

    if progress:
        travelled = float(progress["from_pickup_km"])
        remaining = float(progress["to_dropoff_km"])
        total = travelled + remaining
        trip["progress"] = {
            "travelled_km": round(travelled * 1.32, 1),
            "remaining_km": round(remaining * 1.32, 1),
            "percent": round(travelled / total * 100, 1) if total > 0 else 0.0,
        }
    else:
        trip["progress"] = None

    return trip


@router.post(
    "/trips/{trip_id}/events",
    tags=["trips"],
    status_code=201,
    summary="Advance a trip's status",
    description=(
        "Validated state machine: ASSIGNED → AT_PICKUP → LOADED → IN_TRANSIT → "
        "AT_DROPOFF → DELIVERED, with CANCELLED reachable from any live state. "
        "Skipping a step is rejected."
    ),
)
async def add_event(
    trip_id: uuid.UUID, payload: TripEventIn, session: DbSession, user: CurrentUser
) -> dict[str, Any]:
    trip = (
        await session.execute(
            text(
                "SELECT status::text AS status, carrier_id, shipper_id, load_id, "
                "vehicle_id, planned_km FROM trips WHERE id = :id"
            ),
            {"id": trip_id},
        )
    ).mappings().first()
    if trip is None:
        raise NotFoundError(f"Trip {trip_id} does not exist", code="TRIP_NOT_FOUND")

    if (
        trip["carrier_id"] != user.id
        and trip["shipper_id"] != user.id
        and not user.has_role(UserRole.ADMIN)
    ):
        raise ForbiddenError("Bu reys sizga tegishli emas", code="NOT_TRIP_PARTICIPANT")

    current = TripStatus(trip["status"])
    if payload.status not in ALLOWED_TRANSITIONS[current]:
        allowed = ", ".join(sorted(s.value for s in ALLOWED_TRANSITIONS[current])) or "none"
        raise AppError(
            f"Cannot go from {current.value} to {payload.status.value}. Allowed: {allowed}",
            code="INVALID_TRIP_TRANSITION",
            field="status",
        )

    await session.execute(
        # The location parameter is cast explicitly: an untyped NULL used only
        # inside a CASE leaves Postgres unable to infer the parameter's type.
        text(
            "INSERT INTO trip_events (trip_id, status, location, note, photo_url) "
            "VALUES (:id, CAST(:status AS trip_status), "
            "        CASE WHEN CAST(:wkt AS text) IS NULL THEN NULL "
            "             ELSE ST_GeogFromText(CAST(:wkt AS text)) END, "
            "        :note, :photo)"
        ),
        {
            "id": trip_id,
            "status": payload.status.value,
            "wkt": f"SRID=4326;{payload.location.to_wkt()}" if payload.location else None,
            "note": payload.note,
            "photo": payload.photo_url,
        },
    )

    completed = payload.status is TripStatus.DELIVERED
    await session.execute(
        text(
            "UPDATE trips SET status = CAST(:status AS trip_status), "
            "completed_at = CASE WHEN CAST(:done AS boolean) THEN now() "
            "                    ELSE completed_at END, "
            "actual_km = CASE WHEN CAST(:done AS boolean) THEN planned_km "
            "                 ELSE actual_km END "
            "WHERE id = :id"
        ),
        {"id": trip_id, "status": payload.status.value, "done": completed},
    )

    if (load_status := LOAD_STATUS_FOR_TRIP.get(payload.status)) is not None:
        await session.execute(
            text("UPDATE cargo_loads SET status = CAST(:s AS load_status) WHERE id = :id"),
            {"s": load_status, "id": trip["load_id"]},
        )

    # A finished truck goes home empty unless something else picks it up — which
    # is precisely the deadhead the platform exists to resell.
    if payload.status in (TripStatus.DELIVERED, TripStatus.CANCELLED):
        await session.execute(
            text("UPDATE vehicles SET status = 'RETURNING_EMPTY' WHERE id = :id"),
            {"id": trip["vehicle_id"]},
        )

    if completed:
        await session.execute(
            text("UPDATE users SET completed_trips = completed_trips + 1 WHERE id = :id"),
            {"id": trip["carrier_id"]},
        )

    await session.commit()
    return {"trip_id": str(trip_id), "status": payload.status.value}
