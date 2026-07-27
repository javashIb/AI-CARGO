"""Commerce layer: what separates YUKAI from an Uber-for-trucks clone.

A buyer states what they need and where; the platform returns a seller *and*
the truck to move it, priced as one landed cost.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geography
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import ListingStatus, MatchStatus, pg_enum

if TYPE_CHECKING:
    from app.models.user import User


class TradeListing(UUIDMixin, CreatedAtMixin, Base):
    """Goods a seller has available — cotton, fruit, cement, textile."""

    __tablename__ = "trade_listings"

    seller_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    unit_price_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)

    location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    city: Mapped[str] = mapped_column(String(80), nullable=False)

    available_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    available_until: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[ListingStatus] = mapped_column(
        pg_enum(ListingStatus, "listing_status"),
        nullable=False,
        server_default=text("'ACTIVE'"),
    )

    seller: Mapped[User] = relationship(back_populates="trade_listings", lazy="raise")

    __table_args__ = (
        Index("idx_listing_loc", "location", postgresql_using="gist"),
        Index("idx_listing_cat", "category", "status"),
    )

    def __repr__(self) -> str:
        return f"<TradeListing {self.category} {self.quantity}{self.unit} @{self.city}>"


class TradeRequest(UUIDMixin, CreatedAtMixin, Base):
    """What a buyer needs, and where they need it delivered."""

    __tablename__ = "trade_requests"

    buyer_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    max_unit_price_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)

    delivery_location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    delivery_city: Mapped[str] = mapped_column(String(80), nullable=False)
    needed_by: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[ListingStatus] = mapped_column(
        pg_enum(ListingStatus, "listing_status"),
        nullable=False,
        server_default=text("'ACTIVE'"),
    )

    buyer: Mapped[User] = relationship(back_populates="trade_requests", lazy="raise")

    __table_args__ = (
        Index("idx_req_loc", "delivery_location", postgresql_using="gist"),
    )

    def __repr__(self) -> str:
        return f"<TradeRequest {self.category} {self.quantity}{self.unit} -> {self.delivery_city}>"


class TradeMatch(UUIDMixin, CreatedAtMixin, Base):
    """The bundled quote: goods + transport, priced together.

    total_landed_uzs = goods_cost_uzs + logistics_cost_uzs. This single row is
    the slide judges remember.
    """

    __tablename__ = "trade_matches"

    listing_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("trade_listings.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("trade_requests.id", ondelete="CASCADE"),
        nullable=False,
    )

    score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    matched_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    goods_cost_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    logistics_cost_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    total_landed_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)

    suggested_vehicle_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("vehicles.id")
    )
    distance_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    status: Mapped[MatchStatus] = mapped_column(
        pg_enum(MatchStatus, "match_status"),
        nullable=False,
        server_default=text("'SUGGESTED'"),
    )

    __table_args__ = (
        UniqueConstraint(
            "listing_id", "request_id", name="trade_matches_listing_id_request_id_key"
        ),
    )

    def __repr__(self) -> str:
        return f"<TradeMatch landed={self.total_landed_uzs} score={self.score}>"
