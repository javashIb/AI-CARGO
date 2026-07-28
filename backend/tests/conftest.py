"""Test fixtures.

The engine splits cleanly into pure scoring maths and SQL hard-filtering, and
the tests follow that split. Pure tests always run. Database tests need a live
PostGIS and are skipped — loudly, never silently passed — when one is absent.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings
from app.matching.filters import Candidate, LoadContext
from app.seed.geo_uz import CITIES


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "db: requires a live PostGIS database")


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """A session inside a transaction that is always rolled back.

    Tests may insert freely; nothing survives. That is what lets the hard-filter
    tests create deliberately unmatchable vehicles against the real seeded data.

    Each test gets its own engine with NullPool rather than sharing
    `app.db.engine`. pytest-asyncio gives every test function a fresh event
    loop, and a pooled connection opened on a previous loop raises
    "Event loop is closed" when the next test tries to reuse it.
    """
    engine = create_async_engine(settings.database_url, poolclass=NullPool)

    try:
        connection = await engine.connect()
    except Exception:
        await engine.dispose()
        pytest.skip("no database reachable — start it with `make up` to run DB tests")

    transaction = await connection.begin()
    factory = async_sessionmaker(bind=connection, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        await session.close()
        await transaction.rollback()
        await connection.close()
        await engine.dispose()


# --------------------------------------------------------------------------- #
# builders for pure scoring tests
# --------------------------------------------------------------------------- #

NOW = datetime(2026, 7, 28, 6, 0, tzinfo=UTC)


def make_load(
    *,
    pickup: tuple[float, float] = CITIES["Tashkent"],
    dropoff: tuple[float, float] = CITIES["Bukhara"],
    weight_kg: int = 18_000,
    volume_m3: float = 72.0,
    route_km: float = 580.0,
    budget_min_uzs: int = 1_900_000,
    budget_max_uzs: int = 2_400_000,
    c_type: str = "BULK",
    pickup_from: datetime | None = None,
    pickup_until: datetime | None = None,
) -> LoadContext:
    """A Tashkent -> Bukhara cotton load, the demo's reference shipment."""
    pickup_from = pickup_from or NOW + timedelta(hours=8)
    pickup_until = pickup_until or NOW + timedelta(hours=32)
    return LoadContext(
        load_id=uuid.uuid4(),
        shipper_id=uuid.uuid4(),
        title="Paxta tolasi — 18 tonna",
        c_type=c_type,
        weight_kg=weight_kg,
        volume_m3=volume_m3,
        route_km=route_km,
        pickup=pickup,
        dropoff=dropoff,
        pickup_city="Tashkent",
        dropoff_city="Bukhara",
        pickup_from=pickup_from,
        pickup_until=pickup_until,
        deliver_by=pickup_until + timedelta(hours=24),
        budget_min_uzs=budget_min_uzs,
        budget_max_uzs=budget_max_uzs,
        status="OPEN",
    )


def make_candidate(
    *,
    deadhead_km: float = 40.0,
    capacity_kg: int = 24_000,
    volume_m3: float = 86.0,
    cost_per_km_uzs: int = 3_200,
    carrier_rating: float = 4.6,
    carrier_completed_trips: int = 40,
    status: str = "AVAILABLE",
    home_base: tuple[float, float] = CITIES["Tashkent"],
    current_location: tuple[float, float] = CITIES["Tashkent"],
    available_from: datetime | None = None,
    plate_number: str = "01 A 123 BC",
) -> Candidate:
    return Candidate(
        vehicle_id=uuid.uuid4(),
        carrier_id=uuid.uuid4(),
        deadhead_km=deadhead_km,
        capacity_kg=capacity_kg,
        volume_m3=volume_m3,
        cost_per_km_uzs=cost_per_km_uzs,
        carrier_rating=carrier_rating,
        carrier_completed_trips=carrier_completed_trips,
        status=status,
        home_base=home_base,
        current_location=current_location,
        plate_number=plate_number,
        v_type="TENT",
        make_model="MAN TGX 18.440",
        carrier_name="Sardor Yo'ldoshev",
        carrier_company="Karvon Logistics MChJ",
        fuel_l_per_100km=32.0,
        available_from=available_from or NOW,
    )
