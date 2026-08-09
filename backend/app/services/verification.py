"""Driver and vehicle verification.

The web build had a single `is_verified` boolean and nothing that could set it.
The mobile app needs the whole lifecycle: a driver uploads paperwork, submits
it, waits, and is told either that they are approved or exactly what was wrong.

Two things are verified separately. A *driver* is a person with a licence; a
*vehicle* is a truck with a technical passport. An approved driver who buys a
second truck must get that truck checked without re-proving who they are.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import ConflictError, ForbiddenError, NotFoundError
from app.models.document import Document
from app.models.enums import (
    DocumentKind,
    NotificationKind,
    UserRole,
    VerificationStatus,
)
from app.models.notification import Notification
from app.models.user import User
from app.models.vehicle import Vehicle

#: What a truck must have on file before anyone will look at it.
REQUIRED_VEHICLE_DOCUMENTS: frozenset[DocumentKind] = frozenset(
    {
        DocumentKind.VEHICLE_PHOTO,
        DocumentKind.TECH_PASSPORT_FRONT,
        DocumentKind.TECH_PASSPORT_BACK,
    }
)

#: What the person behind the wheel must have on file.
REQUIRED_DRIVER_DOCUMENTS: frozenset[DocumentKind] = frozenset(
    {DocumentKind.DRIVER_LICENSE}
)

#: States a fresh submission may be made from. APPROVED is absent on purpose —
#: resubmitting approved paperwork would silently drop a driver back into the
#: queue and off the road.
SUBMITTABLE: frozenset[VerificationStatus] = frozenset(
    {VerificationStatus.DRAFT, VerificationStatus.REJECTED}
)


async def missing_documents(
    session: AsyncSession, *, owner_id: uuid.UUID, vehicle_id: uuid.UUID | None
) -> list[DocumentKind]:
    """Which required slots are still empty.

    Returned rather than raised so the app can render "2 of 3 uploaded" while
    the driver is still working, instead of only finding out at submit time.
    """
    if vehicle_id is None:
        required = REQUIRED_DRIVER_DOCUMENTS
        query = select(Document.kind).where(
            Document.owner_id == owner_id, Document.vehicle_id.is_(None)
        )
    else:
        required = REQUIRED_VEHICLE_DOCUMENTS
        query = select(Document.kind).where(Document.vehicle_id == vehicle_id)

    present = set((await session.execute(query)).scalars().all())
    return sorted(required - present, key=lambda kind: kind.value)


async def _notify(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    kind: NotificationKind,
    title: str,
    body: str,
    payload: dict[str, str],
) -> None:
    """Record a notification. Push delivery is layered on top of these rows.

    Persisted rather than fired and forgotten: a driver whose phone was off when
    their approval came through must still find out.
    """
    session.add(
        Notification(
            user_id=user_id, kind=kind, title=title, body=body, payload=payload
        )
    )


async def submit_driver(session: AsyncSession, user: User) -> User:
    """Put a driver's own documents into the review queue."""
    if user.verification_status not in SUBMITTABLE:
        raise ConflictError(
            "Hujjatlaringiz allaqachon yuborilgan",
            code="ALREADY_SUBMITTED",
        )

    missing = await missing_documents(session, owner_id=user.id, vehicle_id=None)
    if missing:
        names = ", ".join(kind.value for kind in missing)
        raise ConflictError(
            f"Quyidagi hujjatlar yuklanmagan: {names}",
            code="DOCUMENTS_INCOMPLETE",
            field="documents",
        )

    user.verification_status = VerificationStatus.PENDING
    user.submitted_at = datetime.now(UTC)
    user.rejection_reason = None
    await session.commit()
    await session.refresh(user)
    return user


async def submit_vehicle(
    session: AsyncSession, user: User, vehicle_id: uuid.UUID
) -> Vehicle:
    """Put a truck's paperwork into the review queue."""
    vehicle = await _owned_vehicle(session, user, vehicle_id)

    if vehicle.verification_status not in SUBMITTABLE:
        raise ConflictError(
            "Bu transport allaqachon tekshiruvga yuborilgan",
            code="ALREADY_SUBMITTED",
        )

    missing = await missing_documents(
        session, owner_id=user.id, vehicle_id=vehicle_id
    )
    if missing:
        names = ", ".join(kind.value for kind in missing)
        raise ConflictError(
            f"Quyidagi hujjatlar yuklanmagan: {names}",
            code="DOCUMENTS_INCOMPLETE",
            field="documents",
        )

    vehicle.verification_status = VerificationStatus.PENDING
    vehicle.submitted_at = datetime.now(UTC)
    vehicle.rejection_reason = None
    await session.commit()
    await session.refresh(vehicle)
    return vehicle


