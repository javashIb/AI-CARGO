"""Verification: what a driver sees, and what an admin decides.

Both halves live here because they are two views of one queue — keeping them
together makes it obvious that the status a driver reads is the status an admin
wrote, with no second source of truth in between.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text

from app.api.deps import CurrentUser, DbSession, require_roles
from app.models.enums import DocumentKind, UserRole, VerificationStatus
from app.models.user import User
from app.services import verification as service

router = APIRouter(tags=["verification"])

AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]


# --------------------------------------------------------------------------- #
# what the driver sees
# --------------------------------------------------------------------------- #


class VerificationOut(BaseModel):
    """One subject's standing, plus what is still missing to move it forward."""

    model_config = ConfigDict(from_attributes=True)

    status: VerificationStatus
    rejection_reason: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    missing_documents: list[DocumentKind] = Field(default_factory=list)
    can_submit: bool = False


class VehicleVerificationOut(VerificationOut):
    vehicle_id: uuid.UUID
    plate_number: str


class VerificationStatusOut(BaseModel):
    driver: VerificationOut
    vehicles: list[VehicleVerificationOut]


def _view(subject: Any, missing: list[DocumentKind]) -> dict[str, Any]:
    return {
        "status": subject.verification_status,
        "rejection_reason": subject.rejection_reason,
        "submitted_at": subject.submitted_at,
        "reviewed_at": subject.reviewed_at,
        "missing_documents": missing,
        "can_submit": (
            subject.verification_status in service.SUBMITTABLE and not missing
        ),
    }


@router.get(
    "/verification",
    response_model=VerificationStatusOut,
    summary="The caller's verification standing",
)
async def my_verification(
    session: DbSession, user: CurrentUser
) -> VerificationStatusOut:
    """Everything the app needs to draw the verification screen in one call.

    One request rather than one per truck: a driver with three trucks on a
    patchy connection should not need four round trips to see where they stand.
    """
    driver_missing = await service.missing_documents(
        session, owner_id=user.id, vehicle_id=None
    )

    from app.models.vehicle import Vehicle

    vehicles = (
        await session.execute(
            select(Vehicle)
            .where(Vehicle.carrier_id == user.id)
            .order_by(Vehicle.created_at)
        )
    ).scalars().all()

    vehicle_views: list[VehicleVerificationOut] = []
    for vehicle in vehicles:
        missing = await service.missing_documents(
            session, owner_id=user.id, vehicle_id=vehicle.id
        )
        vehicle_views.append(
            VehicleVerificationOut(
                vehicle_id=vehicle.id,
                plate_number=vehicle.plate_number,
                **_view(vehicle, missing),
            )
        )

    return VerificationStatusOut(
        driver=VerificationOut(**_view(user, driver_missing)),
        vehicles=vehicle_views,
    )


@router.post(
    "/verification/submit",
    response_model=VerificationOut,
    summary="Submit the caller's own documents",
)
async def submit_driver(session: DbSession, user: CurrentUser) -> VerificationOut:
    updated = await service.submit_driver(session, user)
    return VerificationOut(**_view(updated, []))


@router.post(
    "/vehicles/{vehicle_id}/verification/submit",
    response_model=VehicleVerificationOut,
    summary="Submit a vehicle's documents",
)
async def submit_vehicle(
    session: DbSession, user: CurrentUser, vehicle_id: uuid.UUID
) -> VehicleVerificationOut:
    vehicle = await service.submit_vehicle(session, user, vehicle_id)
    return VehicleVerificationOut(
        vehicle_id=vehicle.id, plate_number=vehicle.plate_number, **_view(vehicle, [])
    )


# --------------------------------------------------------------------------- #
# what the admin decides
# --------------------------------------------------------------------------- #


class ReviewIn(BaseModel):
    approve: bool
    #: Required when rejecting. A rejection with no reason gives the driver
    #: nothing to act on, so they resubmit the same documents unchanged.
    reason: str | None = Field(default=None, max_length=500)


class PendingDocumentOut(BaseModel):
    kind: DocumentKind
    url: str
    content_type: str


class PendingItemOut(BaseModel):
    """One row of the admin queue: a driver or a truck awaiting a decision."""

    subject: str
    id: uuid.UUID
    label: str
    owner_name: str
    owner_phone: str
    submitted_at: datetime | None
    documents: list[PendingDocumentOut]


_PENDING_SQL = """
    SELECT 'DRIVER' AS subject, u.id, u.full_name AS label,
           u.full_name AS owner_name, u.phone AS owner_phone,
           u.submitted_at, u.id AS owner_id, NULL::uuid AS vehicle_id
      FROM users u
     WHERE u.verification_status = 'PENDING'
    UNION ALL
    SELECT 'VEHICLE', v.id, v.plate_number,
           u.full_name, u.phone, v.submitted_at, u.id, v.id
      FROM vehicles v
      JOIN users u ON u.id = v.carrier_id
     WHERE v.verification_status = 'PENDING'
     ORDER BY submitted_at NULLS LAST
     LIMIT :limit
"""


@router.get(
    "/admin/verifications",
    response_model=list[PendingItemOut],
    summary="Everything awaiting a decision",
)
async def pending_queue(
    session: DbSession,
    _: AdminUser,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[PendingItemOut]:
    """The review queue, oldest submission first.

    Drivers and vehicles come back in one list because the admin works through
    one queue, not two — and the person who has been waiting longest should be
    at the top regardless of which kind of thing they submitted.
    """
    from app.models.document import Document

    rows = (await session.execute(text(_PENDING_SQL), {"limit": limit})).mappings().all()

    items: list[PendingItemOut] = []
    for row in rows:
        if row["vehicle_id"] is not None:
            query = select(Document).where(Document.vehicle_id == row["vehicle_id"])
        else:
            query = select(Document).where(
                Document.owner_id == row["owner_id"], Document.vehicle_id.is_(None)
            )
        documents = (await session.execute(query)).scalars().all()

        items.append(
            PendingItemOut(
                subject=row["subject"],
                id=row["id"],
                label=row["label"],
                owner_name=row["owner_name"],
                owner_phone=row["owner_phone"],
                submitted_at=row["submitted_at"],
                documents=[
                    PendingDocumentOut(
                        kind=d.kind, url=d.url, content_type=d.content_type
                    )
                    for d in documents
                ],
            )
        )
    return items


@router.post(
    "/admin/verifications/drivers/{user_id}",
    response_model=VerificationOut,
    summary="Approve or reject a driver",
)
async def review_driver(
    session: DbSession, admin: AdminUser, user_id: uuid.UUID, body: ReviewIn
) -> VerificationOut:
    updated = await service.review_driver(
        session, admin, user_id, approve=body.approve, reason=body.reason
    )
    return VerificationOut(**_view(updated, []))


@router.post(
    "/admin/verifications/vehicles/{vehicle_id}",
    response_model=VehicleVerificationOut,
    summary="Approve or reject a vehicle",
)
async def review_vehicle(
    session: DbSession, admin: AdminUser, vehicle_id: uuid.UUID, body: ReviewIn
) -> VehicleVerificationOut:
    vehicle = await service.review_vehicle(
        session, admin, vehicle_id, approve=body.approve, reason=body.reason
    )
    return VehicleVerificationOut(
        vehicle_id=vehicle.id, plate_number=vehicle.plate_number, **_view(vehicle, [])
    )
