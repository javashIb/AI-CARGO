"""The driver verification lifecycle, end to end.

The path that matters is the unhappy one: submit with a document missing, get
rejected with a reason, fix it, resubmit, get approved. That loop is the whole
feature — an approve-only test would pass against an implementation a driver
could never escape from.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import VerificationStatus
from app.models.user import User
from app.services.verification import require_approved_driver

pytestmark = pytest.mark.db

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 128
VEHICLE_SLOTS = ["VEHICLE_PHOTO", "TECH_PASSPORT_FRONT", "TECH_PASSPORT_BACK"]


async def _fresh_vehicle(session: AsyncSession, user: User) -> uuid.UUID:
    """A truck belonging to the caller, reset to DRAFT with no documents.

    The seed marks every vehicle APPROVED so the demo fleet stays matchable;
    these tests need one that has not been through review yet.
    """
    vehicle_id = (
        await session.execute(
            text("SELECT id FROM vehicles WHERE carrier_id = :cid LIMIT 1"),
            {"cid": user.id},
        )
    ).scalar()
    if vehicle_id is None:
        pytest.skip("seeded carrier owns no vehicle")

    await session.execute(
        text(
            "UPDATE vehicles SET verification_status = 'DRAFT', submitted_at = NULL,"
            " reviewed_at = NULL, rejection_reason = NULL WHERE id = :vid"
        ),
        {"vid": vehicle_id},
    )
    await session.execute(
        text("DELETE FROM documents WHERE vehicle_id = :vid"), {"vid": vehicle_id}
    )
    return vehicle_id


async def _make_admin(session: AsyncSession, user: User) -> None:
    await session.execute(
        text("UPDATE users SET roles = roles || '{ADMIN}'::user_role[] WHERE id = :uid"),
        {"uid": user.id},
    )
    await session.refresh(user)


def _upload(kind: str, vehicle_id: uuid.UUID | None = None) -> dict[str, object]:
    files = {"file": (f"{kind.lower()}.jpg", JPEG, "image/jpeg")}
    data: dict[str, str] = {"kind": kind}
    if vehicle_id is not None:
        data["vehicle_id"] = str(vehicle_id)
    return {"files": files, "data": data}


class TestDriverView:
    async def test_reports_what_is_still_missing(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The app renders progress from this, so it must list gaps, not just fail."""
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)

        body = (await client.get("/api/v1/verification")).json()
        vehicle = next(v for v in body["vehicles"] if v["vehicle_id"] == str(vehicle_id))

        assert set(vehicle["missing_documents"]) == set(VEHICLE_SLOTS)
        assert vehicle["can_submit"] is False

    async def test_can_submit_flips_once_every_slot_is_filled(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)

        for slot in VEHICLE_SLOTS:
            await client.post("/api/v1/documents", **_upload(slot, vehicle_id))

        body = (await client.get("/api/v1/verification")).json()
        vehicle = next(v for v in body["vehicles"] if v["vehicle_id"] == str(vehicle_id))

        assert vehicle["missing_documents"] == []
        assert vehicle["can_submit"] is True


