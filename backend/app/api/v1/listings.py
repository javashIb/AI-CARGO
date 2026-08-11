"""Truck availability listings — the supply side of the marketplace.

A shipper posts "I have cargo going Tashkent → Bukhara". Until now only that
half existed. A driver returning empty from Bukhara has no way to say so, which
is exactly the deadhead the product exists to eliminate. This is that half.

Browsing is public: a guest evaluating the app should see real trucks before
being asked for a phone number.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.api.examples import in_days
from app.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.models.enums import CurrencyCode, OfferStatus, UserRole
from app.schemas.common import GeoPoint
from app.services.fx import to_uzs
from app.services.verification import require_approved_driver

router = APIRouter(prefix="/vehicle-listings", tags=["vehicle listings"])


class ListingIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "vehicle_id": "00000000-0000-0000-0000-000000000000",
                    "origin": {"lat": 39.7747, "lng": 64.4286},
                    "origin_city": "Bukhara",
                    "dest": {"lat": 41.2995, "lng": 69.2401},
                    "dest_city": "Tashkent",
                    "available_from": in_days(1),
                    "available_until": in_days(3),
                    "free_capacity_kg": 20000,
                    "free_volume_m3": 60.0,
                    "price_per_km": 3200,
                    "currency": "UZS",
                }
            ]
        }
    )

    vehicle_id: uuid.UUID
    origin: GeoPoint
    origin_city: str = Field(min_length=2, max_length=80)
    #: Optional. A driver who is flexible about where they go leaves it empty —
    #: a weaker signal than a fixed lane, but far better than no listing.
    dest: GeoPoint | None = None
    dest_city: str | None = Field(default=None, max_length=80)
    available_from: datetime
    available_until: datetime
    free_capacity_kg: int = Field(gt=0, le=60_000)
    free_volume_m3: float = Field(gt=0, le=200)
    price_per_km: int | None = Field(default=None, gt=0)
    currency: CurrencyCode = CurrencyCode.UZS
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _window_is_coherent(self) -> ListingIn:
        if self.available_until < self.available_from:
            raise ValueError("available_until must not precede available_from")
        return self


class ListingOut(BaseModel):
    id: uuid.UUID
    vehicle_id: uuid.UUID
    carrier_id: uuid.UUID
    carrier_name: str | None = None
    carrier_rating: float | None = None
    plate_number: str | None = None
    v_type: str | None = None
    origin: GeoPoint
    origin_city: str
    dest: GeoPoint | None = None
    dest_city: str | None = None
    available_from: datetime
    available_until: datetime
    free_capacity_kg: int
    free_volume_m3: float
    #: Canonical sum, always present.
    price_per_km_uzs: int | None = None
    #: The same price in the currency the driver typed, for display.
    price_per_km: float | None = None
    currency: str
    note: str | None = None
    status: str


_SELECT = """
    SELECT vl.id, vl.vehicle_id, vl.carrier_id, vl.origin_city, vl.dest_city,
           vl.available_from, vl.available_until, vl.free_capacity_kg,
           vl.free_volume_m3, vl.price_per_km_uzs, vl.currency::text AS currency,
           vl.fx_rate_to_uzs, vl.note, vl.status::text AS status,
           ST_Y(vl.origin_location::geometry) AS origin_lat,
           ST_X(vl.origin_location::geometry) AS origin_lng,
           ST_Y(vl.dest_location::geometry)   AS dest_lat,
           ST_X(vl.dest_location::geometry)   AS dest_lng,
           u.full_name AS carrier_name, u.rating AS carrier_rating,
           v.plate_number, v.v_type::text AS v_type
      FROM vehicle_listings vl
      JOIN users u    ON u.id = vl.carrier_id
      JOIN vehicles v ON v.id = vl.vehicle_id
