"""Truck listings, load search, and the notification inbox.

These are the endpoints the mobile app's browse, publish and inbox screens call,
so they are tested through HTTP rather than at the service layer — a filter that
works in Python and breaks in the query string is still broken.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

pytestmark = pytest.mark.db

NOW = datetime.now(UTC)


async def _approved_vehicle(session: AsyncSession, user: User) -> uuid.UUID:
    """The carrier's roomiest approved truck.

    Ordered rather than `LIMIT 1` on an unordered scan: the listings below
    advertise a fixed tonnage, and "whichever row Postgres returns first"
    changes when the database is reseeded, which silently turned these into
    CAPACITY_EXCEEDS_VEHICLE failures that had nothing to do with the code.
    """
    vehicle_id = (
        await session.execute(
            text(
                "SELECT id FROM vehicles WHERE carrier_id = :cid"
                " ORDER BY capacity_kg DESC LIMIT 1"
            ),
            {"cid": user.id},
        )
    ).scalar()
    if vehicle_id is None:
        pytest.skip("seeded carrier owns no vehicle")
    await session.execute(
        text("UPDATE vehicles SET verification_status = 'APPROVED' WHERE id = :v"),
        {"v": vehicle_id},
    )
    await session.execute(
        text(
            "UPDATE users SET verification_status = 'APPROVED', is_verified = TRUE"
            " WHERE id = :u"
        ),
        {"u": user.id},
    )
    await session.refresh(user)
    return vehicle_id


def _listing_body(vehicle_id: uuid.UUID, **overrides: object) -> dict[str, object]:
    body: dict[str, object] = {
        "vehicle_id": str(vehicle_id),
        "origin": {"lat": 39.7747, "lng": 64.4286},
        "origin_city": "Bukhara",
        "dest": {"lat": 41.2995, "lng": 69.2401},
        "dest_city": "Tashkent",
        "available_from": (NOW + timedelta(days=1)).isoformat(),
        "available_until": (NOW + timedelta(days=3)).isoformat(),
        "free_capacity_kg": 15000,
        "free_volume_m3": 50.0,
        "price_per_km": 3200,
        "currency": "UZS",
    }
    body.update(overrides)
    return body


class TestPublishListing:
    async def test_an_approved_driver_can_advertise_a_truck(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)

        response = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["origin_city"] == "Bukhara"
        assert body["dest_city"] == "Tashkent"
        assert body["status"] == "ACTIVE"
        assert body["price_per_km_uzs"] == 3200

    async def test_a_usd_price_is_stored_in_som_and_shown_back_in_dollars(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The stored sum drives every comparison; the displayed figure is
        derived from it, so the two cannot drift apart."""
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)

        response = await client.post(
            "/api/v1/vehicle-listings",
            json=_listing_body(vehicle_id, price_per_km=2, currency="USD"),
        )

        body = response.json()
        assert body["currency"] == "USD"
        assert body["price_per_km"] == 2.0
        assert body["price_per_km_uzs"] == 25300  # 2 × 12 650

    async def test_an_unverified_driver_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        await db_session.execute(
            text("UPDATE users SET verification_status = 'PENDING' WHERE id = :u"),
            {"u": user.id},
        )
        await db_session.refresh(user)

        response = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "DRIVER_NOT_VERIFIED"

    async def test_an_unverified_truck_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        await db_session.execute(
            text("UPDATE vehicles SET verification_status = 'DRAFT' WHERE id = :v"),
            {"v": vehicle_id},
        )

        response = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "VEHICLE_NOT_VERIFIED"

    async def test_free_capacity_above_the_trucks_own_capacity_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """It would poison every search that filters on capacity."""
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)

        response = await client.post(
            "/api/v1/vehicle-listings",
            json=_listing_body(vehicle_id, free_capacity_kg=60000),
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "CAPACITY_EXCEEDS_VEHICLE"

    async def test_a_window_that_ends_before_it_starts_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)

        response = await client.post(
            "/api/v1/vehicle-listings",
            json=_listing_body(
                vehicle_id,
                available_from=(NOW + timedelta(days=3)).isoformat(),
                available_until=(NOW + timedelta(days=1)).isoformat(),
            ),
        )

        assert response.status_code == 422


