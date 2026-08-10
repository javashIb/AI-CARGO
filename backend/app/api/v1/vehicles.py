"""Fleet endpoints (CLAUDE.md §7)."""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from app.api.deps import DbSession, OptionalUser, require_roles
from app.cache import publish_position
from app.errors import ForbiddenError, NotFoundError
from app.models.enums import UserRole, VehicleType
from app.schemas.common import GeoPoint

router = APIRouter()

_FLEET_SQL = """
    SELECT v.id, v.plate_number, v.make_model, v.v_type::text AS v_type,
           v.make, v.model, v.production_year, v.has_trailer, v.trailer_type,
           v.photo_url,
           v.verification_status::text AS verification_status,
           v.rejection_reason,
           v.capacity_kg, v.volume_m3, v.status::text AS status,
           v.has_adr, v.adr_classes, v.temp_min_c, v.temp_max_c,
           v.cost_per_km_uzs, v.fuel_l_per_100km, v.location_updated_at,
           ST_Y(v.current_location::geometry) AS lat,
           ST_X(v.current_location::geometry) AS lng,
           ST_Y(v.home_base::geometry)        AS home_lat,
           ST_X(v.home_base::geometry)        AS home_lng,
           u.id AS carrier_id, u.full_name AS carrier_name,
           u.company_name AS carrier_company, u.rating AS carrier_rating,
           t.id AS trip_id, t.status::text AS trip_status,
           l.pickup_city, l.dropoff_city
    FROM vehicles v
    JOIN users u ON u.id = v.carrier_id
    LEFT JOIN trips t
           ON t.vehicle_id = v.id
          AND t.status NOT IN ('DELIVERED', 'CANCELLED')
    LEFT JOIN cargo_loads l ON l.id = t.load_id
"""


def _serialize_vehicle(row: Any) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "plate_number": row["plate_number"],
        # Added in migration 0002. Without verification_status the app parses
        # every truck as DRAFT and filters it out of the bid sheet, so an
        # approved driver can never place a bid.
        "verification_status": row["verification_status"],
        "rejection_reason": row["rejection_reason"],
        "make": row["make"],
        "model": row["model"],
        "production_year": row["production_year"],
        "has_trailer": row["has_trailer"],
        "trailer_type": row["trailer_type"],
        "photo_url": row["photo_url"],
        "make_model": row["make_model"],
        "v_type": row["v_type"],
        "capacity_kg": row["capacity_kg"],
        "volume_m3": float(row["volume_m3"]),
        "status": row["status"],
        "has_adr": row["has_adr"],
        "adr_classes": list(row["adr_classes"] or []),
        "temp_min_c": row["temp_min_c"],
        "temp_max_c": row["temp_max_c"],
        "cost_per_km_uzs": row["cost_per_km_uzs"],
        "fuel_l_per_100km": float(row["fuel_l_per_100km"]),
        "location": GeoPoint.from_row(row["lat"], row["lng"]),
        "home_base": GeoPoint.from_row(row["home_lat"], row["home_lng"]),
        "location_updated_at": row["location_updated_at"],
        "carrier": {
            "id": str(row["carrier_id"]),
            "name": row["carrier_name"],
            "company": row["carrier_company"],
            "rating": float(row["carrier_rating"]),
        },
        "current_trip": (
            {
                "id": str(row["trip_id"]),
                "status": row["trip_status"],
                "from": row["pickup_city"],
                "to": row["dropoff_city"],
            }
            if row["trip_id"]
            else None
        ),
    }


class VehicleCreateIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "plate_number": "01 A 777 BC",
                    "v_type": "TENT",
                    "capacity_kg": 20000,
                    "volume_m3": 86.0,
                    "home_base": {"lat": 39.7747, "lng": 64.4286},
                    "cost_per_km_uzs": 3200,
                }
            ]
        }
    )
    plate_number: str = Field(min_length=3, max_length=20)
    #: Legacy combined field. The mobile form sends `make`/`model` separately;
    #: this stays so the web app's existing callers keep working.
    make_model: str | None = Field(default=None, max_length=120)
    make: str | None = Field(default=None, max_length=60)
    model: str | None = Field(default=None, max_length=60)
    production_year: int | None = Field(default=None, ge=1950, le=2100)
    has_trailer: bool = False
    trailer_type: str | None = Field(default=None, max_length=60)
    v_type: VehicleType
    capacity_kg: int = Field(gt=0, le=60_000)
    volume_m3: float = Field(gt=0, le=200)
    has_adr: bool = False
    adr_classes: list[str] = Field(default_factory=list)
    temp_min_c: int | None = None
    temp_max_c: int | None = None
    home_base: GeoPoint
    current_location: GeoPoint | None = None
    cost_per_km_uzs: int = Field(default=3200, gt=0)
    fuel_l_per_100km: float = Field(default=32.0, gt=0)


class PositionIn(BaseModel):
    """A GPS ping from a truck."""

    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    speed_kmh: float | None = Field(default=None, ge=0, le=200)
    heading: int | None = Field(default=None, ge=0, le=359)


@router.get("/vehicles", tags=["vehicles"], summary="Fleet, for the live map")
async def list_vehicles(
    session: DbSession,
    user: OptionalUser,
    status: str | None = Query(None),
    mine: bool = Query(False, description="Only the calling carrier's own trucks"),
    limit: int = Query(500, ge=1, le=2000),
) -> dict[str, Any]:
    clause = "WHERE v.current_location IS NOT NULL"
    params: dict[str, Any] = {"limit": limit}
    if status:
        clause += " AND v.status = CAST(:status AS vehicle_status)"
        params["status"] = status
    # A carrier looking at their own fleet should not be paging through the
    # whole platform and filtering in the browser.
    if mine and user is not None:
        clause += " AND v.carrier_id = :uid"
        params["uid"] = user.id

    rows = (
        await session.execute(text(f"{_FLEET_SQL} {clause} LIMIT :limit"), params)
    ).mappings().all()
    return {"items": [_serialize_vehicle(row) for row in rows], "count": len(rows)}


@router.get("/vehicles/nearby", tags=["vehicles"], summary="Vehicles within a radius")
async def nearby(
    session: DbSession,
    lat: float = Query(ge=-90, le=90),
    lng: float = Query(ge=-180, le=180),
    radius_km: float = Query(100, gt=0, le=2000),
    limit: int = Query(50, ge=1, le=500),
) -> dict[str, Any]:
    """ST_DWithin against the GIST index — the same prefilter Layer 1 uses."""
    rows = (
        await session.execute(
            text(
                f"""
                {_FLEET_SQL}
                WHERE v.current_location IS NOT NULL
                  AND ST_DWithin(
                        v.current_location,
                        ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                        :radius_m)
                ORDER BY ST_Distance(
                        v.current_location,
                        ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography)
                LIMIT :limit
                """
            ),
            {"lat": lat, "lng": lng, "radius_m": radius_km * 1000, "limit": limit},
        )
    ).mappings().all()
    return {"items": [_serialize_vehicle(row) for row in rows], "count": len(rows)}


@router.get("/vehicles/{vehicle_id}", tags=["vehicles"], summary="One vehicle")
async def get_vehicle(vehicle_id: uuid.UUID, session: DbSession) -> dict[str, Any]:
    row = (
        await session.execute(
            text(f"{_FLEET_SQL} WHERE v.id = :id"), {"id": vehicle_id}
        )
    ).mappings().first()
    if row is None:
        raise NotFoundError(f"Vehicle {vehicle_id} does not exist", code="VEHICLE_NOT_FOUND")
    return _serialize_vehicle(row)


