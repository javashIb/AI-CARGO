"""Bidding and acceptance (CLAUDE.md §7).

Accepting a bid is the moment a match becomes a commitment, so it runs as a
single transaction: create the trip, flip the load to MATCHED, put the vehicle
EN_ROUTE, and reject every sibling bid. A partial apply here would leave a
truck double-booked.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from app.api.deps import CurrentUser, DbSession, require_roles
from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.models.enums import UserRole
from app.services.verification import require_approved_driver

router = APIRouter()

#: kg of CO₂ per litre of diesel — same constant the analytics use.
CO2_KG_PER_LITRE_DIESEL = 2.68


class BidCreateIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "load_id": "00000000-0000-0000-0000-000000000000",
                    "vehicle_id": "00000000-0000-0000-0000-000000000000",
                    "amount_uzs": 2400000,
                    "message": "Ertaga ertalab yuklashga tayyormiz",
                }
            ]
        }
    )
    load_id: uuid.UUID
    vehicle_id: uuid.UUID
    match_id: uuid.UUID | None = None
    parent_bid_id: uuid.UUID | None = Field(
        default=None, description="Set when countering an existing bid"
    )
    amount_uzs: int = Field(gt=0)
    message: str | None = None


@router.post("/bids", tags=["bids"], status_code=201, summary="Place or counter a bid")
async def create_bid(
    payload: BidCreateIn,
    session: DbSession,
    user: Annotated[Any, Depends(require_roles(UserRole.CARRIER, UserRole.SHIPPER))],
) -> dict[str, Any]:
    load = (
        await session.execute(
            text("SELECT status::text AS status, shipper_id FROM cargo_loads WHERE id = :id"),
            {"id": payload.load_id},
        )
    ).mappings().first()
    if load is None:
        raise NotFoundError("Load does not exist", code="LOAD_NOT_FOUND")

    # A carrier bidding on someone else's load is offering to drive it, so their
    # papers must be in order. A shipper countering on their own load is not
    # driving anything, and is not gated.
    if load["shipper_id"] != user.id:
        require_approved_driver(user)

    if load["status"] != "OPEN":
        raise ConflictError(
            f"Load is {load['status']}, no longer accepting bids", code="LOAD_NOT_OPEN"
        )

    # Countering flips the parent to COUNTERED so the chain reads cleanly.
    if payload.parent_bid_id is not None:
        await session.execute(
            text("UPDATE bids SET status = 'COUNTERED' WHERE id = :id"),
            {"id": payload.parent_bid_id},
        )

    bid_id = (
        await session.execute(
            text(
                """
                INSERT INTO bids (load_id, carrier_id, vehicle_id, match_id,
                                  parent_bid_id, amount_uzs, message, status)
                VALUES (:load_id, :carrier_id, :vehicle_id, :match_id,
                        :parent_bid_id, :amount, :message, 'PENDING')
                RETURNING id
                """
            ),
            {
                "load_id": payload.load_id,
                "carrier_id": user.id,
                "vehicle_id": payload.vehicle_id,
                "match_id": payload.match_id,
                "parent_bid_id": payload.parent_bid_id,
                "amount": payload.amount_uzs,
                "message": payload.message,
            },
        )
    ).scalar_one()

    if payload.match_id is not None:
        await session.execute(
            text("UPDATE matches SET status = 'BID_PLACED' WHERE id = :id"),
            {"id": payload.match_id},
        )
    await session.commit()

    return {"id": str(bid_id), "status": "PENDING", "amount_uzs": payload.amount_uzs}


@router.get("/loads/{load_id}/bids", tags=["bids"], summary="Bids on a load")
async def list_bids(
    load_id: uuid.UUID, session: DbSession, user: CurrentUser
) -> dict[str, Any]:
    """What carriers have offered for this load.

    Restricted to the shipper who posted it. Bids are commercially sensitive —
    a competing carrier who could read them would know exactly what to undercut,
    and this endpoint previously took no user at all, so any guest could read
    every offer on every load in the market.
    """
    owner = (
        await session.execute(
            text("SELECT shipper_id FROM cargo_loads WHERE id = :id"),
            {"id": load_id},
        )
    ).scalar()
    if owner is None:
        raise NotFoundError("Load does not exist", code="LOAD_NOT_FOUND")
    if owner != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError(
            "Bu yukning takliflarini ko'ra olmaysiz", code="NOT_LOAD_OWNER"
        )

    rows = (
        await session.execute(
            text(
                """
                SELECT b.id, b.amount_uzs, b.message, b.status::text AS status,
                       b.created_at, b.parent_bid_id,
                       u.full_name AS carrier_name, u.company_name AS carrier_company,
                       u.rating AS carrier_rating,
                       v.plate_number, v.v_type::text AS v_type,
                       v.capacity_kg,
                       COALESCE(NULLIF(TRIM(CONCAT_WS(' ', v.make, v.model)), ''),
                                v.make_model) AS make_model
                FROM bids b
                JOIN users u ON u.id = b.carrier_id
                JOIN vehicles v ON v.id = b.vehicle_id
                WHERE b.load_id = :load_id
                ORDER BY b.amount_uzs
                """
            ),
            {"load_id": load_id},
        )
    ).mappings().all()

    return {
        "items": [
            {
                "id": str(row["id"]),
                "amount_uzs": row["amount_uzs"],
                "message": row["message"],
                "status": row["status"],
                "created_at": row["created_at"],
                "parent_bid_id": str(row["parent_bid_id"]) if row["parent_bid_id"] else None,
                "carrier_name": row["carrier_name"],
                "carrier_company": row["carrier_company"],
                "carrier_rating": float(row["carrier_rating"]),
                "plate_number": row["plate_number"],
                "v_type": row["v_type"],
                "capacity_kg": row["capacity_kg"],
                "make_model": row["make_model"],
            }
            for row in rows
        ],
        "count": len(rows),
    }


@router.post(
    "/bids/{bid_id}/accept",
    tags=["bids"],
    summary="Accept a bid and create the trip",
    description=(
        "Atomic: creates the trip, sets the load MATCHED, the vehicle EN_ROUTE, "
        "and rejects all sibling bids. `empty_km_saved` and `co2_saved_kg` are "
        "carried over from the AI match that produced the bid."
    ),
)
async def accept_bid(
    bid_id: uuid.UUID, session: DbSession, user: CurrentUser
) -> dict[str, Any]:
    bid = (
        await session.execute(
            text(
                """
                SELECT b.id, b.load_id, b.carrier_id, b.vehicle_id, b.amount_uzs,
                       b.status::text AS status, b.match_id,
                       l.shipper_id, l.route_km, l.status::text AS load_status,
                       v.fuel_l_per_100km
                FROM bids b
                JOIN cargo_loads l ON l.id = b.load_id
                JOIN vehicles v    ON v.id = b.vehicle_id
                WHERE b.id = :id
                """
            ),
            {"id": bid_id},
        )
    ).mappings().first()

    if bid is None:
        raise NotFoundError("Bid does not exist", code="BID_NOT_FOUND")
    # Only the shipper who posted the load may accept a bid on it.
    if bid["shipper_id"] != user.id and not user.has_role(UserRole.ADMIN):
        raise ForbiddenError("Faqat yuk egasi qabul qila oladi", code="NOT_LOAD_OWNER")
    if bid["status"] != "PENDING":
        raise ConflictError(f"Bid is already {bid['status']}", code="BID_NOT_PENDING")
    if bid["load_status"] != "OPEN":
        raise ConflictError(
            f"Load is already {bid['load_status']}", code="LOAD_NOT_OPEN"
        )

    # Prefer the figure the engine already computed for this exact pair.
    saved = (
        await session.execute(
            text(
                "SELECT empty_km_saved FROM matches "
                "WHERE load_id = :load_id AND vehicle_id = :vehicle_id"
            ),
            {"load_id": bid["load_id"], "vehicle_id": bid["vehicle_id"]},
        )
    ).scalar()

    if saved is None:
        # A carrier can take a job directly from the board without the engine
        # ever having ranked that pair. The saving is still real, so compute the
        # same counterfactual rather than recording zero and undercounting:
        #   road(vehicle→home) − (deadhead + road(dropoff→home)), floored at 0.
        saved = (
            await session.execute(
                text(
                    """
                    SELECT GREATEST(0,
                        ST_Distance(v.current_location, v.home_base) / 1000 * 1.32
                      - ST_Distance(v.current_location, l.pickup_location) / 1000 * 1.32
                      - ST_Distance(l.dropoff_location, v.home_base) / 1000 * 1.32
                    )
                    FROM vehicles v
                    CROSS JOIN cargo_loads l
                    WHERE v.id = :vehicle_id AND l.id = :load_id
                      AND v.current_location IS NOT NULL
                    """
                ),
                {"load_id": bid["load_id"], "vehicle_id": bid["vehicle_id"]},
            )
        ).scalar()

    empty_km_saved = float(saved or 0.0)
    co2 = empty_km_saved / 100.0 * float(bid["fuel_l_per_100km"]) * CO2_KG_PER_LITRE_DIESEL

    trip_id = (
        await session.execute(
            text(
                """
                INSERT INTO trips (load_id, vehicle_id, carrier_id, shipper_id,
                                   agreed_price_uzs, status, planned_km,
                                   empty_km_saved, co2_saved_kg, started_at)
                VALUES (:load_id, :vehicle_id, :carrier_id, :shipper_id,
                        :amount, 'ASSIGNED', :planned_km, :saved, :co2, now())
                RETURNING id
                """
            ),
            {
                "load_id": bid["load_id"],
                "vehicle_id": bid["vehicle_id"],
                "carrier_id": bid["carrier_id"],
                "shipper_id": bid["shipper_id"],
                "amount": bid["amount_uzs"],
                "planned_km": bid["route_km"],
                "saved": round(empty_km_saved, 2),
                "co2": round(co2, 2),
            },
        )
    ).scalar_one()

    await session.execute(
        text("INSERT INTO trip_events (trip_id, status) VALUES (:id, 'ASSIGNED')"),
        {"id": trip_id},
    )
    await session.execute(
        text("UPDATE bids SET status = 'ACCEPTED' WHERE id = :id"), {"id": bid_id}
    )
    # Every other live bid on this load loses.
    await session.execute(
        text(
            "UPDATE bids SET status = 'REJECTED' "
            "WHERE load_id = :load_id AND id <> :id AND status = 'PENDING'"
        ),
        {"load_id": bid["load_id"], "id": bid_id},
    )
    await session.execute(
        text("UPDATE cargo_loads SET status = 'MATCHED' WHERE id = :id"),
        {"id": bid["load_id"]},
    )
    await session.execute(
        text("UPDATE vehicles SET status = 'EN_ROUTE' WHERE id = :id"),
        {"id": bid["vehicle_id"]},
    )
    if bid["match_id"]:
        await session.execute(
            text("UPDATE matches SET status = 'ACCEPTED' WHERE id = :id"),
            {"id": bid["match_id"]},
        )
    await session.execute(
        text(
            "UPDATE matches SET status = 'REJECTED' "
            "WHERE load_id = :load_id AND vehicle_id <> :vehicle_id "
            "AND status IN ('SUGGESTED', 'VIEWED', 'BID_PLACED')"
        ),
        {"load_id": bid["load_id"], "vehicle_id": bid["vehicle_id"]},
    )
    await session.commit()

    return {
        "trip_id": str(trip_id),
        "load_id": str(bid["load_id"]),
        "vehicle_id": str(bid["vehicle_id"]),
        "agreed_price_uzs": bid["amount_uzs"],
        "empty_km_saved": round(empty_km_saved, 2),
        "co2_saved_kg": round(co2, 2),
        "status": "ASSIGNED",
    }


@router.post(
    "/matches/{match_id}/accept",
    tags=["bids"],
    summary="Accept an AI match directly, at its suggested price",
    description=(
        "Shortcut for the demo: skips the bidding round by creating the bid at "
        "the engine's suggested price and immediately accepting it."
    ),
)
async def accept_match(
    match_id: uuid.UUID, session: DbSession, user: CurrentUser
) -> dict[str, Any]:
    match = (
        await session.execute(
            text(
                """
                SELECT m.id, m.load_id, m.vehicle_id, m.carrier_id,
                       m.suggested_price_uzs, l.shipper_id, l.status::text AS load_status
                FROM matches m
                JOIN cargo_loads l ON l.id = m.load_id
                WHERE m.id = :id
                """
            ),
            {"id": match_id},
        )
    ).mappings().first()

    if match is None:
        raise NotFoundError("Match does not exist", code="MATCH_NOT_FOUND")
    if match["shipper_id"] != user.id and not user.has_role(UserRole.ADMIN):
        raise ForbiddenError("Faqat yuk egasi qabul qila oladi", code="NOT_LOAD_OWNER")
    if match["load_status"] != "OPEN":
        raise ConflictError(f"Load is already {match['load_status']}", code="LOAD_NOT_OPEN")

    bid_id = (
        await session.execute(
            text(
                """
                INSERT INTO bids (load_id, carrier_id, vehicle_id, match_id,
                                  amount_uzs, status)
                VALUES (:load_id, :carrier_id, :vehicle_id, :match_id, :amount, 'PENDING')
                RETURNING id
                """
            ),
            {
                "load_id": match["load_id"],
                "carrier_id": match["carrier_id"],
                "vehicle_id": match["vehicle_id"],
                "match_id": match["id"],
                "amount": match["suggested_price_uzs"],
            },
        )
    ).scalar_one()
    await session.commit()

    return await accept_bid(bid_id, session, user)
