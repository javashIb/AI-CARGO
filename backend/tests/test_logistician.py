"""What a logistician may and may not do.

A logistician owns no cargo and no trucks. Brokering the two is the entire
role, so the matching engine has to be reachable from any load — while every
action that belongs to the party with something at stake stays closed. The
mobile app hides the closed ones, but the app is not the boundary; this is.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.models.user import User

pytestmark = pytest.mark.db


async def _logistician(session: AsyncSession) -> User:
    """A user holding only LOGISTICIAN, created if the seed has none."""
    existing = (
        await session.execute(
            select(User).where(User.roles.any(UserRole.LOGISTICIAN)).limit(1)
        )
    ).scalar()
    if existing is not None:
        return existing

    user = User(
        phone="+998900000199",
        full_name="Test logist",
        roles=[UserRole.LOGISTICIAN],
        locale="uz",
    )
    session.add(user)
    await session.flush()
    return user


async def _client_as(session: AsyncSession, user: User) -> AsyncClient:
    from app.api.deps import get_current_user, get_optional_user
    from app.db import get_session
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_optional_user] = lambda: user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def _open_load(session: AsyncSession) -> uuid.UUID:
    load_id = (
        await session.execute(
            text("SELECT id FROM cargo_loads WHERE status = 'OPEN' LIMIT 1")
        )
    ).scalar()
    if load_id is None:
        pytest.skip("database has no open load — run `make seed`")
    return load_id


class TestLogisticianMayBroker:
    async def test_can_run_the_matching_engine_on_any_load(
        self, db_session: AsyncSession
    ) -> None:
        # The load belongs to a shipper the logistician has never met. That is
        # the normal case for a broker, and it must work.
        user = await _logistician(db_session)
        load_id = await _open_load(db_session)

        async with await _client_as(db_session, user) as client:
            response = await client.post(f"/api/v1/loads/{load_id}/match?top_n=3")

        assert response.status_code == 200, response.text
        body = response.json()
        assert "matches" in body
        # Explainability is the product's claim, so it is part of the contract.
        for match in body["matches"]:
            assert match["explanation"], "a match with no reasons is a black box"
            assert match["score_breakdown"]

    async def test_can_browse_both_sides_of_the_market(
        self, db_session: AsyncSession
    ) -> None:
        user = await _logistician(db_session)

        async with await _client_as(db_session, user) as client:
            loads = await client.get("/api/v1/loads?limit=5")
            trucks = await client.get("/api/v1/vehicle-listings?limit=5")

        assert loads.status_code == 200
        assert trucks.status_code == 200


class TestLogisticianMayNotAct:
    """Everything that belongs to the party with something at stake."""

    async def test_cannot_place_a_bid(self, db_session: AsyncSession) -> None:
        user = await _logistician(db_session)
        load_id = await _open_load(db_session)
        vehicle_id = (
            await db_session.execute(text("SELECT id FROM vehicles LIMIT 1"))
        ).scalar()

        async with await _client_as(db_session, user) as client:
            response = await client.post(
                "/api/v1/bids",
                json={
                    "load_id": str(load_id),
                    "vehicle_id": str(vehicle_id),
                    "amount_uzs": 1_000_000,
                },
            )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "INSUFFICIENT_ROLE"

    async def test_cannot_read_offers_on_a_load_they_do_not_own(
        self, db_session: AsyncSession
    ) -> None:
        # Bids are commercially sensitive. A broker seeing every offer in the
        # market would know exactly what to undercut.
        user = await _logistician(db_session)
        load_id = await _open_load(db_session)

        async with await _client_as(db_session, user) as client:
            response = await client.get(f"/api/v1/loads/{load_id}/bids")
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "NOT_LOAD_OWNER"

    async def test_cannot_accept_a_bid(self, db_session: AsyncSession) -> None:
        user = await _logistician(db_session)
        load_id = await _open_load(db_session)
        carrier_id, vehicle_id = (
            await db_session.execute(
                text("SELECT carrier_id, id FROM vehicles LIMIT 1")
            )
        ).first()
        bid_id = (
            await db_session.execute(
                text(
                    "INSERT INTO bids (load_id, carrier_id, vehicle_id, amount_uzs,"
                    " status) VALUES (:l, :c, :v, 1500000, 'PENDING') RETURNING id"
                ),
                {"l": load_id, "c": carrier_id, "v": vehicle_id},
            )
        ).scalar_one()

        async with await _client_as(db_session, user) as client:
            response = await client.post(f"/api/v1/bids/{bid_id}/accept")
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "NOT_LOAD_OWNER"

    async def test_cannot_register_a_truck(self, db_session: AsyncSession) -> None:
        user = await _logistician(db_session)

        async with await _client_as(db_session, user) as client:
            response = await client.post(
                "/api/v1/vehicles",
                json={
                    "plate_number": "01X999XX",
                    "v_type": "TENT",
                    "capacity_kg": 20000,
                    "volume_m3": 60.0,
                    "home_base": {"lat": 41.2995, "lng": 69.2401},
                },
            )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "INSUFFICIENT_ROLE"

    async def test_cannot_advertise_a_truck(self, db_session: AsyncSession) -> None:
        user = await _logistician(db_session)
        vehicle_id = (
            await db_session.execute(text("SELECT id FROM vehicles LIMIT 1"))
        ).scalar()

        async with await _client_as(db_session, user) as client:
            response = await client.post(
                "/api/v1/vehicle-listings",
                json={
                    "vehicle_id": str(vehicle_id),
                    "origin": {"lat": 39.7747, "lng": 64.4286},
                    "origin_city": "Bukhara",
                    "dest": {"lat": 41.2995, "lng": 69.2401},
                    "dest_city": "Tashkent",
                    "available_from": "2030-01-01T00:00:00Z",
                    "available_until": "2030-01-05T00:00:00Z",
                    "free_capacity_kg": 20000,
                    "free_volume_m3": 60.0,
                    "price_per_km": 3200,
                    "currency": "UZS",
                },
            )
        # Publishing spare capacity is a driver's act, and the gate is the
        # driver-verification one rather than a plain role check.
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "DRIVER_NOT_VERIFIED"
