"""Importing this package registers every table on Base.metadata.

Alembic's env.py relies on that, so every new model file must be re-exported here.
"""

from __future__ import annotations

from app.models.base import Base, CreatedAtMixin, TimestampMixin, UUIDMixin
from app.models.cargo import CargoLoad
from app.models.document import Document
from app.models.enums import (
    BidStatus,
    CargoType,
    CurrencyCode,
    DevicePlatform,
    DocumentKind,
    ListingStatus,
    LoadStatus,
    MatchStatus,
    NotificationKind,
    OfferStatus,
    OtpChannel,
    PaymentType,
    TripStatus,
    UserRole,
    VehicleStatus,
    VehicleType,
    VerificationStatus,
)
from app.models.listing import FxRate, VehicleListing
from app.models.matching import Bid, Match
from app.models.notification import DeviceToken, Notification
from app.models.trade import TradeListing, TradeMatch, TradeRequest
from app.models.trip import Rating, Trip, TripEvent
from app.models.user import OtpCode, User
from app.models.vehicle import Vehicle, VehiclePosition

__all__ = [
    # base
    "Base",
    "UUIDMixin",
    "TimestampMixin",
    "CreatedAtMixin",
    # enums
    "UserRole",
    "VehicleType",
    "VehicleStatus",
    "CargoType",
    "LoadStatus",
    "MatchStatus",
    "BidStatus",
    "TripStatus",
    "ListingStatus",
    "VerificationStatus",
    "DocumentKind",
    "OfferStatus",
    "CurrencyCode",
    "DevicePlatform",
    "NotificationKind",
    "OtpChannel",
    "PaymentType",
    # identity
    "User",
    "OtpCode",
    # supply
    "Vehicle",
    "VehiclePosition",
    # demand
    "CargoLoad",
    # ai output
    "Match",
    "Bid",
    # execution
    "Trip",
    "TripEvent",
    "Rating",
    # commerce
    "TradeListing",
    "TradeRequest",
    "TradeMatch",
    # mobile: verification, supply listings, push
    "Document",
    "VehicleListing",
    "FxRate",
    "DeviceToken",
    "Notification",
]
