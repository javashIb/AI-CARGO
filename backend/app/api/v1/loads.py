"""Load posting and browsing (CLAUDE.md §7)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text

from app.api.deps import CurrentUser, DbSession, OptionalUser, require_roles
from app.api.examples import in_hours
from app.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.matching.geo import road_km
from app.models.enums import (
    CargoType,
    CurrencyCode,
    PaymentType,
    UserRole,
    VehicleType,
)
from app.schemas.common import GeoPoint
from app.services.fx import to_uzs

router = APIRouter()

#: Indicative rate used for the live price hint on the posting form.
SUGGESTED_RATE_UZS_PER_KM = 3500


class LoadCreateIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "title": "Paxta tolasi — 18 tonna",
                    "c_type": "BULK",
                    "weight_kg": 18000,
                    "volume_m3": 72.0,
                    "pickup": {"lat": 41.2995, "lng": 69.2401},
                    "pickup_address": "Sanoat ko'chasi 12, Toshkent",
                    "pickup_city": "Tashkent",
                    "dropoff": {"lat": 39.7747, "lng": 64.4286},
                    "dropoff_address": "Temiryo'l ko'chasi 4, Buxoro",
                    "dropoff_city": "Bukhara",
                    # Relative to process start — a hand-written date turns the
                    # documented example into one the API would reject.
                    "pickup_from": in_hours(18),
                    "pickup_until": in_hours(30),
                    "deliver_by": in_hours(78),
                    "budget_min_uzs": 1900000,
                    "budget_max_uzs": 2400000,
                }
            ]
        }
    )

    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    c_type: CargoType = CargoType.GENERAL
    weight_kg: int = Field(gt=0, le=60_000)
    volume_m3: float = Field(gt=0, le=200)
    allowed_v_types: list[VehicleType] = Field(
        default_factory=list, description="Empty means any trailer type"
    )
    requires_adr: bool = False
    adr_class: str | None = Field(default=None, max_length=8)
    temp_min_c: int | None = None
    temp_max_c: int | None = None

    pickup: GeoPoint
    pickup_address: str = Field(min_length=3, max_length=300)
    pickup_city: str = Field(min_length=2, max_length=80)
    dropoff: GeoPoint
    dropoff_address: str = Field(min_length=3, max_length=300)
    dropoff_city: str = Field(min_length=2, max_length=80)

    pickup_from: datetime
    pickup_until: datetime
    deliver_by: datetime

    #: Canonical sum. Kept for the web app, which posts so'm directly.
    budget_min_uzs: int | None = Field(default=None, gt=0)
    budget_max_uzs: int | None = Field(default=None, gt=0)

    #: What the shipper actually typed, in `currency`. The server converts and
    #: stores the so'm equivalent, so nothing downstream has to know the rate.
    #: Sending the typed figure straight into budget_*_uzs would have stored
    #: $1,000 as 1,000 so'm.
    budget_min: float | None = Field(default=None, gt=0)
    budget_max: float | None = Field(default=None, gt=0)
    currency: CurrencyCode = CurrencyCode.UZS
    #: How the shipper will pay. Drivers filter on it before
    #: deciding whether a job is worth taking at all.
    payment_type: PaymentType = PaymentType.CASH

    @model_validator(mode="after")
    def _budget_present(self) -> LoadCreateIn:
        if self.budget_min is None and self.budget_min_uzs is None:
            raise ValueError("budget_min or budget_min_uzs is required")
        if self.budget_max is None and self.budget_max_uzs is None:
            raise ValueError("budget_max or budget_max_uzs is required")
        return self



class LoadUpdateIn(BaseModel):
    """A partial edit of a load the shipper has already posted.

    Every field is optional and only what is sent is touched, matching
    `PATCH /me`. Ownership, status and `route_km` are deliberately absent:
    the first two are not the shipper's to move, and the third is derived
    from the coordinates below.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [{"weight_kg": 17000, "budget_max": 2800000}]
        }
    )

    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    c_type: CargoType | None = None
    weight_kg: int | None = Field(default=None, gt=0, le=60_000)
    volume_m3: float | None = Field(default=None, gt=0, le=200)
    allowed_v_types: list[VehicleType] | None = None
    requires_adr: bool | None = None
    adr_class: str | None = Field(default=None, max_length=8)
    temp_min_c: int | None = None
    temp_max_c: int | None = None

    pickup: GeoPoint | None = None
    pickup_address: str | None = Field(default=None, min_length=3, max_length=300)
    pickup_city: str | None = Field(default=None, min_length=2, max_length=80)
    dropoff: GeoPoint | None = None
    dropoff_address: str | None = Field(default=None, min_length=3, max_length=300)
    dropoff_city: str | None = Field(default=None, min_length=2, max_length=80)

    pickup_from: datetime | None = None
    pickup_until: datetime | None = None
    deliver_by: datetime | None = None

    budget_min_uzs: int | None = Field(default=None, gt=0)
    budget_max_uzs: int | None = Field(default=None, gt=0)
    budget_min: float | None = Field(default=None, gt=0)
    budget_max: float | None = Field(default=None, gt=0)
    currency: CurrencyCode | None = None
    payment_type: PaymentType | None = None