class TestBrowseListings:
    async def test_browsing_needs_no_account(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Guest mode: a driver evaluating the app sees real supply first."""
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        await client.post("/api/v1/vehicle-listings", json=_listing_body(vehicle_id))

        response = await client.get("/api/v1/vehicle-listings")

        assert response.status_code == 200
        assert response.json()["count"] >= 1

    async def test_filters_by_lane(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        created = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )
        listing_id = created.json()["id"]

        hit = await client.get(
            "/api/v1/vehicle-listings",
            params={"origin_city": "Bukhara", "dest_city": "Tashkent"},
        )
        miss = await client.get(
            "/api/v1/vehicle-listings", params={"origin_city": "Nukus"}
        )

        # Assert on this listing rather than on the size of the whole market:
        # the seed publishes trucks on real corridors, so "no listing anywhere
        # starts in Nukus" stopped being true and said nothing about the filter.
        assert listing_id in {item["id"] for item in hit.json()["items"]}
        assert listing_id not in {item["id"] for item in miss.json()["items"]}

    async def test_an_expired_listing_is_not_browsable(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """A listing is only interesting while it is still true."""
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        created = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )
        listing_id = created.json()["id"]
        # Both ends move: the table's CHECK refuses a window that ends before it
        # starts, which is the constraint doing its job.
        await db_session.execute(
            text(
                "UPDATE vehicle_listings"
                "   SET available_from  = now() - interval '3 days',"
                "       available_until = now() - interval '1 day'"
                " WHERE id = :id"
            ),
            {"id": listing_id},
        )

        public = await client.get("/api/v1/vehicle-listings")
        assert listing_id not in {item["id"] for item in public.json()["items"]}

        # ...but the driver still sees their own, or they cannot tell what
        # happened to a listing that simply vanished.
        own = await client.get("/api/v1/vehicle-listings", params={"mine": True})
        assert listing_id in {item["id"] for item in own.json()["items"]}


class TestListingLifecycle:
    async def test_owner_can_cancel(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        created = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )
        listing_id = created.json()["id"]

        response = await client.patch(
            f"/api/v1/vehicle-listings/{listing_id}", json={"status": "CANCELLED"}
        )

        assert response.status_code == 200
        assert response.json()["status"] == "CANCELLED"

    async def test_a_stranger_cannot_touch_someone_elses_listing(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _approved_vehicle(db_session, user)
        created = await client.post(
            "/api/v1/vehicle-listings", json=_listing_body(vehicle_id)
        )
        listing_id = created.json()["id"]
        other = (
            await db_session.execute(
                text("SELECT id FROM users WHERE id <> :u LIMIT 1"), {"u": user.id}
            )
        ).scalar()
        await db_session.execute(
            text("UPDATE vehicle_listings SET carrier_id = :o WHERE id = :id"),
            {"o": other, "id": listing_id},
        )

        response = await client.delete(f"/api/v1/vehicle-listings/{listing_id}")

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "NOT_LISTING_OWNER"


class TestLoadSearch:
    async def test_filters_by_budget_floor_against_the_ceiling(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        """"At least 2M" must return loads that *could* pay it."""
        client, _ = api_client

        response = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "min_budget_uzs": 2_000_000}
        )

        assert response.status_code == 200
        assert all(
            item["budget_max_uzs"] >= 2_000_000 for item in response.json()["items"]
        )

    async def test_filters_by_weight_ceiling(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client

        response = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "max_weight_kg": 5000}
        )

        assert all(item["weight_kg"] <= 5000 for item in response.json()["items"])

    async def test_trailer_filter_includes_loads_that_accept_anything(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        """An empty allowed_v_types means "any trailer" and must still match."""
        client, _ = api_client

        response = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "v_type": "TENT"}
        )

        items = response.json()["items"]
        assert items, "no loads matched a TENT filter"
        assert all(
            not item["allowed_v_types"] or "TENT" in item["allowed_v_types"]
            for item in items
        )

    async def test_sorting_by_budget_is_descending(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client

        response = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "sort": "budget_desc", "limit": 20}
        )

        budgets = [item["budget_max_uzs"] for item in response.json()["items"]]
        assert budgets == sorted(budgets, reverse=True)

    async def test_a_non_default_sort_returns_no_pagination_cursor(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        """The cursor is a created_at value; under another sort it would
        silently drop rows from page two."""
        client, _ = api_client

        response = await client.get(
            "/api/v1/loads", params={"sort": "budget_desc", "limit": 5}
        )

        assert response.json()["next_cursor"] is None

    async def test_free_text_matches_a_city(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client

        response = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "q": "bukhara"}
        )

        items = response.json()["items"]
        assert items
        assert all(
            "bukhara" in (item["pickup_city"] + item["dropoff_city"] + item["title"]).lower()
            for item in items
        )


class TestDevicesAndNotifications:
    async def test_registering_a_device_is_idempotent(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        body = {"token": "fcm-token-abc", "platform": "ANDROID", "locale": "uz"}

        first = await client.post("/api/v1/devices", json=body)
        second = await client.post("/api/v1/devices", json=body)

        assert first.status_code == 204
        assert second.status_code == 204
        count = (
            await db_session.execute(
                text("SELECT count(*) FROM device_tokens WHERE token = :t"),
                {"t": "fcm-token-abc"},
            )
        ).scalar_one()
        assert count == 1

    async def test_a_reused_handset_moves_the_token_to_the_new_account(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Otherwise the previous owner keeps getting this phone's pushes."""
        client, user = api_client
        other = (
            await db_session.execute(
                text("SELECT id FROM users WHERE id <> :u LIMIT 1"), {"u": user.id}
            )
        ).scalar()
        await db_session.execute(
            text(
                "INSERT INTO device_tokens (user_id, token, platform)"
                " VALUES (:u, 'shared-handset', 'ANDROID')"
            ),
            {"u": other},
        )

        await client.post(
            "/api/v1/devices",
            json={"token": "shared-handset", "platform": "ANDROID", "locale": "ru"},
        )

        owner = (
            await db_session.execute(
                text("SELECT user_id FROM device_tokens WHERE token = 'shared-handset'")
            )
        ).scalar()
        assert owner == user.id

    async def test_inbox_returns_notifications_with_an_unread_count(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        await db_session.execute(
            text(
                "INSERT INTO notifications (user_id, kind, title, body, payload)"
                " VALUES (:u, 'NEW_MATCH', 'Yangi moslik', 'Sizga yuk topildi',"
                " '{\"screen\":\"load\"}'::jsonb)"
            ),
            {"u": user.id},
        )

        response = await client.get("/api/v1/notifications")

        body = response.json()
        assert body["unread_count"] >= 1
        assert body["items"][0]["payload"] == {"screen": "load"}

    async def test_marking_read_twice_does_not_move_the_timestamp(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Otherwise "when did I first see this" becomes unanswerable."""
        client, user = api_client
        notification_id = (
            await db_session.execute(
                text(
                    "INSERT INTO notifications (user_id, kind, title, body)"
                    " VALUES (:u, 'SYSTEM', 'Salom', 'Xabar') RETURNING id"
                ),
                {"u": user.id},
            )
        ).scalar_one()

        first = await client.post(f"/api/v1/notifications/{notification_id}/read")
        second = await client.post(f"/api/v1/notifications/{notification_id}/read")

        assert first.json()["read_at"] is not None
        assert first.json()["read_at"] == second.json()["read_at"]

    async def test_read_all_clears_the_badge(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        await db_session.execute(
            text(
                "INSERT INTO notifications (user_id, kind, title, body)"
                " VALUES (:u, 'SYSTEM', 'a', 'b'), (:u, 'SYSTEM', 'c', 'd')"
            ),
            {"u": user.id},
        )

        await client.post("/api/v1/notifications/read-all")

        assert (await client.get("/api/v1/notifications")).json()["unread_count"] == 0


class TestProfileAndFx:
    async def test_me_exposes_the_verification_status(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        """The mobile app branches on this to decide which screen to show."""
        client, _ = api_client

        body = (await client.get("/api/v1/me")).json()

        assert "verification_status" in body
        assert body["verification_status"] in {
            "DRAFT",
            "PENDING",
            "APPROVED",
            "REJECTED",
            "SUSPENDED",
        }

    async def test_profile_update_touches_only_what_was_sent(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client
        before = (await client.get("/api/v1/me")).json()

        response = await client.patch("/api/v1/me", json={"locale": "ru"})

        assert response.status_code == 200
        assert response.json()["locale"] == "ru"
        assert response.json()["full_name"] == before["full_name"]

    async def test_fx_rates_are_published_for_the_currency_picker(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client

        body = (await client.get("/api/v1/fx-rates")).json()

        assert body["base"] == "UZS"
        assert body["rates"]["UZS"] == 1
        assert body["rates"]["USD"] > 1000


class TestLoadCurrency:
    """Money entered in one currency must be stored in another, correctly.

    This is the highest-consequence conversion in the product: the app sends
    what the shipper typed, and the server is the only place that knows the
    rate. Getting it wrong under-prices a load by four orders of magnitude,
    which is exactly what happened before `budget_min`/`budget_max` existed —
    the typed figure went straight into budget_min_uzs.
    """

    async def _body(self, db_session: AsyncSession, **over: object) -> dict[str, object]:
        from datetime import timedelta

        body: dict[str, object] = {
            "title": "Currency test",
            "c_type": "GENERAL",
            "weight_kg": 1000,
            "volume_m3": 10.0,
            "pickup": {"lat": 41.2995, "lng": 69.2401},
            "pickup_address": "A street 1",
            "pickup_city": "Tashkent",
            "dropoff": {"lat": 39.7747, "lng": 64.4286},
            "dropoff_address": "B street 2",
            "dropoff_city": "Bukhara",
            "pickup_from": (NOW + timedelta(days=1)).isoformat(),
            "pickup_until": (NOW + timedelta(days=2)).isoformat(),
            "deliver_by": (NOW + timedelta(days=4)).isoformat(),
        }
        body.update(over)
        return body

    async def _as_shipper(self, db_session: AsyncSession, user: User) -> None:
        await db_session.execute(
            text("UPDATE users SET roles = roles || '{SHIPPER}'::user_role[]"
                 " WHERE id = :u AND NOT ('SHIPPER' = ANY(roles::text[]))"),
            {"u": user.id},
        )
        await db_session.refresh(user)

    async def test_usd_is_converted_to_som_at_the_stored_rate(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        await self._as_shipper(db_session, user)

        response = await client.post(
            "/api/v1/loads",
            json=await self._body(
                db_session, budget_min=1000, budget_max=1200, currency="USD"
            ),
        )

        assert response.status_code == 201, response.text
        body = response.json()
        # 1 000 × 12 650 — not 1 000, which is what the bug stored.
        assert body["budget_min_uzs"] == 12_650_000
        assert body["budget_max_uzs"] == 15_180_000

    async def test_som_is_stored_unchanged(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        await self._as_shipper(db_session, user)

        response = await client.post(
            "/api/v1/loads",
            json=await self._body(
                db_session, budget_min=1_900_000, budget_max=2_400_000, currency="UZS"
            ),
        )

        assert response.json()["budget_min_uzs"] == 1_900_000

    async def test_the_legacy_som_fields_still_work(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The web app posts budget_min_uzs directly and must keep working."""
        client, user = api_client
        await self._as_shipper(db_session, user)

        response = await client.post(
            "/api/v1/loads",
            json=await self._body(
                db_session, budget_min_uzs=1_900_000, budget_max_uzs=2_400_000
            ),
        )

        assert response.status_code == 201
        assert response.json()["budget_min_uzs"] == 1_900_000


class TestLoadRequirementFields:
    """Payment type and required body type, end to end.

    Both are filters a driver uses before deciding a job is worth taking, so
    they have to survive the round trip — stored, returned, and filterable.
    A field that saves but never comes back is invisible to the person it was
    added for.
    """

    async def _post(
        self, client: AsyncClient, db_session: AsyncSession, user: User, **over: object
    ):
        from datetime import timedelta

        await db_session.execute(
            text("UPDATE users SET roles = roles || '{SHIPPER}'::user_role[]"
                 " WHERE id = :u AND NOT ('SHIPPER' = ANY(roles::text[]))"),
            {"u": user.id},
        )
        await db_session.refresh(user)
        body: dict[str, object] = {
            "title": "Requirement fields",
            "c_type": "GENERAL",
            "weight_kg": 1000,
            "volume_m3": 10.0,
            "pickup": {"lat": 41.2995, "lng": 69.2401},
            "pickup_address": "A street 1",
            "pickup_city": "Tashkent",
            "dropoff": {"lat": 39.7747, "lng": 64.4286},
            "dropoff_address": "B street 2",
            "dropoff_city": "Bukhara",
            "pickup_from": (NOW + timedelta(days=1)).isoformat(),
            "pickup_until": (NOW + timedelta(days=2)).isoformat(),
            "deliver_by": (NOW + timedelta(days=4)).isoformat(),
            "budget_min": 1_000_000,
            "budget_max": 1_200_000,
            "currency": "UZS",
        }
        body.update(over)
        return await client.post("/api/v1/loads", json=body)

    async def test_payment_type_round_trips(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client

        created = await self._post(
            client, db_session, user, payment_type="BANK_TRANSFER"
        )

        assert created.status_code == 201, created.text
        assert created.json()["payment_type"] == "BANK_TRANSFER"
        fetched = await client.get(f"/api/v1/loads/{created.json()['id']}")
        assert fetched.json()["payment_type"] == "BANK_TRANSFER"

    async def test_payment_type_defaults_to_cash(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The web app does not send it and must keep working."""
        client, user = api_client

        created = await self._post(client, db_session, user)

        assert created.json()["payment_type"] == "CASH"

    async def test_loads_can_be_filtered_by_payment_type(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        await self._post(client, db_session, user, payment_type="DEFERRED")

        listed = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "payment_type": "DEFERRED"}
        )

        items = listed.json()["items"]
        assert items
        assert all(i["payment_type"] == "DEFERRED" for i in items)

    async def test_required_body_types_round_trip(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The cargo's *required* body type, distinct from a truck's own type."""
        client, user = api_client

        created = await self._post(
            client, db_session, user, allowed_v_types=["REEFER", "ISOTHERMAL"]
        )

        assert created.status_code == 201, created.text
        assert set(created.json()["allowed_v_types"]) == {"REEFER", "ISOTHERMAL"}

    async def test_a_body_type_filter_matches_loads_that_accept_anything(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """An empty allowed_v_types means "any trailer" and must still match."""
        client, user = api_client
        await self._post(client, db_session, user, allowed_v_types=[])

        listed = await client.get(
            "/api/v1/loads", params={"status": "OPEN", "v_type": "TENT"}
        )

        items = listed.json()["items"]
        assert items
        assert all(
            not i["allowed_v_types"] or "TENT" in i["allowed_v_types"] for i in items
        )

    async def test_currency_and_rate_come_back_with_the_load(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Without these the app cannot render the price as it was entered."""
        client, user = api_client

        created = await self._post(
            client, db_session, user, budget_min=1000, budget_max=1200, currency="USD"
        )

        body = created.json()
        assert body["currency"] == "USD"
        assert body["fx_rate_to_uzs"] == 12650.0
        assert body["budget_min_uzs"] == 12_650_000
        assert body["budget_max_uzs"] == 15_180_000