async def review_driver(
    session: AsyncSession,
    admin: User,
    user_id: uuid.UUID,
    *,
    approve: bool,
    reason: str | None = None,
) -> User:
    """Approve or reject a driver, and tell them which."""
    _require_admin(admin)

    user = (
        await session.execute(select(User).where(User.id == user_id))
    ).scalar_one_or_none()
    if user is None:
        raise NotFoundError("Foydalanuvchi topilmadi", code="USER_NOT_FOUND")

    if not approve and not (reason or "").strip():
        # A rejection with no reason gives the driver nothing to act on, and
        # they will simply resubmit the same documents.
        raise ConflictError(
            "Rad etish sababini ko'rsating", code="REASON_REQUIRED", field="reason"
        )

    user.verification_status = (
        VerificationStatus.APPROVED if approve else VerificationStatus.REJECTED
    )
    # Keep the boolean shadow in step; the web app still reads it.
    user.is_verified = approve
    user.rejection_reason = None if approve else reason
    user.reviewed_at = datetime.now(UTC)
    user.reviewed_by = admin.id

    await _notify(
        session,
        user_id=user.id,
        kind=(
            NotificationKind.VERIFICATION_APPROVED
            if approve
            else NotificationKind.VERIFICATION_REJECTED
        ),
        title="Tasdiqlandi" if approve else "Rad etildi",
        body=(
            "Hujjatlaringiz tasdiqlandi. Endi buyurtmalarga ariza topshirishingiz mumkin."
            if approve
            else f"Hujjatlaringiz rad etildi: {reason}"
        ),
        payload={"screen": "verification"},
    )

    await session.commit()
    await session.refresh(user)
    return user


async def review_vehicle(
    session: AsyncSession,
    admin: User,
    vehicle_id: uuid.UUID,
    *,
    approve: bool,
    reason: str | None = None,
) -> Vehicle:
    """Approve or reject a truck, and tell its owner which."""
    _require_admin(admin)

    vehicle = (
        await session.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    ).scalar_one_or_none()
    if vehicle is None:
        raise NotFoundError("Transport topilmadi", code="VEHICLE_NOT_FOUND")

    if not approve and not (reason or "").strip():
        raise ConflictError(
            "Rad etish sababini ko'rsating", code="REASON_REQUIRED", field="reason"
        )

    vehicle.verification_status = (
        VerificationStatus.APPROVED if approve else VerificationStatus.REJECTED
    )
    vehicle.rejection_reason = None if approve else reason
    vehicle.reviewed_at = datetime.now(UTC)
    vehicle.reviewed_by = admin.id

    await _notify(
        session,
        user_id=vehicle.carrier_id,
        kind=(
            NotificationKind.VERIFICATION_APPROVED
            if approve
            else NotificationKind.VERIFICATION_REJECTED
        ),
        title=(
            f"{vehicle.plate_number} tasdiqlandi"
            if approve
            else f"{vehicle.plate_number} rad etildi"
        ),
        body=(
            "Transportingiz tasdiqlandi."
            if approve
            else f"Transportingiz rad etildi: {reason}"
        ),
        payload={"screen": "vehicle", "id": str(vehicle.id)},
    )

    await session.commit()
    await session.refresh(vehicle)
    return vehicle


def require_approved_driver(user: User) -> None:
    """Gate an action behind approval, with a message that says what to do next.

    Called before bidding and before publishing a truck listing. A driver whose
    documents nobody has looked at yet gets a different message from one whose
    documents were rejected — "wait" and "fix this" are not the same instruction.
    """
    status = user.verification_status
    if status == VerificationStatus.APPROVED:
        return

    message = {
        VerificationStatus.DRAFT: (
            "Avval hujjatlaringizni yuklab, tekshiruvga yuboring"
        ),
        VerificationStatus.PENDING: "Hujjatlaringiz tekshirilmoqda. Iltimos, kuting.",
        VerificationStatus.REJECTED: (
            f"Hujjatlaringiz rad etilgan: {user.rejection_reason or '—'}"
        ),
        VerificationStatus.SUSPENDED: "Hisobingiz vaqtincha to'xtatilgan",
    }[status]

    raise ForbiddenError(message, code="DRIVER_NOT_VERIFIED")


async def _owned_vehicle(
    session: AsyncSession, user: User, vehicle_id: uuid.UUID
) -> Vehicle:
    vehicle = (
        await session.execute(select(Vehicle).where(Vehicle.id == vehicle_id))
    ).scalar_one_or_none()
    if vehicle is None:
        raise NotFoundError("Transport topilmadi", code="VEHICLE_NOT_FOUND")
    if vehicle.carrier_id != user.id and UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Bu transport sizga tegishli emas", code="NOT_VEHICLE_OWNER")
    return vehicle


def _require_admin(user: User) -> None:
    if UserRole.ADMIN not in set(user.roles):
        raise ForbiddenError("Faqat administrator uchun", code="ADMIN_ONLY")
