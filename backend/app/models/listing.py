"""Truck availability listings — the supply-side mirror of `cargo_loads`.

A shipper posts "I have cargo going Tashkent → Bukhara". A driver posts "I have
a free truck in Bukhara on Thursday". Until now the platform only modelled the
first; matching worked because the seed pre-populated vehicle positions. A real
driver needs to advertise a return leg, which is precisely the deadhead the
product exists to eliminate.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from geoalchemy2 import Geography
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import CurrencyCode, OfferStatus, pg_enum


class VehicleListing(UUIDMixin, CreatedAtMixin, Base):
    """A driver advertising spare capacity over a window of time."""

    __tablename__ = "vehicle_listings"

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    origin_location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    origin_city: Mapped[str] = mapped_column(String(80), nullable=False)
    #: Optional: a driver who is flexible about where they go leaves it empty,
    #: which is a weaker but still useful signal than no listing at all.
    dest_location: Mapped[Any | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )
    dest_city: Mapped[str | None] = mapped_column(String(80))

    available_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    available_until: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    free_capacity_kg: Mapped[int] = mapped_column(Integer, nullable=False)
    free_volume_m3: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)

    price_per_km_uzs: Mapped[int | None] = mapped_column(BigInteger)
    #: What the driver typed. The *_uzs column above stays canonical — see the
    #: note at the top of migration 0002.
    currency: Mapped[CurrencyCode] = mapped_column(
        pg_enum(CurrencyCode, "currency_code"),
        nullable=False,
        server_default=text("'UZS'"),
    )
    fx_rate_to_uzs: Mapped[Decimal] = mapped_column(
        Numeric(14, 4), nullable=False, server_default=text("1")
    )

    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[OfferStatus] = mapped_column(
        pg_enum(OfferStatus, "offer_status"),
        nullable=False,
        server_default=text("'ACTIVE'"),
    )

    __table_args__ = (
        CheckConstraint("free_capacity_kg > 0", name="vehicle_listings_capacity_check"),
        CheckConstraint("free_volume_m3 > 0", name="vehicle_listings_volume_check"),
        CheckConstraint("fx_rate_to_uzs > 0", name="vehicle_listings_fx_check"),
        CheckConstraint(
            "available_until >= available_from", name="vehicle_listings_window_check"
        ),
        Index("idx_vlist_origin", "origin_location", postgresql_using="gist"),
        Index("idx_vlist_dest", "dest_location", postgresql_using="gist"),
        Index("idx_vlist_active", "status", "available_from"),
    )

    def __repr__(self) -> str:
        return f"<VehicleListing {self.origin_city}→{self.dest_city or 'any'}>"


class FxRate(Base):
    """Conversion rate into UZS, one row per supported currency.

    Present so a USD-denominated post can never be written without a rate: the
    amount stored in UZS and the amount shown to the user are the same number
    seen through this rate, and a missing rate would make them diverge.
    """

    __tablename__ = "fx_rates"

    code: Mapped[CurrencyCode] = mapped_column(
        pg_enum(CurrencyCode, "currency_code"), primary_key=True
    )
    rate_to_uzs: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )

    __table_args__ = (CheckConstraint("rate_to_uzs > 0", name="fx_rates_rate_check"),)

    def __repr__(self) -> str:
        return f"<FxRate {self.code}={self.rate_to_uzs}>"