def _serialize_load(row: Any) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "shipper_id": str(row["shipper_id"]),
        "shipper_name": row.get("shipper_name"),
        "title": row["title"],
        "description": row["description"],
        "c_type": row["c_type"],
        "weight_kg": row["weight_kg"],
        "volume_m3": float(row["volume_m3"]),
        "allowed_v_types": list(row["allowed_v_types"] or []),
        "requires_adr": row["requires_adr"],
        "adr_class": row["adr_class"],
        "temp_min_c": row["temp_min_c"],
        "temp_max_c": row["temp_max_c"],
        "pickup": {"lat": row["pickup_lat"], "lng": row["pickup_lng"]},
        "pickup_address": row["pickup_address"],
        "pickup_city": row["pickup_city"],
        "dropoff": {"lat": row["dropoff_lat"], "lng": row["dropoff_lng"]},
        "dropoff_address": row["dropoff_address"],
        "dropoff_city": row["dropoff_city"],
        "route_km": float(row["route_km"]),
        "pickup_from": row["pickup_from"],
        "pickup_until": row["pickup_until"],
        "deliver_by": row["deliver_by"],
        "budget_min_uzs": row["budget_min_uzs"],
        "budget_max_uzs": row["budget_max_uzs"],
        "currency": row["currency"],
        "fx_rate_to_uzs": float(row["fx_rate_to_uzs"]),
        "payment_type": row["payment_type"],
        "status": row["status"],
        "created_at": row["created_at"],
        "match_count": row.get("match_count", 0),
    }


_LOAD_COLUMNS = """
    l.id, l.shipper_id, l.title, l.description, l.c_type::text AS c_type,
    l.weight_kg, l.volume_m3, l.allowed_v_types::text[] AS allowed_v_types,
    l.requires_adr, l.adr_class, l.temp_min_c, l.temp_max_c,
    ST_Y(l.pickup_location::geometry)  AS pickup_lat,
    ST_X(l.pickup_location::geometry)  AS pickup_lng,
    l.pickup_address, l.pickup_city,
    ST_Y(l.dropoff_location::geometry) AS dropoff_lat,
    ST_X(l.dropoff_location::geometry) AS dropoff_lng,
    l.dropoff_address, l.dropoff_city,
    l.route_km, l.pickup_from, l.pickup_until, l.deliver_by,
    l.budget_min_uzs, l.budget_max_uzs, l.status::text AS status, l.created_at,
    l.currency::text AS currency, l.fx_rate_to_uzs,
    l.payment_type::text AS payment_type,
    u.full_name AS shipper_name,
    (SELECT count(*) FROM matches m WHERE m.load_id = l.id) AS match_count
"""


