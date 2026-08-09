"""Push delivery targets and the in-app notification inbox."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import DevicePlatform, NotificationKind, pg_enum


class DeviceToken(UUIDMixin, CreatedAtMixin, Base):
    """An FCM registration token for one installation of the app.

    Unique on the token, not on (user, platform): one person may run the app on
    a phone and a tablet, and the same handset may be handed to a colleague, in
    which case the token must move to the new account rather than duplicate.
    """

    __tablename__ = "device_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    platform: Mapped[DevicePlatform] = mapped_column(
        pg_enum(DevicePlatform, "device_platform"), nullable=False
    )
    #: Which language to send the push in — the server composes the message, so
    #: it needs to know before the app is ever opened.
    locale: Mapped[str] = mapped_column(
        String(2), nullable=False, server_default=text("'uz'")
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    __table_args__ = (Index("idx_devtok_user", "user_id"),)

    def __repr__(self) -> str:
        return f"<DeviceToken {self.platform} user={self.user_id}>"


class Notification(UUIDMixin, CreatedAtMixin, Base):
    """A message shown in the app's inbox, and usually pushed as well.

    Persisted rather than fire-and-forget because push is unreliable: a driver
    whose phone was off when their verification was approved must still find out.
    """

    __tablename__ = "notifications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[NotificationKind] = mapped_column(
        pg_enum(NotificationKind, "notification_kind"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    #: Deep-link target, e.g. {"screen": "load", "id": "..."}. The app routes on
    #: this rather than parsing the human-readable text.
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index("idx_notif_user", "user_id", text("created_at DESC")),
        Index(
            "idx_notif_unread",
            "user_id",
            postgresql_where=text("read_at IS NULL"),
        ),
    )

    def __repr__(self) -> str:
        return f"<Notification {self.kind} user={self.user_id}>"
