"""Buyer↔seller commerce layer (CLAUDE.md §7)."""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from app.api.deps import CurrentUser, DbSession, require_roles
from app.api.examples import in_days
from app.errors import ConflictError, NotFoundError
from app.matching.engine import UNIT_KG, match_load, match_trade
from app.matching.geo import road_km
from app.models.enums import UserRole
from app.schemas.common import GeoPoint

router = APIRouter()


class ListingCreateIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "title": "Paxta tolasi, 1-navli",
                    "category": "cotton",
                    "quantity": 40,
                    "unit": "ton",
                    "unit_price_uzs": 10800000,
                    "city": "Tashkent",
                    "location": {"lat": 41.2995, "lng": 69.2401},
                    "available_from": in_days(1),
                    "available_until": in_days(35),
                }
            ]
        }
    )
    title: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=80)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=16)
    unit_price_uzs: int = Field(gt=0)
    location: GeoPoint
    city: str = Field(min_length=2, max_length=80)
    available_from: datetime
    available_until: datetime


class RequestCreateIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "category": "cotton",
                    "quantity": 20,
                    "unit": "ton",
                    "max_unit_price_uzs": 13500000,
                    "delivery_city": "Bukhara",
                    "delivery_location": {"lat": 39.7747, "lng": 64.4286},
                    "needed_by": in_days(21),
                }
            ]
        }
    )
    category: str = Field(min_length=2, max_length=80)
    quantity: float = Field(gt=0)
    unit: str = Field(min_length=1, max_length=16)
    max_unit_price_uzs: int = Field(gt=0)
    delivery_location: GeoPoint
    delivery_city: str = Field(min_length=2, max_length=80)
    needed_by: datetime


class AcceptQuoteIn(BaseModel):
    """Accepting a bundled quote turns it into an actual shipment."""

    listing_id: uuid.UUID
    request_id: uuid.UUID


@router.get("/trade/listings", tags=["trade"], summary="Browse seller listings")
async def list_listings(
    session: DbSession,
    category: str | None = Query(None),
    city: str | None = Query(None),
    limit: int = Query(60, ge=1, le=200),
) -> dict[str, Any]:
    clauses = ["l.status = 'ACTIVE'"]
    params: dict[str, Any] = {"limit": limit}
    if category:
        clauses.append("l.category = :category")
        params["category"] = category
    if city:
        clauses.append("l.city = :city")
        params["city"] = city

    rows = (
        await session.execute(
            text(
                f"""
                SELECT l.id, l.title, l.category, l.quantity, l.unit,
                       l.unit_price_uzs, l.city, l.available_from, l.available_until,
                       l.status::text AS status, l.created_at,
                       ST_Y(l.location::geometry) AS lat,
                       ST_X(l.location::geometry) AS lng,
                       u.full_name AS seller_name, u.company_name AS seller_company,
                       u.rating AS seller_rating
                FROM trade_listings l
                JOIN users u ON u.id = l.seller_id
                WHERE {' AND '.join(clauses)}
                ORDER BY l.created_at DESC LIMIT :limit
                """
            ),
            params,
        )
    ).mappings().all()

    return {
        "items": [
            {
                "id": str(row["id"]),
                "title": row["title"],
                "category": row["category"],
                "quantity": float(row["quantity"]),
                "unit": row["unit"],
                "unit_price_uzs": row["unit_price_uzs"],
                "city": row["city"],
                "location": GeoPoint.from_row(row["lat"], row["lng"]),
                "available_from": row["available_from"],
                "available_until": row["available_until"],
                "status": row["status"],
                "seller_name": row["seller_name"],
                "seller_company": row["seller_company"],
                "seller_rating": float(row["seller_rating"]),
            }
            for row in rows
        ],
        "count": len(rows),
    }


@router.post("/trade/listings", tags=["trade"], status_code=201, summary="List goods")
async def create_listing(
    payload: ListingCreateIn,
    session: DbSession,
    user: Annotated[Any, Depends(require_roles(UserRole.SELLER, UserRole.SHIPPER))],
) -> dict[str, Any]:
    listing_id = (
        await session.execute(
            text(
                """
                INSERT INTO trade_listings (seller_id, title, category, quantity, unit,
                                            unit_price_uzs, location, city,
                                            available_from, available_until, status)
                VALUES (:seller_id, :title, :category, :quantity, :unit, :price,
                        ST_GeogFromText(:wkt), :city, :from_at, :until_at, 'ACTIVE')
                RETURNING id
                """
            ),
            {
                "seller_id": user.id,
                "title": payload.title,
                "category": payload.category,
                "quantity": payload.quantity,
                "unit": payload.unit,
                "price": payload.unit_price_uzs,
                "wkt": f"SRID=4326;{payload.location.to_wkt()}",
                "city": payload.city,
                "from_at": payload.available_from,
                "until_at": payload.available_until,
            },
        )
    ).scalar_one()
    await session.commit()
    return {"id": str(listing_id), "status": "ACTIVE"}


