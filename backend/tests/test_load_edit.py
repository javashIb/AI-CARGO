"""Editing a load after it has been posted.

A shipper mistypes a tonnage or has to move a date, and until now the only
remedy was to cancel and repost — losing the load's history and any ranking
computed against it. The rule that matters: a load stops being editable the
moment a carrier commits to it, because at that point the terms are an
agreement rather than a draft.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import UserRole
from app.models.user import User

pytestmark = pytest.mark.db

NOW = datetime.now(UTC)


async def _client_as(session: AsyncSession, user: User | None) -> AsyncClient:
    from app.api.deps import get_current_user, get_optional_user
    from app.db import get_session
    from app.errors import UnauthorizedError
    from app.main import create_app

    def _reject() -> User:
        raise UnauthorizedError("Avtorizatsiya talab qilinadi", code="NOT_AUTHENTICATED")

    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_current_user] = (
        (lambda: user) if user is not None else _reject
    )
    app.dependency_overrides[get_optional_user] = lambda: user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def _shipper(session: AsyncSession) -> User:
    user = (
        await session.execute(
            select(User).where(User.roles.any(UserRole.SHIPPER)).limit(1)
        )
    ).scalar()
    if user is None:
        pytest.skip("database has no seeded shipper — run `make seed`")
    return user


async def _post_load(client: AsyncClient) -> dict:
    response = await client.post(
        "/api/v1/loads",
        json={
            "title": "Tahrir uchun yuk",
            "c_type": "BULK",
            "weight_kg": 18_000,
            "volume_m3": 72.0,
            "allowed_v_types": ["TENT"],
            "pickup": {"lat": 41.2995, "lng": 69.2401},
            "pickup_address": "Sanoat ko'chasi 12",
            "pickup_city": "Tashkent",
            "dropoff": {"lat": 39.7747, "lng": 64.4286},
            "dropoff_address": "Temiryo'l ko'chasi 4",
            "dropoff_city": "Bukhara",
            "pickup_from": (NOW + timedelta(days=1)).isoformat(),
            "pickup_until": (NOW + timedelta(days=2)).isoformat(),
            "deliver_by": (NOW + timedelta(days=4)).isoformat(),
            "budget_min": 2_000_000,
            "budget_max": 2_500_000,
            "currency": "UZS",
            "payment_type": "CASH",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


class TestWhoMayEdit:
    async def test_owner_can_edit_an_open_load(self, db_session: AsyncSession) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            response = await client.patch(
                f"/api/v1/loads/{load['id']}", json={"weight_kg": 17_000}
            )

        assert response.status_code == 200, response.text
        assert response.json()["weight_kg"] == 17_000

    async def test_a_guest_is_unauthenticated(self, db_session: AsyncSession) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)

        async with await _client_as(db_session, None) as guest:
            response = await guest.patch(
                f"/api/v1/loads/{load['id']}", json={"weight_kg": 1_000}
            )
        assert response.status_code == 401

    async def test_another_user_is_refused(self, db_session: AsyncSession) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)

        stranger = (
            await db_session.execute(
                select(User).where(User.id != owner.id).limit(1)
            )
        ).scalar_one()
        async with await _client_as(db_session, stranger) as client:
            response = await client.patch(
                f"/api/v1/loads/{load['id']}", json={"weight_kg": 1_000}
            )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "NOT_LOAD_OWNER"

    async def test_a_missing_load_is_not_found(self, db_session: AsyncSession) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            response = await client.patch(
                f"/api/v1/loads/{uuid.uuid4()}", json={"weight_kg": 1_000}
            )
        assert response.status_code == 404


class TestWhatMayChange:
    async def test_untouched_fields_survive(self, db_session: AsyncSession) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            before = await _post_load(client)
            after = (
                await client.patch(
                    f"/api/v1/loads/{before['id']}", json={"title": "Yangi nom"}
                )
            ).json()

        assert after["title"] == "Yangi nom"
        # A partial edit is partial. Everything else has to come back untouched,
        # which is easy to break by rebuilding the row instead of updating it.
        for field in (
            "weight_kg",
            "volume_m3",
            "c_type",
            "allowed_v_types",
            "pickup_city",
            "dropoff_city",
            "pickup_from",
            "deliver_by",
            "budget_min_uzs",
            "budget_max_uzs",
            "currency",
            "payment_type",
            "shipper_id",
            "status",
        ):
            assert after[field] == before[field], field

    async def test_moving_an_endpoint_recomputes_the_distance(
        self, db_session: AsyncSession
    ) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            before = await _post_load(client)
            after = (
                await client.patch(
                    f"/api/v1/loads/{before['id']}",
                    json={
                        "dropoff": {"lat": 40.7821, "lng": 72.3442},
                        "dropoff_city": "Andijan",
                    },
                )
            ).json()

        # Tashkent -> Andijan is a very different haul from Tashkent -> Bukhara,
        # and a stale route_km would misprice every match against it.
        assert after["dropoff_city"] == "Andijan"
        assert after["route_km"] != before["route_km"]

    async def test_a_usd_budget_is_converted_on_edit(
        self, db_session: AsyncSession
    ) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            after = (
                await client.patch(
                    f"/api/v1/loads/{load['id']}",
                    json={"budget_min": 200, "budget_max": 250, "currency": "USD"},
                )
            ).json()

        # Storing the typed figure straight would put $250 in the table as
        # 250 so'm and make the load look free.
        assert after["currency"] == "USD"
        assert after["budget_max_uzs"] > 250
        assert after["fx_rate_to_uzs"] > 1

    async def test_editing_clears_a_stale_ranking(
        self, db_session: AsyncSession
    ) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            await client.post(f"/api/v1/loads/{load['id']}/match?top_n=3")

            before = (
                await db_session.execute(
                    text("SELECT count(*) FROM matches WHERE load_id = :l"),
                    {"l": load["id"]},
                )
            ).scalar()

            await client.patch(
                f"/api/v1/loads/{load['id']}", json={"weight_kg": 40_000}
            )

        after = (
            await db_session.execute(
                text("SELECT count(*) FROM matches WHERE load_id = :l"),
                {"l": load["id"]},
            )
        ).scalar()
        assert before >= 0
        # A ranking computed against 18 t says nothing about a 40 t load.
        assert after == 0


class TestWhatIsRejected:
    @pytest.mark.parametrize(
        "patch",
        [
            {"weight_kg": 0},
            {"weight_kg": -1},
            {"weight_kg": 999_999},
            {"volume_m3": 0},
            {"volume_m3": 500},
            {"budget_min": 0},
            {"title": "ab"},
        ],
        ids=[
            "zero weight",
            "negative weight",
            "weight above the largest truck",
            "zero volume",
            "volume above the largest trailer",
            "zero budget",
            "title too short",
        ],
    )
    async def test_invalid_values_are_refused(
        self, db_session: AsyncSession, patch: dict
    ) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            response = await client.patch(f"/api/v1/loads/{load['id']}", json=patch)
        assert response.status_code == 422

    async def test_an_inverted_budget_is_refused(
        self, db_session: AsyncSession
    ) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            response = await client.patch(
                f"/api/v1/loads/{load['id']}",
                json={"budget_min": 3_000_000, "budget_max": 1_000_000},
            )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "BUDGET_RANGE_INVALID"

    async def test_an_out_of_order_window_is_refused(
        self, db_session: AsyncSession
    ) -> None:
        # Caught here rather than as a CHECK violation surfacing as a 500.
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            response = await client.patch(
                f"/api/v1/loads/{load['id']}",
                json={"deliver_by": (NOW - timedelta(days=5)).isoformat()},
            )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "WINDOW_INVALID"

    async def test_a_matched_load_is_closed_to_edits(
        self, db_session: AsyncSession
    ) -> None:
        owner = await _shipper(db_session)
        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            await db_session.execute(
                text("UPDATE cargo_loads SET status = 'MATCHED' WHERE id = :id"),
                {"id": load["id"]},
            )
            response = await client.patch(
                f"/api/v1/loads/{load['id']}", json={"weight_kg": 1_000}
            )

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "LOAD_NOT_OPEN"

    async def test_status_and_owner_cannot_be_reassigned(
        self, db_session: AsyncSession
    ) -> None:
        owner = await _shipper(db_session)
        stranger = (
            await db_session.execute(select(User).where(User.id != owner.id).limit(1))
        ).scalar_one()

        async with await _client_as(db_session, owner) as client:
            load = await _post_load(client)
            after = (
                await client.patch(
                    f"/api/v1/loads/{load['id']}",
                    json={
                        "status": "DELIVERED",
                        "shipper_id": str(stranger.id),
                        "route_km": 1,
                        "title": "Nom",
                    },
                )
            ).json()

        # Unknown keys are ignored rather than honoured: neither ownership nor
        # lifecycle is the shipper's to move, and route_km is derived.
        assert after["status"] == "OPEN"
        assert after["shipper_id"] == str(owner.id)
        assert after["title"] == "Nom"
