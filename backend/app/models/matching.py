"""The AI output: scored matches and the bids they generate."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import BidStatus, CurrencyCode, MatchStatus, pg_enum


class Match(UUIDMixin, CreatedAtMixin, Base):
    """One scored (load, vehicle) pair.

    `score_breakdown` and `explanation` are not decoration — they are the
    product. A match that cannot explain itself is a bug (CLAUDE.md §6).
    """

    __tablename__ = "matches"

    load_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("cargo_loads.id", ondelete="CASCADE"),
        nullable=False,
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    rank: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    total_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)

    # {component: {raw, norm, weight, contribution}}
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    # Reason keys the frontend renders as chips, e.g. BACKHAUL_ELIMINATES_240KM.
    explanation: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, server_default=text("'{}'")
    )

    deadhead_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    total_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    is_backhaul: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    empty_km_saved: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, server_default=text("0")
    )
    suggested_price_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)

    eta_pickup: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    eta_delivery: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    status: Mapped[MatchStatus] = mapped_column(
        pg_enum(MatchStatus, "match_status"),
        nullable=False,
        server_default=text("'SUGGESTED'"),
    )
    engine_version: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'v1'")
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now() + interval '2 hours'"),
    )

    __table_args__ = (
        UniqueConstraint("load_id", "vehicle_id", name="matches_load_id_vehicle_id_key"),
        Index("idx_match_load", "load_id", "rank"),
        Index("idx_match_carrier", "carrier_id", "status", text("created_at DESC")),
    )

    def __repr__(self) -> str:
        return f"<Match #{self.rank} score={self.total_score} backhaul={self.is_backhaul}>"


class Bid(UUIDMixin, CreatedAtMixin, Base):
    """A carrier's price offer. `parent_bid_id` forms the counter-offer chain."""

    __tablename__ = "bids"

    load_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("cargo_loads.id", ondelete="CASCADE"),
        nullable=False,
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("vehicles.id"), nullable=False
    )
    match_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("matches.id")
    )
    parent_bid_id: Mapped[uuid.UUID | None] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("bids.id")
    )

    amount_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    #: See CargoLoad.currency — the sum is canonical, this is what was typed.
    currency: Mapped[CurrencyCode] = mapped_column(
        pg_enum(CurrencyCode, "currency_code"),
        nullable=False,
        server_default=text("'UZS'"),
    )
    fx_rate_to_uzs: Mapped[Decimal] = mapped_column(
        Numeric(14, 4), nullable=False, server_default=text("1")
    )
    message: Mapped[str | None] = mapped_column(Text)
    status: Mapped[BidStatus] = mapped_column(
        pg_enum(BidStatus, "bid_status"),
        nullable=False,
        server_default=text("'PENDING'"),
    )

    parent_bid: Mapped[Bid | None] = relationship(
        remote_side="Bid.id", lazy="raise", back_populates="counters"
    )
    counters: Mapped[list[Bid]] = relationship(
        back_populates="parent_bid", lazy="raise"
    )

    __table_args__ = (
        CheckConstraint("amount_uzs > 0", name="bids_amount_uzs_check"),
        Index("idx_bid_load", "load_id", "status", "amount_uzs"),
    )

    def __repr__(self) -> str:
        return f"<Bid {self.amount_uzs} {self.status}>"
