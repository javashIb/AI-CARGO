"""Execution: accepted matches in flight, their event log, and ratings."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geography
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import TripStatus, pg_enum

if TYPE_CHECKING:
    import uuid


class Trip(UUIDMixin, CreatedAtMixin, Base):
    """A load in execution. `empty_km_saved` is what the impact dashboard sums."""

    __tablename__ = "trips"

    load_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("cargo_loads.id"), unique=True, nullable=False
    )
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("vehicles.id"), nullable=False
    )
    carrier_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    shipper_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    agreed_price_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[TripStatus] = mapped_column(
        pg_enum(TripStatus, "trip_status"),
        nullable=False,
        server_default=text("'ASSIGNED'"),
    )

    planned_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    actual_km: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    empty_km_saved: Mapped[Decimal] = mapped_column(
        Numeric(8, 2), nullable=False, server_default=text("0")
    )
    co2_saved_kg: Mapped[Decimal] = mapped_column(
        Numeric(9, 2), nullable=False, server_default=text("0")
    )

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    events: Mapped[list[TripEvent]] = relationship(
        back_populates="trip", lazy="raise", cascade="all, delete-orphan"
    )
    ratings: Mapped[list[Rating]] = relationship(
        back_populates="trip", lazy="raise", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Trip {self.id} {self.status}>"


class TripEvent(Base):
    """Append-only status transition log with optional geotag and photo."""

    __tablename__ = "trip_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    trip_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[TripStatus] = mapped_column(
        pg_enum(TripStatus, "trip_status"), nullable=False
    )
    location: Mapped[Any | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )
    note: Mapped[str | None] = mapped_column(Text)
    photo_url: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    trip: Mapped[Trip] = relationship(back_populates="events", lazy="raise")

    __table_args__ = (Index("idx_tripev", "trip_id", text("created_at DESC")),)

    def __repr__(self) -> str:
        return f"<TripEvent {self.status} trip={self.trip_id}>"


class Rating(UUIDMixin, CreatedAtMixin, Base):
    """Post-trip reputation. Feeds the reliability scoring component."""

    __tablename__ = "ratings"

    trip_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("trips.id", ondelete="CASCADE"),
        nullable=False,
    )
    rater_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    ratee_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    score: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)

    trip: Mapped[Trip] = relationship(back_populates="ratings", lazy="raise")

    __table_args__ = (
        CheckConstraint("score BETWEEN 1 AND 5", name="ratings_score_check"),
        UniqueConstraint("trip_id", "rater_id", name="ratings_trip_id_rater_id_key"),
    )

    def __repr__(self) -> str:
        return f"<Rating {self.score}/5 trip={self.trip_id}>"
