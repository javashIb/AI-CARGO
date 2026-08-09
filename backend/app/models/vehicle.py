"""Supply side: trucks and their position history."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from geoalchemy2 import Geography
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import VehicleStatus, VehicleType, VerificationStatus, pg_enum

if TYPE_CHECKING:
    from app.models.user import User


class Vehicle(UUIDMixin, CreatedAtMixin, Base):
    """A truck. `home_base` is what makes backhaul detection possible."""

    __tablename__ = "vehicles"

    carrier_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    plate_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    #: Legacy combined field from CLAUDE.md §5, still rendered by the web app.
    #: New writes should populate `make` and `model`; use `display_name`.
    make_model: Mapped[str | None] = mapped_column(String(120))
    make: Mapped[str | None] = mapped_column(String(60))
    model: Mapped[str | None] = mapped_column(String(60))
    production_year: Mapped[int | None] = mapped_column(SmallInteger)
    has_trailer: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    trailer_type: Mapped[str | None] = mapped_column(String(60))
    photo_url: Mapped[str | None] = mapped_column(Text)
    v_type: Mapped[VehicleType] = mapped_column(
        pg_enum(VehicleType, "vehicle_type"), nullable=False
    )

    capacity_kg: Mapped[int] = mapped_column(Integer, nullable=False)
    volume_m3: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    length_m: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    width_m: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    height_m: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))

    has_adr: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    adr_classes: Mapped[list[str] | None] = mapped_column(
        ARRAY(Text), server_default=text("'{}'")
    )
    has_gps: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("TRUE")
    )
    has_tail_lift: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    temp_min_c: Mapped[int | None] = mapped_column(SmallInteger)
    temp_max_c: Mapped[int | None] = mapped_column(SmallInteger)

    status: Mapped[VehicleStatus] = mapped_column(
        pg_enum(VehicleStatus, "vehicle_status"),
        nullable=False,
        server_default=text("'AVAILABLE'"),
    )

    current_location: Mapped[Any | None] = mapped_column(
        Geography(geometry_type="POINT", srid=4326)
    )
    location_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    home_base: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )

    available_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    cost_per_km_uzs: Mapped[int] = mapped_column(
        BigInteger, nullable=False, server_default=text("3200")
    )
    fuel_l_per_100km: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False, server_default=text("32.0")
    )

    #: A truck is vetted separately from its owner: an approved driver who buys
    #: a second truck must get that truck's papers checked too.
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

    carrier: Mapped[User] = relationship(
        back_populates="vehicles", lazy="raise", foreign_keys=[carrier_id]
    )
    positions: Mapped[list[VehiclePosition]] = relationship(
        back_populates="vehicle", lazy="raise", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("capacity_kg > 0", name="vehicles_capacity_kg_check"),
        CheckConstraint("volume_m3 > 0", name="vehicles_volume_m3_check"),
        Index("idx_veh_loc", "current_location", postgresql_using="gist"),
        Index("idx_veh_home", "home_base", postgresql_using="gist"),
        Index("idx_veh_avail", "status", "v_type", "capacity_kg"),
    )

    @property
    def display_name(self) -> str | None:
        """Human label for the truck, preferring the structured columns."""
        parts = [p for p in (self.make, self.model) if p]
        return " ".join(parts) if parts else self.make_model

    def __repr__(self) -> str:
        return f"<Vehicle {self.plate_number} {self.v_type} {self.status}>"


class VehiclePosition(Base):
    """Append-only GPS breadcrumb trail. Feeds the live map."""

    __tablename__ = "vehicle_positions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("vehicles.id", ondelete="CASCADE"),
        nullable=False,
    )
    location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    speed_kmh: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    heading: Mapped[int | None] = mapped_column(SmallInteger)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    vehicle: Mapped[Vehicle] = relationship(back_populates="positions", lazy="raise")

    __table_args__ = (Index("idx_vpos", "vehicle_id", text("recorded_at DESC")),)

    def __repr__(self) -> str:
        return f"<VehiclePosition vehicle={self.vehicle_id} at={self.recorded_at}>"