@router.post(
    "/loads",
    tags=["loads"],
    status_code=201,
    summary="Post a load",
    description="Computes and caches `route_km` from the two coordinates on insert.",
)
async def create_load(
    payload: LoadCreateIn,
    session: DbSession,
    user: Annotated[Any, Depends(require_roles(UserRole.SHIPPER))],
) -> dict[str, Any]:
    # Convert once, here, so every comparison downstream is in one unit.
    if payload.budget_min is not None:
        budget_min, fx = await to_uzs(session, payload.budget_min, payload.currency)
    else:
        budget_min, fx = payload.budget_min_uzs, Decimal(1)
    if payload.budget_max is not None:
        budget_max, fx = await to_uzs(session, payload.budget_max, payload.currency)
    else:
        budget_max = payload.budget_max_uzs

    assert budget_min is not None and budget_max is not None
    if budget_max < budget_min:
        raise AppError(
            "Maksimal byudjet minimaldan kichik bo'lishi mumkin emas",
            code="BUDGET_RANGE_INVALID",
            field="budget_max",
        )

    distance = road_km(
        (payload.pickup.lat, payload.pickup.lng),
        (payload.dropoff.lat, payload.dropoff.lng),
    )

    load_id = (
        await session.execute(
            text(
                """
                INSERT INTO cargo_loads (
                    shipper_id, title, description, c_type, weight_kg, volume_m3,
                    allowed_v_types, requires_adr, adr_class, temp_min_c, temp_max_c,
                    pickup_location, pickup_address, pickup_city,
                    dropoff_location, dropoff_address, dropoff_city, route_km,
                    pickup_from, pickup_until, deliver_by,
                    budget_min_uzs, budget_max_uzs, status,
                    currency, fx_rate_to_uzs, payment_type
                ) VALUES (
                    :shipper_id, :title, :description, CAST(:c_type AS cargo_type),
                    :weight_kg, :volume_m3,
                    CAST(:allowed_v_types AS vehicle_type[]),
                    :requires_adr, :adr_class, :temp_min_c, :temp_max_c,
                    ST_GeogFromText(:pickup_wkt), :pickup_address, :pickup_city,
                    ST_GeogFromText(:dropoff_wkt), :dropoff_address, :dropoff_city,
                    :route_km, :pickup_from, :pickup_until, :deliver_by,
                    :budget_min_uzs, :budget_max_uzs, 'OPEN',
                    CAST(:currency AS currency_code), :fx,
                    CAST(:payment_type AS payment_type)
                ) RETURNING id
                """
            ),
            {
                "shipper_id": user.id,
                "title": payload.title,
                "description": payload.description,
                "c_type": payload.c_type.value,
                "weight_kg": payload.weight_kg,
                "volume_m3": payload.volume_m3,
                "allowed_v_types": [t.value for t in payload.allowed_v_types],
                "requires_adr": payload.requires_adr,
                "adr_class": payload.adr_class,
                "temp_min_c": payload.temp_min_c,
                "temp_max_c": payload.temp_max_c,
                "pickup_wkt": f"SRID=4326;{payload.pickup.to_wkt()}",
                "pickup_address": payload.pickup_address,
                "pickup_city": payload.pickup_city,
                "dropoff_wkt": f"SRID=4326;{payload.dropoff.to_wkt()}",
                "dropoff_address": payload.dropoff_address,
                "dropoff_city": payload.dropoff_city,
                "route_km": round(distance, 2),
                "pickup_from": payload.pickup_from,
                "pickup_until": payload.pickup_until,
                "deliver_by": payload.deliver_by,
                "budget_min_uzs": budget_min,
                "budget_max_uzs": budget_max,
                "currency": payload.currency.value,
                "fx": fx,
                "payment_type": payload.payment_type.value,
            },
        )
    ).scalar_one()
    await session.commit()

    return await get_load(load_id, session)


