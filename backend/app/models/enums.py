"""Python mirrors of the native Postgres enum types.

Member name and value are identical so the ORM, the JSON API, and the database
labels all agree. `create_type=False` everywhere — migration 0001 owns the
lifecycle of these types.
"""

from __future__ import annotations

import enum
from typing import Any

from sqlalchemy.dialects import postgresql


class UserRole(str, enum.Enum):
    SHIPPER = "SHIPPER"
    CARRIER = "CARRIER"
    BUYER = "BUYER"
    SELLER = "SELLER"
    ADMIN = "ADMIN"


class VehicleType(str, enum.Enum):
    TENT = "TENT"
    REEFER = "REEFER"
    FLATBED = "FLATBED"
    TANKER = "TANKER"
    CONTAINER = "CONTAINER"
    DUMP = "DUMP"
    BOX = "BOX"
    LOWBOY = "LOWBOY"


class VehicleStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    EN_ROUTE = "EN_ROUTE"
    RETURNING_EMPTY = "RETURNING_EMPTY"
    MAINTENANCE = "MAINTENANCE"
    OFFLINE = "OFFLINE"


class CargoType(str, enum.Enum):
    GENERAL = "GENERAL"
    PERISHABLE = "PERISHABLE"
    FRAGILE = "FRAGILE"
    HAZARDOUS = "HAZARDOUS"
    BULK = "BULK"
    LIQUID = "LIQUID"
    OVERSIZED = "OVERSIZED"
    LIVESTOCK = "LIVESTOCK"


class LoadStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    OPEN = "OPEN"
    MATCHED = "MATCHED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class MatchStatus(str, enum.Enum):
    SUGGESTED = "SUGGESTED"
    VIEWED = "VIEWED"
    BID_PLACED = "BID_PLACED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class BidStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"
    COUNTERED = "COUNTERED"


class TripStatus(str, enum.Enum):
    ASSIGNED = "ASSIGNED"
    AT_PICKUP = "AT_PICKUP"
    LOADED = "LOADED"
    IN_TRANSIT = "IN_TRANSIT"
    AT_DROPOFF = "AT_DROPOFF"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class ListingStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    RESERVED = "RESERVED"
    SOLD = "SOLD"
    EXPIRED = "EXPIRED"


def pg_enum(enum_cls: type[enum.Enum], name: str) -> postgresql.ENUM:
    """Bind a Python enum to its existing Postgres type, using values as labels."""
    return postgresql.ENUM(
        enum_cls,
        name=name,
        create_type=False,
        values_callable=_labels,
    )


def _labels(obj: Any) -> list[str]:
    return [member.value for member in obj]
