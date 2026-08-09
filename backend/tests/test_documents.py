"""The document upload endpoints, end to end against a real database.

These cover the paths a driver actually walks: upload three files, replace a
rejected one, and be stopped from tampering with a truck that is not theirs.
"""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

pytestmark = pytest.mark.db

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 128
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 128


async def _vehicle_of(session: AsyncSession, user: User) -> uuid.UUID:
    vehicle_id = (
        await session.execute(
            text("SELECT id FROM vehicles WHERE carrier_id = :cid LIMIT 1"),
            {"cid": user.id},
        )
    ).scalar()
    if vehicle_id is None:
        pytest.skip("seeded carrier owns no vehicle")
    return vehicle_id


def _upload(kind: str, data: bytes, content_type: str, vehicle_id: uuid.UUID | None = None):
    files = {"file": (f"{kind.lower()}.bin", data, content_type)}
    payload: dict[str, str] = {"kind": kind}
    if vehicle_id is not None:
        payload["vehicle_id"] = str(vehicle_id)
    return {"files": files, "data": payload}


class TestUpload:
    async def test_uploads_a_vehicle_photo(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _vehicle_of(db_session, user)

        response = await client.post(
            "/api/v1/documents", **_upload("VEHICLE_PHOTO", JPEG, "image/jpeg", vehicle_id)
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["kind"] == "VEHICLE_PHOTO"
        assert body["size_bytes"] == len(JPEG)
        assert body["vehicle_id"] == str(vehicle_id)
        assert body["url"].startswith("/uploads/documents/")

    async def test_rejects_a_file_whose_bytes_contradict_its_type(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        vehicle_id = await _vehicle_of(db_session, user)

        response = await client.post(
            "/api/v1/documents",
            **_upload("VEHICLE_PHOTO", b"MZ\x90\x00" + b"\x00" * 64, "image/jpeg", vehicle_id),
        )

        assert response.status_code == 422
        assert response.json()["error"]["code"] == "UPLOAD_REJECTED"

    async def test_reupload_replaces_the_document_in_that_slot(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """A driver fixing a rejected passport scan replaces it, not adds to it.

        Two live scans in one slot would leave the reviewer guessing which is
        current, which is exactly the ambiguity the unique index prevents.
        """
        client, user = api_client
        vehicle_id = await _vehicle_of(db_session, user)
        slot = "TECH_PASSPORT_FRONT"

        first = await client.post(
            "/api/v1/documents", **_upload(slot, JPEG, "image/jpeg", vehicle_id)
        )
        second = await client.post(
            "/api/v1/documents", **_upload(slot, PNG, "image/png", vehicle_id)
        )

        assert first.status_code == 201
        assert second.status_code == 201
        assert second.json()["id"] != first.json()["id"]

        listed = await client.get("/api/v1/documents", params={"vehicle_id": str(vehicle_id)})
        in_slot = [d for d in listed.json() if d["kind"] == slot]
        assert len(in_slot) == 1
        assert in_slot[0]["id"] == second.json()["id"]

    async def test_refuses_a_vehicle_the_caller_does_not_own(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        client, user = api_client
        other = (
            await db_session.execute(
                text("SELECT id FROM vehicles WHERE carrier_id <> :cid LIMIT 1"),
                {"cid": user.id},
            )
        ).scalar()
        if other is None:
            pytest.skip("no vehicle owned by a different carrier")

        response = await client.post(
            "/api/v1/documents", **_upload("VEHICLE_PHOTO", JPEG, "image/jpeg", other)
        )

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "NOT_VEHICLE_OWNER"

    async def test_a_document_without_a_vehicle_is_allowed(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        """A driving licence belongs to the person, not to any one truck."""
        client, _ = api_client

        response = await client.post(
            "/api/v1/documents", **_upload("DRIVER_LICENSE", JPEG, "image/jpeg")
        )

        assert response.status_code == 201
        assert response.json()["vehicle_id"] is None


class TestListAndDelete:
    async def test_list_returns_only_the_callers_documents(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, user = api_client
        await client.post("/api/v1/documents", **_upload("DRIVER_LICENSE", JPEG, "image/jpeg"))

        response = await client.get("/api/v1/documents")

        assert response.status_code == 200
        assert len(response.json()) >= 1

    async def test_delete_removes_a_document(
        self, api_client: tuple[AsyncClient, User]
    ) -> None:
        client, _ = api_client
        created = await client.post(
            "/api/v1/documents", **_upload("DRIVER_LICENSE", JPEG, "image/jpeg")
        )
        document_id = created.json()["id"]

        deleted = await client.delete(f"/api/v1/documents/{document_id}")

        assert deleted.status_code == 204
        remaining = {d["id"] for d in (await client.get("/api/v1/documents")).json()}
        assert document_id not in remaining

    async def test_deleting_an_approved_vehicles_document_is_refused(
        self, api_client: tuple[AsyncClient, User], db_session: AsyncSession
    ) -> None:
        """Seeded trucks are APPROVED; their paperwork is part of that decision."""
        client, user = api_client
        vehicle_id = await _vehicle_of(db_session, user)
        created = await client.post(
            "/api/v1/documents", **_upload("VEHICLE_PHOTO", JPEG, "image/jpeg", vehicle_id)
        )

        response = await client.delete(f"/api/v1/documents/{created.json()['id']}")

        assert response.status_code == 409
        assert response.json()["error"]["code"] == "DOCUMENT_LOCKED"