@router.get("/loads", tags=["loads"], summary="Browse loads")
async def list_loads(
    session: DbSession,
    user: OptionalUser,
    status: str | None = Query(None, description="Filter by load status"),
    city: str | None = Query(None, description="Match either pickup or dropoff city"),
    c_type: CargoType | None = Query(None),
    mine: bool = Query(False, description="Only loads posted by the caller"),
    pickup_city: str | None = Query(None, description="Exact pickup city"),
    dropoff_city: str | None = Query(None, description="Exact dropoff city"),
    q: str | None = Query(None, description="Free text over title and cities"),
    min_budget_uzs: int | None = Query(None, ge=0),
    max_budget_uzs: int | None = Query(None, ge=0),
    min_weight_kg: int | None = Query(None, ge=0),
    max_weight_kg: int | None = Query(None, ge=0),
    max_volume_m3: float | None = Query(None, ge=0),
    v_type: VehicleType | None = Query(
        None, description="Only loads this trailer type may carry"
    ),
    payment_type: PaymentType | None = Query(
        None, description="Only loads paid this way"
    ),
    pickup_after: datetime | None = Query(None),
    pickup_before: datetime | None = Query(None),
    sort: str = Query(
        "newest",
        pattern="^(newest|budget_desc|budget_asc|pickup_soonest|distance)$",
    ),
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = Query(None, description="ISO timestamp of the last item seen"),
) -> dict[str, Any]:
    """Browse and search loads.

    Public, so a guest sees a real market before signing up. The filter set is
    what a driver looking for a backhaul actually needs: a lane, a date, a price
    floor, and a trailer type their truck can satisfy.
    """
    clauses = ["1 = 1"]
    params: dict[str, Any] = {"limit": limit}

    if status:
        clauses.append("l.status = CAST(:status AS load_status)")
        params["status"] = status
    if city:
        clauses.append("(l.pickup_city = :city OR l.dropoff_city = :city)")
        params["city"] = city
    if c_type:
        clauses.append("l.c_type = CAST(:c_type AS cargo_type)")
        params["c_type"] = c_type.value
    if mine and user is not None:
        clauses.append("l.shipper_id = :shipper_id")
        params["shipper_id"] = user.id
    if pickup_city:
        clauses.append("l.pickup_city ILIKE :pickup_city")
        params["pickup_city"] = pickup_city
    if dropoff_city:
        clauses.append("l.dropoff_city ILIKE :dropoff_city")
        params["dropoff_city"] = dropoff_city
    if q:
        clauses.append(
            "(l.title ILIKE :q OR l.pickup_city ILIKE :q OR l.dropoff_city ILIKE :q)"
        )
        params["q"] = f"%{q}%"
    if min_budget_uzs is not None:
        # Against the ceiling, not the floor: a driver filtering "at least 2M"
        # wants every load that *could* pay it.
        clauses.append("l.budget_max_uzs >= :min_budget")
        params["min_budget"] = min_budget_uzs
    if max_budget_uzs is not None:
        clauses.append("l.budget_min_uzs <= :max_budget")
        params["max_budget"] = max_budget_uzs
    if min_weight_kg is not None:
        clauses.append("l.weight_kg >= :min_weight")
        params["min_weight"] = min_weight_kg
    if max_weight_kg is not None:
        clauses.append("l.weight_kg <= :max_weight")
        params["max_weight"] = max_weight_kg
    if max_volume_m3 is not None:
        clauses.append("l.volume_m3 <= :max_volume")
        params["max_volume"] = max_volume_m3
    if v_type is not None:
        # An empty allowed_v_types means "any trailer", so it must match too.
        clauses.append(
            "(cardinality(l.allowed_v_types) = 0"
            " OR CAST(:v_type AS vehicle_type) = ANY(l.allowed_v_types))"
        )
        params["v_type"] = v_type.value
    if payment_type is not None:
        clauses.append("l.payment_type = CAST(:payment_type AS payment_type)")
        params["payment_type"] = payment_type.value
    if pickup_after is not None:
        clauses.append("l.pickup_until >= :pickup_after")
        params["pickup_after"] = pickup_after
    if pickup_before is not None:
        clauses.append("l.pickup_from <= :pickup_before")
        params["pickup_before"] = pickup_before
    if cursor:
        clauses.append("l.created_at < :cursor")
        params["cursor"] = cursor

    order = {
        "newest": "l.created_at DESC",
        "budget_desc": "l.budget_max_uzs DESC",
        "budget_asc": "l.budget_min_uzs ASC",
        "pickup_soonest": "l.pickup_from ASC",
        "distance": "l.route_km ASC",
    }[sort]

    rows = (
        await session.execute(
            text(
                f"""
                SELECT {_LOAD_COLUMNS}
                FROM cargo_loads l
                JOIN users u ON u.id = l.shipper_id
                WHERE {' AND '.join(clauses)}
                ORDER BY {order}
                LIMIT :limit
                """
            ),
            params,
        )
    ).mappings().all()

    items = [_serialize_load(row) for row in rows]
    # The cursor is a created_at value, so it only makes sense while the result
    # set is ordered by created_at. Handing it back under any other sort would
    # silently drop rows from page two.
    paginated = sort == "newest" and len(items) == limit
    return {
        "items": items,
        "count": len(items),
        "next_cursor": items[-1]["created_at"].isoformat() if paginated else None,
    }