"""


def _serialize(row: Any) -> ListingOut:
    price_uzs = row["price_per_km_uzs"]
    rate = float(row["fx_rate_to_uzs"] or 1)
    return ListingOut(
        id=row["id"],
        vehicle_id=row["vehicle_id"],
        carrier_id=row["carrier_id"],
        carrier_name=row["carrier_name"],
        carrier_rating=float(row["carrier_rating"]) if row["carrier_rating"] else None,
        plate_number=row["plate_number"],
        v_type=row["v_type"],
        origin=GeoPoint(lat=row["origin_lat"], lng=row["origin_lng"]),
        origin_city=row["origin_city"],
        dest=(
            GeoPoint(lat=row["dest_lat"], lng=row["dest_lng"])
            if row["dest_lat"] is not None
            else None
        ),
        dest_city=row["dest_city"],
        available_from=row["available_from"],
        available_until=row["available_until"],
        free_capacity_kg=row["free_capacity_kg"],
        free_volume_m3=float(row["free_volume_m3"]),
        price_per_km_uzs=price_uzs,
        # Derived, never stored twice: the displayed figure cannot drift from
        # the one every comparison uses.
        price_per_km=round(price_uzs / rate, 2) if price_uzs is not None else None,
        currency=row["currency"],
        note=row["note"],
        status=row["status"],
    )


@router.get("", response_model=dict, summary="Browse available trucks")
async def list_listings(
    session: DbSession,
    user: OptionalUser,
    q: Annotated[
        str | None,
        Query(description="Free text over cities, plate number and carrier name"),
    ] = None,
    origin_city: Annotated[str | None, Query()] = None,
    dest_city: Annotated[str | None, Query()] = None,
    v_type: Annotated[str | None, Query()] = None,
    min_capacity_kg: Annotated[int | None, Query(ge=0)] = None,
    available_on: Annotated[datetime | None, Query()] = None,
    mine: Annotated[bool, Query(description="Only the caller's own listings")] = False,
    sort: Annotated[
        str, Query(pattern="^(soonest|capacity|price|newest)$")
    ] = "soonest",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> dict[str, Any]:
    """Trucks with spare capacity, filtered the way a shipper actually searches.

    Public: a guest evaluating the app sees real supply before being asked for a
    phone number. `mine=true` needs authentication and returns every status, so
    a driver can see their own expired and cancelled listings too.
    """
    clauses: list[str] = []
    params: dict[str, Any] = {"limit": limit}

    if mine:
        if user is None:
            raise ForbiddenError("Avtorizatsiya talab qilinadi", code="NOT_AUTHENTICATED")
        clauses.append("vl.carrier_id = :carrier_id")
        params["carrier_id"] = user.id
    else:
        # Expired windows are filtered out rather than swept by a job: a listing
        # is only interesting while it is still true.
        clauses.append("vl.status = 'ACTIVE'")
        clauses.append("vl.available_until >= now()")

    if origin_city:
        clauses.append("vl.origin_city ILIKE :origin_city")
        params["origin_city"] = origin_city
    if dest_city:
        clauses.append("vl.dest_city ILIKE :dest_city")
        params["dest_city"] = dest_city
    if v_type:
        clauses.append("v.v_type = CAST(:v_type AS vehicle_type)")
        params["v_type"] = v_type
    if min_capacity_kg:
        clauses.append("vl.free_capacity_kg >= :min_capacity")
        params["min_capacity"] = min_capacity_kg
    if q:
        # The same free-text reach the cargo market has: a broker types a city,
        # a plate or a haulier's name and expects the market to narrow.
        clauses.append(
            "(vl.origin_city ILIKE :q OR vl.dest_city ILIKE :q"
            " OR v.plate_number ILIKE :q OR u.full_name ILIKE :q)"
        )
        params["q"] = f"%{q.strip()}%"
    if available_on:
        clauses.append(":on_date BETWEEN vl.available_from AND vl.available_until")
        params["on_date"] = available_on

    order = {
        "soonest": "vl.available_from ASC",
        "capacity": "vl.free_capacity_kg DESC",
        "price": "vl.price_per_km_uzs ASC NULLS LAST",
        "newest": "vl.created_at DESC",
    }[sort]

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = (
        await session.execute(
            text(f"{_SELECT} {where} ORDER BY {order} LIMIT :limit"), params
        )
    ).mappings().all()

    return {"items": [_serialize(row) for row in rows], "count": len(rows)}


@router.post(
    "",
    response_model=ListingOut,
    status_code=status.HTTP_201_CREATED,
    summary="Advertise a truck",
)
async def create_listing(
    payload: ListingIn, session: DbSession, user: CurrentUser
) -> ListingOut:
    """Publish spare capacity. Requires an approved driver and an approved truck."""
    require_approved_driver(user)

    vehicle = (
        await session.execute(
            text(
                "SELECT carrier_id, verification_status::text AS vs, capacity_kg"
                "  FROM vehicles WHERE id = :id"
            ),
            {"id": payload.vehicle_id},
        )
    ).mappings().first()

    if vehicle is None:
        raise NotFoundError("Transport topilmadi", code="VEHICLE_NOT_FOUND")
    if vehicle["carrier_id"] != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Bu transport sizga tegishli emas", code="NOT_VEHICLE_OWNER")
    if vehicle["vs"] != "APPROVED":
        raise ForbiddenError(
            "Transport hali tasdiqlanmagan", code="VEHICLE_NOT_VERIFIED"
        )
    if payload.free_capacity_kg > vehicle["capacity_kg"]:
        # Free capacity above total capacity would poison every search result
        # that filters on it.
        raise AppError(
            "Bo'sh sig'im transport sig'imidan katta bo'lishi mumkin emas",
            code="CAPACITY_EXCEEDS_VEHICLE",
            field="free_capacity_kg",
        )
    if payload.available_until < datetime.now(UTC):
        raise ConflictError(
            "Muddat o'tib ketgan", code="WINDOW_IN_PAST", field="available_until"
        )

    price_uzs, rate = await to_uzs(session, payload.price_per_km, payload.currency)

    listing_id = (
        await session.execute(
            text(
                """
                INSERT INTO vehicle_listings (
                    vehicle_id, carrier_id, origin_location, origin_city,
                    dest_location, dest_city, available_from, available_until,
                    free_capacity_kg, free_volume_m3, price_per_km_uzs,
                    currency, fx_rate_to_uzs, note, status
                ) VALUES (
                    :vehicle_id, :carrier_id, ST_GeogFromText(:origin), :origin_city,
                    CASE WHEN CAST(:dest AS text) IS NULL THEN NULL
                         ELSE ST_GeogFromText(CAST(:dest AS text)) END,
                    :dest_city, :from_at, :until_at,
                    :capacity, :volume, :price,
                    CAST(:currency AS currency_code), :rate, :note, 'ACTIVE'
                ) RETURNING id
                """
            ),
            {
                "vehicle_id": payload.vehicle_id,
                "carrier_id": user.id,
                "origin": f"SRID=4326;{payload.origin.to_wkt()}",
                "origin_city": payload.origin_city,
                "dest": (
                    f"SRID=4326;{payload.dest.to_wkt()}" if payload.dest else None
                ),
                "dest_city": payload.dest_city,
                "from_at": payload.available_from,
                "until_at": payload.available_until,
                "capacity": payload.free_capacity_kg,
                "volume": payload.free_volume_m3,
                "price": price_uzs,
                "currency": payload.currency.value,
                "rate": rate,
                "note": payload.note,
            },
        )
    ).scalar_one()
    await session.commit()
    return await get_listing(listing_id, session)


@router.get("/{listing_id}", response_model=ListingOut, summary="One listing")
async def get_listing(listing_id: uuid.UUID, session: DbSession) -> ListingOut:
    row = (
        await session.execute(
            text(f"{_SELECT} WHERE vl.id = :id"), {"id": listing_id}
        )
    ).mappings().first()
    if row is None:
        raise NotFoundError("E'lon topilmadi", code="LISTING_NOT_FOUND")
    return _serialize(row)


class ListingStatusIn(BaseModel):
    status: OfferStatus


@router.patch(
    "/{listing_id}", response_model=ListingOut, summary="Change a listing's status"
)
async def update_listing(
    listing_id: uuid.UUID,
    payload: ListingStatusIn,
    session: DbSession,
    user: CurrentUser,
) -> ListingOut:
    """Mark a listing booked, cancelled or expired.

    Status is the only mutable field. Editing capacity or dates on a live
    listing would change what a shipper thought they were responding to; the
    driver cancels and posts again instead.
    """
    owner = (
        await session.execute(
            text("SELECT carrier_id FROM vehicle_listings WHERE id = :id"),
            {"id": listing_id},
        )
    ).scalar()
    if owner is None:
        raise NotFoundError("E'lon topilmadi", code="LISTING_NOT_FOUND")
    if owner != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Bu e'lon sizga tegishli emas", code="NOT_LISTING_OWNER")

    await session.execute(
        text(
            "UPDATE vehicle_listings SET status = CAST(:s AS offer_status)"
            " WHERE id = :id"
        ),
        {"s": payload.status.value, "id": listing_id},
    )
    await session.commit()
    return await get_listing(listing_id, session)


@router.delete(
    "/{listing_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Withdraw a listing",
)
async def delete_listing(
    listing_id: uuid.UUID, session: DbSession, user: CurrentUser
) -> None:
    owner = (
        await session.execute(
            text("SELECT carrier_id FROM vehicle_listings WHERE id = :id"),
            {"id": listing_id},
        )
    ).scalar()
    if owner is None:
        raise NotFoundError("E'lon topilmadi", code="LISTING_NOT_FOUND")
    if owner != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Bu e'lon sizga tegishli emas", code="NOT_LISTING_OWNER")

    await session.execute(
        text("DELETE FROM vehicle_listings WHERE id = :id"), {"id": listing_id}
    )
    await session.commit()