@router.get("/trade/requests", tags=["trade"], summary="Browse buyer requests")
async def list_requests(
    session: DbSession, limit: int = Query(60, ge=1, le=200)
) -> dict[str, Any]:
    rows = (
        await session.execute(
            text(
                """
                SELECT r.id, r.category, r.quantity, r.unit, r.max_unit_price_uzs,
                       r.delivery_city, r.needed_by, r.status::text AS status,
                       r.created_at,
                       ST_Y(r.delivery_location::geometry) AS lat,
                       ST_X(r.delivery_location::geometry) AS lng,
                       u.full_name AS buyer_name, u.company_name AS buyer_company
                FROM trade_requests r
                JOIN users u ON u.id = r.buyer_id
                WHERE r.status = 'ACTIVE'
                ORDER BY r.created_at DESC LIMIT :limit
                """
            ),
            {"limit": limit},
        )
    ).mappings().all()

    return {
        "items": [
            {
                "id": str(row["id"]),
                "category": row["category"],
                "quantity": float(row["quantity"]),
                "unit": row["unit"],
                "max_unit_price_uzs": row["max_unit_price_uzs"],
                "delivery_city": row["delivery_city"],
                "delivery_location": GeoPoint.from_row(row["lat"], row["lng"]),
                "needed_by": row["needed_by"],
                "status": row["status"],
                "buyer_name": row["buyer_name"],
                "buyer_company": row["buyer_company"],
            }
            for row in rows
        ],
        "count": len(rows),
    }


@router.post("/trade/requests", tags=["trade"], status_code=201, summary="Post a request")
async def create_request(
    payload: RequestCreateIn,
    session: DbSession,
    user: Annotated[Any, Depends(require_roles(UserRole.BUYER, UserRole.SHIPPER))],
) -> dict[str, Any]:
    request_id = (
        await session.execute(
            text(
                """
                INSERT INTO trade_requests (buyer_id, category, quantity, unit,
                                            max_unit_price_uzs, delivery_location,
                                            delivery_city, needed_by, status)
                VALUES (:buyer_id, :category, :quantity, :unit, :max_price,
                        ST_GeogFromText(:wkt), :city, :needed_by, 'ACTIVE')
                RETURNING id
                """
            ),
            {
                "buyer_id": user.id,
                "category": payload.category,
                "quantity": payload.quantity,
                "unit": payload.unit,
                "max_price": payload.max_unit_price_uzs,
                "wkt": f"SRID=4326;{payload.delivery_location.to_wkt()}",
                "city": payload.delivery_city,
                "needed_by": payload.needed_by,
            },
        )
    ).scalar_one()
    await session.commit()
    return {"id": str(request_id), "status": "ACTIVE"}


@router.get("/trade/requests/{request_id}", tags=["trade"], summary="One buyer request")
async def get_request(request_id: uuid.UUID, session: DbSession) -> dict[str, Any]:
    row = (
        await session.execute(
            text(
                """
                SELECT r.id, r.category, r.quantity, r.unit, r.max_unit_price_uzs,
                       r.delivery_city, r.needed_by, r.status::text AS status,
                       ST_Y(r.delivery_location::geometry) AS lat,
                       ST_X(r.delivery_location::geometry) AS lng,
                       u.full_name AS buyer_name, u.company_name AS buyer_company
                FROM trade_requests r
                JOIN users u ON u.id = r.buyer_id
                WHERE r.id = :id
                """
            ),
            {"id": request_id},
        )
    ).mappings().first()
    if row is None:
        raise NotFoundError("Trade request does not exist", code="TRADE_REQUEST_NOT_FOUND")

    return {
        "id": str(row["id"]),
        "category": row["category"],
        "quantity": float(row["quantity"]),
        "unit": row["unit"],
        "max_unit_price_uzs": row["max_unit_price_uzs"],
        "delivery_city": row["delivery_city"],
        "delivery_location": GeoPoint.from_row(row["lat"], row["lng"]),
        "needed_by": row["needed_by"],
        "status": row["status"],
        "buyer_name": row["buyer_name"],
        "buyer_company": row["buyer_company"],
    }


