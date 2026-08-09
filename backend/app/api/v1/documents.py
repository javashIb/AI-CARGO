"""Vehicle paperwork and driver identity documents.

The mobile app uploads a photo of the truck and both sides of its technical
passport; an admin looks at them and approves or rejects the driver. Nothing in
the web build did this — CLAUDE.md §1 cut document handling entirely.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, File, Form, Query, UploadFile, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.models.document import Document
from app.models.enums import DocumentKind, UserRole, VerificationStatus
from app.models.vehicle import Vehicle
from app.services.storage import get_storage, object_key, validate_upload

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: DocumentKind
    url: str
    content_type: str
    size_bytes: int
    vehicle_id: uuid.UUID | None
    created_at: datetime


async def _owned_vehicle(
    session: DbSession, user: CurrentUser, vehicle_id: uuid.UUID
) -> Vehicle:
    """Fetch a vehicle, refusing if it is not the caller's."""
    vehicle = (
        await session.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    ).scalar_one_or_none()
    if vehicle is None:
        raise NotFoundError("Transport topilmadi", code="VEHICLE_NOT_FOUND")
    if vehicle.carrier_id != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Bu transport sizga tegishli emas", code="NOT_VEHICLE_OWNER")
    return vehicle


@router.post(
    "",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document",
)
async def upload_document(
    session: DbSession,
    user: CurrentUser,
    kind: Annotated[DocumentKind, Form()],
    file: Annotated[UploadFile, File()],
    vehicle_id: Annotated[uuid.UUID | None, Form()] = None,
) -> DocumentOut:
    """Store one file and record it against the caller (and optionally a truck).

    Re-uploading the same slot for the same vehicle replaces what was there,
    which is what a driver fixing a rejected passport scan expects. The old blob
    is deleted afterwards: if that cleanup fails the request still succeeds,
    because an orphaned file costs pennies and a failed upload costs a job.
    """
    vehicle: Vehicle | None = None
    if vehicle_id is not None:
        vehicle = await _owned_vehicle(session, user, vehicle_id)
        if vehicle.verification_status == VerificationStatus.PENDING:
            raise ConflictError(
                "Hujjatlar tekshiruvda. Yangi fayl yuklab bo'lmaydi.",
                code="VERIFICATION_IN_REVIEW",
            )

    data = await file.read()
    extension = validate_upload(data, file.content_type or "")

    storage = get_storage()
    url = await storage.put(
        object_key(f"documents/{user.id}", extension),
        data,
        file.content_type or "application/octet-stream",
    )

    superseded: Document | None = None
    if vehicle_id is not None:
        superseded = (
            await session.execute(
                select(Document).where(
                    Document.vehicle_id == vehicle_id, Document.kind == kind
                )
            )
        ).scalar_one_or_none()
        if superseded is not None:
            await session.delete(superseded)
            # Flush before inserting: the unique (vehicle_id, kind) index would
            # otherwise reject the new row against the one still pending delete.
            await session.flush()

    document = Document(
        owner_id=user.id,
        vehicle_id=vehicle_id,
        kind=kind,
        url=url,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(data),
    )
    session.add(document)

    # A replaced document invalidates a previous rejection: the driver has acted
    # on it, so the truck goes back to DRAFT and can be submitted again.
    if vehicle is not None and vehicle.verification_status == VerificationStatus.REJECTED:
        vehicle.verification_status = VerificationStatus.DRAFT
        vehicle.rejection_reason = None

    await session.commit()
    await session.refresh(document)

    if superseded is not None:
        await storage.delete(superseded.url)

    return DocumentOut.model_validate(document)


@router.get("", response_model=list[DocumentOut], summary="List the caller's documents")
async def list_documents(
    session: DbSession,
    user: CurrentUser,
    vehicle_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[DocumentOut]:
    """Everything this user has uploaded, newest first.

    The app uses this to render "2 of 3 documents uploaded" before letting the
    driver submit for verification.
    """
    query = select(Document).where(Document.owner_id == user.id)
    if vehicle_id is not None:
        query = query.where(Document.vehicle_id == vehicle_id)

    rows = (
        await session.execute(query.order_by(Document.created_at.desc()))
    ).scalars().all()
    return [DocumentOut.model_validate(row) for row in rows]


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    # Explicit: with `from __future__ import annotations` the `-> None` return
    # annotation resolves to the NoneType *class*, which FastAPI reads as a
    # real response model and then rejects against a 204.
    response_model=None,
    summary="Delete a document",
)
async def delete_document(
    session: DbSession, user: CurrentUser, document_id: uuid.UUID
) -> None:
    """Remove a document the caller owns, unless it is already under review."""
    document = (
        await session.execute(select(Document).where(Document.id == document_id))
    ).scalar_one_or_none()
    if document is None:
        raise NotFoundError("Hujjat topilmadi", code="DOCUMENT_NOT_FOUND")
    if document.owner_id != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Bu hujjat sizga tegishli emas", code="NOT_DOCUMENT_OWNER")

    if document.vehicle_id is not None:
        vehicle = (
            await session.execute(
                select(Vehicle).where(Vehicle.id == document.vehicle_id)
            )
        ).scalar_one_or_none()
        if vehicle is not None and vehicle.verification_status in {
            VerificationStatus.PENDING,
            VerificationStatus.APPROVED,
        }:
            raise ConflictError(
                "Tasdiqlangan yoki tekshiruvdagi hujjatni o'chirib bo'lmaydi",
                code="DOCUMENT_LOCKED",
            )

    url = document.url
    await session.delete(document)
    await session.commit()
    await get_storage().delete(url)
