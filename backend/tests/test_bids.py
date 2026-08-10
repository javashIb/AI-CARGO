"""Bid visibility and acceptance.

Bids are commercially sensitive: a competing carrier who could read them would
know exactly what to undercut. The listing endpoint used to take no user at all,
so these tests exist to keep it that way — and to pin the payload the mobile
bid card renders, which is easy to shrink by accident when the query is edited.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

pytestmark = pytest.mark.db


async def _open_load_with_bid(
    session: AsyncSession, carrier: User
) -> tuple[uuid.UUID, uuid.UUID]:
    """An OPEN load owned by someone other than `carrier`, carrying one bid."""
    row = (
        await session.execute(
            text(
                "SELECT id, shipper_id FROM cargo_loads "
                "WHERE status = 'OPEN' AND shipper_id <> :cid LIMIT 1"
            ),
            {"cid": carrier.id},
        )
    ).first()
    if row is None:
        pytest.skip("database has no open load — run `make seed`")
    load_id, shipper_id = row

    vehicle_id = (
        await session.execute(
            text("SELECT id FROM vehicles WHERE carrier_id = :cid LIMIT 1"),
            {"cid": carrier.id},
        )
    ).scalar()
    if vehicle_id is None:
        pytest.skip("seeded carrier owns no vehicle")

    await session.execute(
        text(
            "INSERT INTO bids (load_id, carrier_id, vehicle_id, amount_uzs, status) "
            "VALUES (:l, :c, :v, 2500000, 'PENDING')"
        ),
        {"l": load_id, "c": carrier.id, "v": vehicle_id},
    )
    return load_id, shipper_id


async def _client_as(session: AsyncSession, user: User | None) -> AsyncClient:
    """An HTTP client authenticated as `user`, or anonymous when None."""
    from app.api.deps import get_current_user, get_optional_user
    from app.db import get_session
    from app.errors import UnauthorizedError
    from app.main import create_app

    def _reject() -> User:
        raise UnauthorizedError("Avtorizatsiya talab qilinadi", code="UNAUTHORIZED")

    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_current_user] = (
        (lambda: user) if user is not None else _reject
    )
    app.dependency_overrides[get_optional_user] = lambda: user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


class TestBidVisibility:
    async def test_guest_cannot_read_bids(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        _, carrier = api_client
        load_id, _ = await _open_load_with_bid(db_session, carrier)

        async with await _client_as(db_session, None) as guest:
            response = await guest.get(f"/api/v1/loads/{load_id}/bids")
        assert response.status_code == 401

    async def test_other_user_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, carrier = api_client
        load_id, _ = await _open_load_with_bid(db_session, carrier)

        # The bidding carrier is not the load's owner, and may not enumerate
        # what the competition offered.
        response = await client.get(f"/api/v1/loads/{load_id}/bids")
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "NOT_LOAD_OWNER"

    async def test_owner_sees_the_card_fields(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        _, carrier = api_client
        load_id, shipper_id = await _open_load_with_bid(db_session, carrier)
        owner = (
            await db_session.execute(select(User).where(User.id == shipper_id))
        ).scalar_one()

        async with await _client_as(db_session, owner) as client:
            response = await client.get(f"/api/v1/loads/{load_id}/bids")
        assert response.status_code == 200

        item = response.json()["items"][0]
        # Everything the shipper's bid card draws. Dropping any of these turns
        # a row of the card blank rather than failing loudly.
        for field in (
            "amount_uzs",
            "status",
            "created_at",
            "carrier_name",
            "carrier_rating",
            "plate_number",
            "v_type",
            "capacity_kg",
        ):
            assert field in item, field

    async def test_missing_load_is_not_found(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client
        response = await client.get(f"/api/v1/loads/{uuid.uuid4()}/bids")
        assert response.status_code == 404


class TestBidAcceptance:
    async def test_accept_creates_trip_and_rejects_siblings(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, carrier = api_client
        load_id, shipper_id = await _open_load_with_bid(db_session, carrier)

        vehicles = (
            await db_session.execute(
                text("SELECT id FROM vehicles WHERE carrier_id = :cid LIMIT 2"),
                {"cid": carrier.id},
            )
        ).scalars().all()
        if len(vehicles) < 2:
            pytest.skip("carrier owns one vehicle — cannot test sibling rejection")

        loser = (
            await db_session.execute(
                text(
                    "INSERT INTO bids (load_id, carrier_id, vehicle_id, amount_uzs,"
                    " status) VALUES (:l, :c, :v, 2400000, 'PENDING') RETURNING id"
                ),
                {"l": load_id, "c": carrier.id, "v": vehicles[1]},
            )
        ).scalar_one()
        winner = (
            await db_session.execute(
                text(
                    "SELECT id FROM bids WHERE load_id = :l AND id <> :other LIMIT 1"
                ),
                {"l": load_id, "other": loser},
            )
        ).scalar_one()

        owner = (
            await db_session.execute(select(User).where(User.id == shipper_id))
        ).scalar_one()

        async with await _client_as(db_session, owner) as shipper_client:
            response = await shipper_client.post(f"/api/v1/bids/{winner}/accept")
        assert response.status_code == 200, response.text

        statuses = dict(
            (
                await db_session.execute(
                    text("SELECT id::text, status::text FROM bids WHERE load_id = :l"),
                    {"l": load_id},
                )
            ).all()
        )
        assert statuses[str(winner)] == "ACCEPTED"
        assert statuses[str(loser)] == "REJECTED"

        # The whole point of accepting: a trip exists and the load is off the
        # market.
        trip = (
            await db_session.execute(
                text("SELECT status::text FROM trips WHERE load_id = :l"),
                {"l": load_id},
            )
        ).scalar()
        assert trip == "ASSIGNED"
        load_status = (
            await db_session.execute(
                text("SELECT status::text FROM cargo_loads WHERE id = :l"),
                {"l": load_id},
            )
        ).scalar()
        assert load_status == "MATCHED"

    async def test_non_owner_cannot_accept(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, carrier = api_client
        load_id, _ = await _open_load_with_bid(db_session, carrier)
        bid_id = (
            await db_session.execute(
                text("SELECT id FROM bids WHERE load_id = :l LIMIT 1"), {"l": load_id}
            )
        ).scalar_one()

        # A carrier accepting their own bid would be self-dealing.
        response = await client.post(f"/api/v1/bids/{bid_id}/accept")
        assert response.status_code == 403