@router.post(
    "/trade/quotes/accept",
    tags=["trade"],
    summary="Turn a bundled quote into a real shipment",
    description=(
        "One transaction: records the trade match, creates the cargo load for "
        "the goods, and runs the matching engine over it so the transport half "
        "of the quote becomes a ranked set of real trucks."
    ),
)
async def accept_quote(
    payload: AcceptQuoteIn, session: DbSession, user: CurrentUser
) -> dict[str, Any]:
    quotes = await match_trade(session, payload.request_id, top_n=20)
    quote = next((q for q in quotes if q.listing_id == payload.listing_id), None)
    if quote is None:
        raise NotFoundError(
            "That listing is no longer a valid quote for this request",
            code="QUOTE_NOT_AVAILABLE",
        )

    request = (
        await session.execute(
            text(
                "SELECT r.needed_by, r.delivery_city, "
                "ST_Y(r.delivery_location::geometry) AS lat, "
                "ST_X(r.delivery_location::geometry) AS lng "
                "FROM trade_requests r WHERE r.id = :id AND r.status = 'ACTIVE'"
            ),
            {"id": payload.request_id},
        )
    ).mappings().first()
    if request is None:
        raise ConflictError("Request is no longer active", code="REQUEST_NOT_ACTIVE")

    listing = (
        await session.execute(
            text(
                "SELECT title, city, ST_Y(location::geometry) AS lat, "
                "ST_X(location::geometry) AS lng FROM trade_listings WHERE id = :id"
            ),
            {"id": payload.listing_id},
        )
    ).mappings().one()

    origin = (float(listing["lat"]), float(listing["lng"]))
    destination = (float(request["lat"]), float(request["lng"]))
    distance = road_km(origin, destination)
    weight_kg = int(quote.matched_quantity * UNIT_KG.get(quote.unit, 1000.0))

    load_id = (
        await session.execute(
            text(
                """
                INSERT INTO cargo_loads (
                    shipper_id, title, description, c_type, weight_kg, volume_m3,
                    pickup_location, pickup_address, pickup_city,
                    dropoff_location, dropoff_address, dropoff_city, route_km,
                    pickup_from, pickup_until, deliver_by,
                    budget_min_uzs, budget_max_uzs, status
                ) VALUES (
                    :shipper_id, :title, :description, 'GENERAL', :weight_kg, :volume,
                    ST_GeogFromText(:pickup), :pickup_addr, :pickup_city,
                    ST_GeogFromText(:dropoff), :dropoff_addr, :dropoff_city, :route_km,
                    now(), now() + interval '2 days', :needed_by,
                    :budget_min, :budget_max, 'OPEN'
                ) RETURNING id
                """
            ),
            {
                "shipper_id": user.id,
                "title": f"{listing['title']} → {request['delivery_city']}",
                "description": (
                    f"Savdo kelishuvidan yaratilgan: {quote.matched_quantity} "
                    f"{quote.unit} {quote.category}"
                ),
                "weight_kg": max(weight_kg, 1),
                "volume": max(round(weight_kg / 400.0, 2), 1.0),
                "pickup": f"SRID=4326;POINT({origin[1]} {origin[0]})",
                "pickup_addr": f"{listing['city']} ombori",
                "pickup_city": listing["city"],
                "dropoff": f"SRID=4326;POINT({destination[1]} {destination[0]})",
                "dropoff_addr": f"{request['delivery_city']} ombori",
                "dropoff_city": request["delivery_city"],
                "route_km": round(distance, 2),
                "needed_by": request["needed_by"],
                "budget_min": int(quote.logistics_cost_uzs * 0.9),
                "budget_max": int(quote.logistics_cost_uzs * 1.35),
            },
        )
    ).scalar_one()

    await session.execute(
        text(
            """
            INSERT INTO trade_matches (listing_id, request_id, score, score_breakdown,
                                       matched_quantity, goods_cost_uzs,
                                       logistics_cost_uzs, total_landed_uzs,
                                       suggested_vehicle_id, distance_km, status)
            VALUES (:listing_id, :request_id, :score, CAST(:breakdown AS jsonb),
                    :qty, :goods, :logistics, :landed, :vehicle_id, :distance, 'ACCEPTED')
            ON CONFLICT (listing_id, request_id) DO UPDATE
              SET status = 'ACCEPTED', total_landed_uzs = EXCLUDED.total_landed_uzs
            """
        ),
        {
            "listing_id": payload.listing_id,
            "request_id": payload.request_id,
            "score": round(quote.score, 4),
            "breakdown": json.dumps(quote.score_breakdown),
            "qty": quote.matched_quantity,
            "goods": quote.goods_cost_uzs,
            "logistics": quote.logistics_cost_uzs,
            "landed": quote.total_landed_uzs,
            "vehicle_id": quote.suggested_vehicle_id,
            "distance": round(quote.distance_km, 2),
        },
    )
    await session.execute(
        text("UPDATE trade_requests SET status = 'RESERVED' WHERE id = :id"),
        {"id": payload.request_id},
    )
    await session.commit()

    run = await match_load(session, load_id, top_n=10)

    return {
        "load_id": str(load_id),
        "listing_id": str(payload.listing_id),
        "request_id": str(payload.request_id),
        "goods_cost_uzs": quote.goods_cost_uzs,
        "logistics_cost_uzs": quote.logistics_cost_uzs,
        "total_landed_uzs": quote.total_landed_uzs,
        "matches": [result.as_dict() for result in run],
        "stats": run.stats(),
    }
