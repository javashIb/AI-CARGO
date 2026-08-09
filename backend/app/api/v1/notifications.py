"""Push registration and the in-app notification inbox.

Notifications are written to the database by whatever caused them (see
`services/verification.py`) and pushed as a side effect. Persisting them is the
point: push is unreliable, and a driver whose phone was off when their approval
came through must still find out.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession
from app.errors import NotFoundError
from app.models.enums import DevicePlatform, NotificationKind
from app.models.notification import DeviceToken, Notification

router = APIRouter(tags=["notifications"])


class DeviceTokenIn(BaseModel):
    token: str = Field(min_length=8, max_length=4096)
    platform: DevicePlatform
    locale: str = Field(default="uz", min_length=2, max_length=2)


@router.post(
    "/devices",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Register this device for push",
)
async def register_device(
    payload: DeviceTokenIn, session: DbSession, user: CurrentUser
) -> None:
    """Attach an FCM token to the caller.

    Upserts on the token rather than on (user, platform): one person may run the
    app on a phone and a tablet, and the same handset may be handed to a
    colleague — in which case the token must move to the new account, not
    duplicate and send that colleague's notifications to the wrong person.
    """
    existing = (
        await session.execute(
            select(DeviceToken).where(DeviceToken.token == payload.token)
        )
    ).scalar_one_or_none()

    if existing is None:
        session.add(
            DeviceToken(
                user_id=user.id,
                token=payload.token,
                platform=payload.platform,
                locale=payload.locale,
            )
        )
    else:
        existing.user_id = user.id
        existing.platform = payload.platform
        existing.locale = payload.locale
        existing.last_seen_at = func.now()

    await session.commit()


@router.delete(
    "/devices/{token}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    summary="Unregister a device",
)
async def unregister_device(
    token: str, session: DbSession, user: CurrentUser
) -> None:
    """Drop a token on sign-out, so the next person to use the handset does not
    receive the previous user's notifications."""
    row = (
        await session.execute(
            select(DeviceToken).where(
                DeviceToken.token == token, DeviceToken.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if row is not None:
        await session.delete(row)
        await session.commit()


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: NotificationKind
    title: str
    body: str
    #: Deep-link target, e.g. {"screen": "load", "id": "..."}. The app routes on
    #: this rather than parsing the human-readable text.
    payload: dict[str, Any]
    read_at: datetime | None
    created_at: datetime


@router.get(
    "/notifications", response_model=dict, summary="The caller's notification inbox"
)
async def list_notifications(
    session: DbSession,
    user: CurrentUser,
    unread_only: Annotated[bool, Query()] = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> dict[str, Any]:
    """Newest first, with the unread count the app badges its tab with."""
    query = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.read_at.is_(None))

    rows = (
        await session.execute(query.order_by(Notification.created_at.desc()).limit(limit))
    ).scalars().all()

    unread = (
        await session.execute(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        )
    ).scalar_one()

    return {
        "items": [NotificationOut.model_validate(row) for row in rows],
        "count": len(rows),
        "unread_count": unread,
    }


@router.post(
    "/notifications/{notification_id}/read",
    response_model=NotificationOut,
    summary="Mark one notification read",
)
async def mark_read(
    notification_id: uuid.UUID, session: DbSession, user: CurrentUser
) -> NotificationOut:
    row = (
        await session.execute(
            select(Notification).where(
                Notification.id == notification_id, Notification.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if row is None:
        raise NotFoundError("Bildirishnoma topilmadi", code="NOTIFICATION_NOT_FOUND")

    # Idempotent: re-reading must not move the timestamp, or "when did I first
    # see this" becomes unanswerable.
    if row.read_at is None:
        row.read_at = datetime.now(tz=row.created_at.tzinfo)
        await session.commit()
        await session.refresh(row)
    return NotificationOut.model_validate(row)


@router.post(
    "/notifications/read-all", response_model=dict, summary="Mark everything read"
)
async def mark_all_read(session: DbSession, user: CurrentUser) -> dict[str, int]:
    result = await session.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=func.now())
    )
    await session.commit()
    # `rowcount` is present on the cursor result but absent from the typed
    # Result protocol, so it is read defensively rather than cast.
    return {"marked": int(getattr(result, "rowcount", 0) or 0)}