@router.post("/vehicles", tags=["vehicles"], status_code=201, summary="Register a truck")
async def create_vehicle(
    payload: VehicleCreateIn,
    session: DbSession,
    user: Annotated[Any, Depends(require_roles(UserRole.CARRIER))],
) -> dict[str, Any]:
    position = payload.current_location or payload.home_base
    vehicle_id = (
        await session.execute(
            text(
                """
                INSERT INTO vehicles (
                    carrier_id, plate_number, make_model, make, model,
                    production_year, has_trailer, trailer_type,
                    v_type, capacity_kg,
                    volume_m3, has_adr, adr_classes, temp_min_c, temp_max_c,
                    status, current_location, location_updated_at, home_base,
                    cost_per_km_uzs, fuel_l_per_100km
                ) VALUES (
                    :carrier_id, :plate, :make_model, :make, :model,
                    :production_year, :has_trailer, :trailer_type,
                    CAST(:v_type AS vehicle_type),
                    :capacity_kg, :volume_m3, :has_adr, :adr_classes,
                    :temp_min_c, :temp_max_c, 'AVAILABLE',
                    ST_GeogFromText(:pos), now(), ST_GeogFromText(:home),
                    :cost_per_km, :fuel
                ) RETURNING id
                """
            ),
            {
                "carrier_id": user.id,
                "plate": payload.plate_number,
                # Keep the legacy column populated from the structured fields
                # when the caller only sent those, so the web app still renders
                # a name for trucks registered from the phone.
                "make_model": payload.make_model
                or " ".join(p for p in (payload.make, payload.model) if p)
                or None,
                "make": payload.make,
                "model": payload.model,
                "production_year": payload.production_year,
                "has_trailer": payload.has_trailer,
                "trailer_type": payload.trailer_type,
                "v_type": payload.v_type.value,
                "capacity_kg": payload.capacity_kg,
                "volume_m3": payload.volume_m3,
                "has_adr": payload.has_adr,
                "adr_classes": payload.adr_classes,
                "temp_min_c": payload.temp_min_c,
                "temp_max_c": payload.temp_max_c,
                "pos": f"SRID=4326;{position.to_wkt()}",
                "home": f"SRID=4326;{payload.home_base.to_wkt()}",
                "cost_per_km": payload.cost_per_km_uzs,
                "fuel": payload.fuel_l_per_100km,
            },
        )
    ).scalar_one()
    await session.commit()
    return await get_vehicle(vehicle_id, session)


@router.patch(
    "/vehicles/{vehicle_id}/position",
    tags=["vehicles"],
    summary="Report a GPS position",
    description=(
        "Appends to `vehicle_positions`, updates the denormalised "
        "`current_location`, and publishes to the Redis channel the fleet "
        "websocket subscribes to."
    ),
)
async def update_position(
    vehicle_id: uuid.UUID,
    payload: PositionIn,
    session: DbSession,
    user: Annotated[Any, Depends(require_roles(UserRole.CARRIER))],
) -> dict[str, Any]:
    owner = (
        await session.execute(
            text("SELECT carrier_id FROM vehicles WHERE id = :id"), {"id": vehicle_id}
        )
    ).scalar()
    if owner is None:
        raise NotFoundError(f"Vehicle {vehicle_id} does not exist", code="VEHICLE_NOT_FOUND")
    if owner != user.id and not user.has_role(UserRole.ADMIN):
        raise ForbiddenError("Bu mashina sizga tegishli emas", code="NOT_VEHICLE_OWNER")

    params = {
        "id": vehicle_id,
        "wkt": f"SRID=4326;POINT({payload.lng} {payload.lat})",
        "speed": payload.speed_kmh,
        "heading": payload.heading,
    }
    await session.execute(
        text(
            "INSERT INTO vehicle_positions (vehicle_id, location, speed_kmh, heading) "
            "VALUES (:id, ST_GeogFromText(:wkt), :speed, :heading)"
        ),
        params,
    )
    await session.execute(
        text(
            "UPDATE vehicles SET current_location = ST_GeogFromText(:wkt), "
            "location_updated_at = now() WHERE id = :id"
        ),
        params,
    )
    await session.commit()

    await publish_position(
        {
            "vehicle_id": str(vehicle_id),
            "lat": payload.lat,
            "lng": payload.lng,
            "speed_kmh": payload.speed_kmh,
            "heading": payload.heading,
        }
    )
    return {"ok": True, "vehicle_id": str(vehicle_id)}
