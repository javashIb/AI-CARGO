"""Demand side: cargo loads posted by shippers."""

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
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.dialects.postgresql import UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, UUIDMixin
from app.models.enums import (
    CargoType,
    CurrencyCode,
    LoadStatus,
    PaymentType,
    VehicleType,
    pg_enum,
)

if TYPE_CHECKING:
    from app.models.user import User


class CargoLoad(UUIDMixin, CreatedAtMixin, Base):
    """A shipment awaiting a truck. `route_km` is cached at insert time."""

    __tablename__ = "cargo_loads"

    shipper_id: Mapped[uuid.UUID] = mapped_column(
        PgUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    c_type: Mapped[CargoType] = mapped_column(
        pg_enum(CargoType, "cargo_type"),
        nullable=False,
        server_default=text("'GENERAL'"),
    )

    weight_kg: Mapped[int] = mapped_column(Integer, nullable=False)
    volume_m3: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)

    # Empty array means "any vehicle type will do".
    allowed_v_types: Mapped[list[VehicleType]] = mapped_column(
        ARRAY(pg_enum(VehicleType, "vehicle_type")),
        nullable=False,
        server_default=text("'{}'"),
    )
    requires_adr: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )
    adr_class: Mapped[str | None] = mapped_column(String(8))
    temp_min_c: Mapped[int | None] = mapped_column(SmallInteger)
    temp_max_c: Mapped[int | None] = mapped_column(SmallInteger)

    pickup_location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    pickup_address: Mapped[str] = mapped_column(String(300), nullable=False)
    pickup_city: Mapped[str] = mapped_column(String(80), nullable=False)
    dropoff_location: Mapped[Any] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    dropoff_address: Mapped[str] = mapped_column(String(300), nullable=False)
    dropoff_city: Mapped[str] = mapped_column(String(80), nullable=False)
    route_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)

    pickup_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deliver_by: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    budget_min_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)
    budget_max_uzs: Mapped[int] = mapped_column(BigInteger, nullable=False)

    #: How the shipper intends to pay. A filter for drivers, not a payments
    #: feature — see PaymentType.
    payment_type: Mapped[PaymentType] = mapped_column(
        pg_enum(PaymentType, "payment_type"),
        nullable=False,
        server_default=text("'CASH'"),
    )

    #: The currency the shipper actually typed, and the rate in force when they
    #: did. The *_uzs columns above stay canonical so scoring and analytics never
    #: compare mismatched units; the display amount is derived by dividing.
    currency: Mapped[CurrencyCode] = mapped_column(
        pg_enum(CurrencyCode, "currency_code"),
        nullable=False,
        server_default=text("'UZS'"),
    )
    fx_rate_to_uzs: Mapped[Decimal] = mapped_column(
        Numeric(14, 4), nullable=False, server_default=text("1")
    )

    status: Mapped[LoadStatus] = mapped_column(
        pg_enum(LoadStatus, "load_status"),
        nullable=False,
        server_default=text("'OPEN'"),
    )

    shipper: Mapped[User] = relationship(back_populates="loads", lazy="raise")

    __table_args__ = (
        CheckConstraint("weight_kg > 0", name="cargo_loads_weight_kg_check"),
        CheckConstraint("volume_m3 > 0", name="cargo_loads_volume_m3_check"),
        CheckConstraint(
            "budget_max_uzs >= budget_min_uzs", name="cargo_loads_budget_max_uzs_check"
        ),
        CheckConstraint(
            "pickup_until >= pickup_from AND deliver_by >= pickup_until",
            name="cargo_loads_check",
        ),
        Index("idx_load_pickup", "pickup_location", postgresql_using="gist"),
        Index("idx_load_dropoff", "dropoff_location", postgresql_using="gist"),
        Index(
            "idx_load_open",
            "status",
            "pickup_from",
            postgresql_where=text("status = 'OPEN'"),
        ),
    )

    def __repr__(self) -> str:
        return f"<CargoLoad {self.pickup_city}->{self.dropoff_city} {self.weight_kg}kg>"