class TestSubmission:
    async def test_submitting_with_a_missing_document_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        await client.post("/api/v1/documents", **_upload("VEHICLE_PHOTO", vehicle_id))

        response = await client.post(
            f"/api/v1/vehicles/{vehicle_id}/verification/submit"
        )

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "DOCUMENTS_INCOMPLETE"

    async def test_a_complete_submission_enters_the_queue(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        for slot in VEHICLE_SLOTS:
            await client.post("/api/v1/documents", **_upload(slot, vehicle_id))

        response = await client.post(
            f"/api/v1/vehicles/{vehicle_id}/verification/submit"
        )

        assert response.status_code == 200, response.text
        assert response.json()["status"] == "PENDING"
        assert response.json()["submitted_at"] is not None

    async def test_submitting_twice_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        for slot in VEHICLE_SLOTS:
            await client.post("/api/v1/documents", **_upload(slot, vehicle_id))
        await client.post(f"/api/v1/vehicles/{vehicle_id}/verification/submit")

        again = await client.post(f"/api/v1/vehicles/{vehicle_id}/verification/submit")

        assert again.status_code == 409
        assert again.json()["error"]["code"] == "ALREADY_SUBMITTED"

    async def test_documents_are_locked_while_under_review(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """A driver swapping a scan mid-review would change what the admin sees."""
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        for slot in VEHICLE_SLOTS:
            await client.post("/api/v1/documents", **_upload(slot, vehicle_id))
        await client.post(f"/api/v1/vehicles/{vehicle_id}/verification/submit")

        response = await client.post(
            "/api/v1/documents", **_upload("VEHICLE_PHOTO", vehicle_id)
        )

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "VERIFICATION_IN_REVIEW"


class TestAdminReview:
    async def test_queue_lists_the_submission_with_its_documents(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        for slot in VEHICLE_SLOTS:
            await client.post("/api/v1/documents", **_upload(slot, vehicle_id))
        await client.post(f"/api/v1/vehicles/{vehicle_id}/verification/submit")
        await _make_admin(db_session, user)

        queue = (await client.get("/api/v1/admin/verifications")).json()
        entry = next(i for i in queue if i["id"] == str(vehicle_id))

        assert entry["subject"] == "VEHICLE"
        assert {d["kind"] for d in entry["documents"]} == set(VEHICLE_SLOTS)
        assert entry["owner_phone"].startswith("+998")

    async def test_the_queue_is_admin_only(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client

        response = await client.get("/api/v1/admin/verifications")

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "INSUFFICIENT_ROLE"

    async def test_rejection_without_a_reason_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Otherwise the driver resubmits the same documents, unchanged."""
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        await _make_admin(db_session, user)

        response = await client.post(
            f"/api/v1/admin/verifications/vehicles/{vehicle_id}",
            json={"approve": False, "reason": "   "},
        )

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "REASON_REQUIRED"

    async def test_reject_then_fix_then_approve(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The full loop. A driver must be able to get out of a rejection."""
        client, user = api_client
        vehicle_id = await _fresh_vehicle(db_session, user)
        for slot in VEHICLE_SLOTS:
            await client.post("/api/v1/documents", **_upload(slot, vehicle_id))
        await client.post(f"/api/v1/vehicles/{vehicle_id}/verification/submit")
        await _make_admin(db_session, user)

        rejected = await client.post(
            f"/api/v1/admin/verifications/vehicles/{vehicle_id}",
            json={"approve": False, "reason": "Tex passport o'qilmayapti"},
        )
        assert rejected.json()["status"] == "REJECTED"
        assert rejected.json()["rejection_reason"] == "Tex passport o'qilmayapti"

        # Replacing the bad scan clears the rejection and reopens submission.
        replaced = await client.post(
            "/api/v1/documents", **_upload("TECH_PASSPORT_FRONT", vehicle_id)
        )
        assert replaced.status_code == 201

        resubmitted = await client.post(
            f"/api/v1/vehicles/{vehicle_id}/verification/submit"
        )
        assert resubmitted.status_code == 200
        assert resubmitted.json()["status"] == "PENDING"

        approved = await client.post(
            f"/api/v1/admin/verifications/vehicles/{vehicle_id}",
            json={"approve": True},
        )
        assert approved.json()["status"] == "APPROVED"
        assert approved.json()["rejection_reason"] is None

    async def test_approving_a_driver_notifies_them(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Push is unreliable, so the row is written whether or not it is sent."""
        client, user = api_client
        await _make_admin(db_session, user)

        await client.post(
            f"/api/v1/admin/verifications/drivers/{user.id}", json={"approve": True}
        )

        kind = (
            await db_session.execute(
                text(
                    "SELECT kind::text FROM notifications WHERE user_id = :uid"
                    " ORDER BY created_at DESC LIMIT 1"
                ),
                {"uid": user.id},
            )
        ).scalar()
        assert kind == "VERIFICATION_APPROVED"

    async def test_approval_keeps_the_legacy_boolean_in_step(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """The web app still reads is_verified; the two must never disagree."""
        client, user = api_client
        await _make_admin(db_session, user)

        await client.post(
            f"/api/v1/admin/verifications/drivers/{user.id}",
            json={"approve": False, "reason": "Guvohnoma muddati tugagan"},
        )

        row = (
            await db_session.execute(
                text(
                    "SELECT is_verified, verification_status::text FROM users"
                    " WHERE id = :uid"
                ),
                {"uid": user.id},
            )
        ).one()
        assert row[0] is False
        assert row[1] == "REJECTED"


class TestGate:
    """`require_approved_driver` guards bidding and publishing a truck listing."""

    def test_approved_passes(self) -> None:
        user = User(verification_status=VerificationStatus.APPROVED)
        require_approved_driver(user)

    @pytest.mark.parametrize(
        "status",
        [
            VerificationStatus.DRAFT,
            VerificationStatus.PENDING,
            VerificationStatus.REJECTED,
            VerificationStatus.SUSPENDED,
        ],
    )
    def test_every_other_state_is_blocked_with_a_distinct_message(
        self, status: VerificationStatus
    ) -> None:
        """"Wait" and "fix this" are not the same instruction to a driver."""
        from app.errors import ForbiddenError

        user = User(verification_status=status, rejection_reason="Sabab")
        with pytest.raises(ForbiddenError) as caught:
            require_approved_driver(user)
        assert caught.value.code == "DRIVER_NOT_VERIFIED"
        assert caught.value.message