@router.get("/loads/{load_id}", tags=["loads"], summary="One load")
async def get_load(load_id: uuid.UUID, session: DbSession) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                f"""
                SELECT {_LOAD_COLUMNS}
                FROM cargo_loads l
                JOIN users u ON u.id = l.shipper_id
                WHERE l.id = :load_id
                """
            ),
            {"load_id": load_id},
        )
    ).mappings().first()

    if row is None:
        raise NotFoundError(f"Load {load_id} does not exist", code="LOAD_NOT_FOUND")
    return _serialize_load(row)


@router.patch(
    "/loads/{load_id}",
    tags=["loads"],
    summary="Edit a load that is still open",
    description=(
        "Partial update, owner only. A load stops being editable once it is "
        "matched: a carrier has agreed to move *those* goods on *those* dates, "
        "and changing them afterwards is a different job, not an edit."
    ),
)
async def update_load(
    load_id: uuid.UUID,
    payload: LoadUpdateIn,
    session: DbSession,
    user: CurrentUser,
) -> dict[str, Any]:
    current = (
        await session.execute(
            text(
                """
                SELECT shipper_id, status::text AS status, currency::text AS currency,
                       ST_Y(pickup_location::geometry)  AS pickup_lat,
                       ST_X(pickup_location::geometry)  AS pickup_lng,
                       ST_Y(dropoff_location::geometry) AS dropoff_lat,
                       ST_X(dropoff_location::geometry) AS dropoff_lng,
                       pickup_from, pickup_until, deliver_by,
                       budget_min_uzs, budget_max_uzs
                  FROM cargo_loads WHERE id = :id
                """
            ),
            {"id": load_id},
        )
    ).mappings().first()

    if current is None:
        raise NotFoundError(f"Load {load_id} does not exist", code="LOAD_NOT_FOUND")
    if current["shipper_id"] != user.id:
        raise ForbiddenError(
            "Bu yuk sizga tegishli emas", code="NOT_LOAD_OWNER"
        )
    if current["status"] != "OPEN":
        raise ConflictError(
            f"Load is {current['status']}, no longer editable", code="LOAD_NOT_OPEN"
        )

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return await get_load(load_id, session)

    sets: list[str] = []
    params: dict[str, Any] = {"id": load_id}

    for field in (
        "title",
        "description",
        "weight_kg",
        "volume_m3",
        "requires_adr",
        "adr_class",
        "temp_min_c",
        "temp_max_c",
        "pickup_address",
        "pickup_city",
        "dropoff_address",
        "dropoff_city",
        "pickup_from",
        "pickup_until",
        "deliver_by",
    ):
        if field in changes:
            sets.append(f"{field} = :{field}")
            params[field] = changes[field]

    if "c_type" in changes:
        sets.append("c_type = CAST(:c_type AS cargo_type)")
        params["c_type"] = payload.c_type.value if payload.c_type else None
    if "payment_type" in changes:
        sets.append("payment_type = CAST(:payment_type AS payment_type)")
        params["payment_type"] = (
            payload.payment_type.value if payload.payment_type else None
        )
    if "allowed_v_types" in changes:
        sets.append("allowed_v_types = CAST(:allowed_v_types AS vehicle_type[])")
        params["allowed_v_types"] = [t.value for t in (payload.allowed_v_types or [])]

    # Either endpoint moving invalidates the cached distance, so recompute from
    # whichever coordinates the load will end up with.
    if payload.pickup is not None or payload.dropoff is not None:
        pickup = (
            (payload.pickup.lat, payload.pickup.lng)
            if payload.pickup is not None
            else (current["pickup_lat"], current["pickup_lng"])
        )
        dropoff = (
            (payload.dropoff.lat, payload.dropoff.lng)
            if payload.dropoff is not None
            else (current["dropoff_lat"], current["dropoff_lng"])
        )
        if payload.pickup is not None:
            sets.append("pickup_location = ST_GeogFromText(:pickup_wkt)")
            params["pickup_wkt"] = f"SRID=4326;{payload.pickup.to_wkt()}"
        if payload.dropoff is not None:
            sets.append("dropoff_location = ST_GeogFromText(:dropoff_wkt)")
            params["dropoff_wkt"] = f"SRID=4326;{payload.dropoff.to_wkt()}"
        sets.append("route_km = :route_km")
        params["route_km"] = round(road_km(pickup, dropoff), 2)

    # The budget is stored in so'm whatever the shipper typed, so a change to
    # either the amount or the currency has to go back through conversion.
    currency = payload.currency or CurrencyCode(current["currency"])
    budget_min = current["budget_min_uzs"]
    budget_max = current["budget_max_uzs"]
    fx: Decimal | None = None

    if payload.budget_min is not None:
        budget_min, fx = await to_uzs(session, payload.budget_min, currency)
    elif payload.budget_min_uzs is not None:
        budget_min, fx = payload.budget_min_uzs, Decimal(1)
    if payload.budget_max is not None:
        budget_max, fx = await to_uzs(session, payload.budget_max, currency)
    elif payload.budget_max_uzs is not None:
        budget_max = payload.budget_max_uzs
        fx = fx if fx is not None else Decimal(1)

    if fx is not None or "currency" in changes:
        if budget_max < budget_min:
            raise AppError(
                "Maksimal byudjet minimaldan kichik bo'lishi mumkin emas",
                code="BUDGET_RANGE_INVALID",
                field="budget_max",
            )
        sets.append("budget_min_uzs = :budget_min_uzs")
        sets.append("budget_max_uzs = :budget_max_uzs")
        sets.append("currency = CAST(:currency AS currency_code)")
        params["budget_min_uzs"] = budget_min
        params["budget_max_uzs"] = budget_max
        params["currency"] = currency.value
        if fx is not None:
            sets.append("fx_rate_to_uzs = :fx")
            params["fx"] = fx

    # The window has to stay orderable whichever end the shipper moved, and
    # saying so here beats surfacing a CHECK violation as a 500.
    window_from = changes.get("pickup_from", current["pickup_from"])
    window_until = changes.get("pickup_until", current["pickup_until"])
    window_deliver = changes.get("deliver_by", current["deliver_by"])
    if not (window_from <= window_until <= window_deliver):
        raise AppError(
            "Yuklash va yetkazish sanalari ketma-ket bo'lishi kerak",
            code="WINDOW_INVALID",
            field="pickup_until",
        )

    if sets:
        await session.execute(
            text(f"UPDATE cargo_loads SET {', '.join(sets)} WHERE id = :id"), params
        )
        # A ranking computed against the old weight, dates or trailer type is
        # not a ranking of this load any more.
        await session.execute(
            text("DELETE FROM matches WHERE load_id = :id"), {"id": load_id}
        )
        await session.commit()

    return await get_load(load_id, session)


@router.get(
    "/loads/{load_id}/price-hint",
    tags=["loads"],
    summary="Indicative price for a route",
)
async def price_hint(load_id: uuid.UUID, session: DbSession) -> dict[str, Any]:
    load = await get_load(load_id, session)
    return {
        "route_km": load["route_km"],
        "suggested_price_uzs": int(load["route_km"] * SUGGESTED_RATE_UZS_PER_KM),
        "rate_uzs_per_km": SUGGESTED_RATE_UZS_PER_KM,
    }
