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
    #: Brokers cargo on behalf of others: sees the whole market, owns no trucks
    #: and posts no loads of their own. Deliberately not ADMIN — ADMIN bypasses
    #: every ownership check in the API.
    LOGISTICIAN = "LOGISTICIAN"


class VehicleType(str, enum.Enum):
    TENT = "TENT"
    REEFER = "REEFER"
    FLATBED = "FLATBED"
    TANKER = "TANKER"
    CONTAINER = "CONTAINER"
    DUMP = "DUMP"
    BOX = "BOX"
    LOWBOY = "LOWBOY"
    # Body types the Uzbek market advertises that CLAUDE.md §5 omits.
    ISOTHERMAL = "ISOTHERMAL"
    VAN = "VAN"
    PLATFORM = "PLATFORM"
    OTHER = "OTHER"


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


class VerificationStatus(str, enum.Enum):
    """Where a driver or truck sits in the approval queue.

    DRAFT is the state before anything is submitted, which matters: it is what
    lets the app show "3 of 4 documents uploaded" instead of a rejection.
    """

    DRAFT = "DRAFT"
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUSPENDED = "SUSPENDED"


class DocumentKind(str, enum.Enum):
    VEHICLE_PHOTO = "VEHICLE_PHOTO"
    TECH_PASSPORT_FRONT = "TECH_PASSPORT_FRONT"
    TECH_PASSPORT_BACK = "TECH_PASSPORT_BACK"
    DRIVER_LICENSE = "DRIVER_LICENSE"
    OTHER = "OTHER"


class OfferStatus(str, enum.Enum):
    """Lifecycle of a truck-availability listing."""

    ACTIVE = "ACTIVE"
    BOOKED = "BOOKED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class PaymentType(str, enum.Enum):
    """How the shipper intends to pay.

    Not a payments feature — payments are on the CLAUDE.md §1 cut list. This is
    a filter: cash on delivery and a transfer thirty days later are very
    different jobs to a driver financing their own fuel.
    """

    CASH = "CASH"
    BANK_TRANSFER = "BANK_TRANSFER"
    CARD = "CARD"
    DEFERRED = "DEFERRED"


class CurrencyCode(str, enum.Enum):
    UZS = "UZS"
    USD = "USD"


class OtpChannel(str, enum.Enum):
    """How a one-time code reached its recipient."""

    #: Telegram Gateway's Verification Codes service.
    TELEGRAM = "TELEGRAM"
    #: DEMO_MODE: fixed code, returned in the response body.
    DEMO = "DEMO"
    #: No delivery configured — the code was written to the log instead.
    LOG = "LOG"


class DevicePlatform(str, enum.Enum):
    ANDROID = "ANDROID"
    IOS = "IOS"
    WEB = "WEB"


class NotificationKind(str, enum.Enum):
    VERIFICATION_APPROVED = "VERIFICATION_APPROVED"
    VERIFICATION_REJECTED = "VERIFICATION_REJECTED"
    NEW_MATCH = "NEW_MATCH"
    NEW_BID = "NEW_BID"
    BID_ACCEPTED = "BID_ACCEPTED"
    TRIP_STATUS = "TRIP_STATUS"
    SYSTEM = "SYSTEM"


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
