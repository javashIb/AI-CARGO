"""Identity: users and one-time passcodes."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geography
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDMixin
from app.models.enums import OtpChannel, UserRole, VerificationStatus, pg_enum

if TYPE_CHECKING:
    from app.models.cargo import CargoLoad
    from app.models.trade import TradeListing, TradeRequest
    from app.models.vehicle import Vehicle


class User(UUIDMixin, TimestampMixin, Base):
    """A platform participant. Roles are an array — one account can both ship and haul."""

    __tablename__ = "users"

    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    company_name: Mapped[str | None] = mapped_column(String(160))
    tax_id: Mapped[str | None] = mapped_column(String(32))
    password_hash: Mapped[str | None] = mapped_column(Text)

    roles: Mapped[list[UserRole]] = mapped_column(
        ARRAY(pg_enum(UserRole, "user_role")),
        nullable=False,
        server_default=text("'{SHIPPER}'"),
    )
    locale: Mapped[str] = mapped_column(
        String(2), nullable=False, server_default=text("'uz'")
    )

    rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2), nullable=False, server_default=text("5.00")
    )
    rating_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    completed_trips: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )

    #: Boolean shadow of `verification_status`, kept because the web app reads it
    #: in several places. `services/verification.py` writes both together; treat
    #: `verification_status` as authoritative.
    is_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("TRUE")
    )

    verification_status: Mapped[VerificationStatus] = mapped_column(
        pg_enum(VerificationStatus, "verification_status"),
        nullable=False,
        server_default=text("'DRAFT'"),
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    home_location: Mapped[Any | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )

    # `vehicles` is disambiguated explicitly: Vehicle now has two foreign keys
    # into users — the owning carrier and the admin who reviewed it — and
    # SQLAlchemy cannot guess which one this relationship means.
    vehicles: Mapped[list[Vehicle]] = relationship(
        back_populates="carrier",
        lazy="raise",
        cascade="all, delete-orphan",
        foreign_keys="Vehicle.carrier_id",
    )
    loads: Mapped[list[CargoLoad]] = relationship(
        back_populates="shipper", lazy="raise", cascade="all, delete-orphan"
    )
    trade_listings: Mapped[list[TradeListing]] = relationship(
        back_populates="seller", lazy="raise", cascade="all, delete-orphan"
    )
    trade_requests: Mapped[list[TradeRequest]] = relationship(
        back_populates="buyer", lazy="raise", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("idx_users_roles", "roles", postgresql_using="gin"),)

    def has_role(self, role: UserRole) -> bool:
        """Membership test — roles is an array, never compare it for equality."""
        return role in self.roles

    def __repr__(self) -> str:
        return f"<User {self.phone} {self.full_name!r}>"


class OtpCode(Base):
    """A hashed one-time passcode. The plaintext is never stored."""

    __tablename__ = "otp_codes"

    id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    attempts: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default=text("0")
    )

    #: How the code was delivered. The code is still generated and verified
    #: here — Telegram Gateway is transport only.
    channel: Mapped[OtpChannel] = mapped_column(
        pg_enum(OtpChannel, "otp_channel"),
        nullable=False,
        server_default=text("'LOG'"),
    )
    #: Telegram's handle for the delivery. Kept so a superseded code can be
    #: revoked rather than left live in someone's Telegram, and so "I never got
    #: the code" has something to look up.
    telegram_request_id: Mapped[str | None] = mapped_column(Text)
    delivery_status: Mapped[str | None] = mapped_column(String(32))
    delivery_error: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (Index("idx_otp_phone", "phone", text("expires_at DESC")),)

    def __repr__(self) -> str:
        return f"<OtpCode {self.phone} consumed={self.consumed}>"
