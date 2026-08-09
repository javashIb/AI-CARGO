"""Guards against demo data that has quietly rotted.

The seed writes every timestamp relative to the moment it runs, and then
calendar time passes. Ten days later the pickup windows have closed, and
`candidate_vehicles()` filters on exactly that — a truck available now cannot
reach a pickup that was due last week. Nothing errors. The market is simply
empty, the matching engine returns nothing, and the failure looks like a bug in
the product rather than an old database.

That happened during development: three hard-filter tests failed and the first
suspicion fell on a schema change. These tests make the real cause say so.

Fix a failure with either:
    python -m app.seed.refresh   # move the windows, keep the data
    python -m app.seed.seed      # start over
"""

from __future__ import annotations

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.db

STALE_HINT = (
    "demo data has expired — run `python -m app.seed.refresh` "
    "(or `python -m app.seed.seed` for a clean dataset)"
)


class TestOpenLoads:
    async def test_no_open_load_has_a_closed_pickup_window(
        self, db_session: AsyncSession
    ) -> None:
        """The single condition that empties the marketplace."""
        expired = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM cargo_loads "
                    "WHERE status = 'OPEN' AND pickup_until <= now()"
                )
            )
        ).scalar_one()
        assert expired == 0, f"{expired} open loads with a closed window — {STALE_HINT}"

    async def test_no_open_load_is_past_its_delivery_deadline(
        self, db_session: AsyncSession
    ) -> None:
        overdue = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM cargo_loads "
                    "WHERE status = 'OPEN' AND deliver_by <= now()"
                )
            )
        ).scalar_one()
        assert overdue == 0, f"{overdue} open loads already overdue — {STALE_HINT}"

    async def test_the_market_holds_enough_future_work_to_demo(
        self, db_session: AsyncSession
    ) -> None:
        """A handful of loads is not a marketplace.

        CLAUDE.md §8 asks for 120 open loads; this only insists on enough for
        the screens to look populated, so trimming the seed does not fail here.
        """
        upcoming = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM cargo_loads "
                    "WHERE status = 'OPEN' AND pickup_from > now()"
                )
            )
        ).scalar_one()
        assert upcoming >= 40, f"only {upcoming} upcoming loads — {STALE_HINT}"

    async def test_time_windows_are_internally_coherent(
        self, db_session: AsyncSession
    ) -> None:
        """Pickup opens, then closes, then delivery is due — in that order.

        Checked because `refresh` shifts three columns and one skipped column
        would leave rows the database's own CHECK constraint would have refused.
        """
        broken = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM cargo_loads "
                    "WHERE pickup_until < pickup_from OR deliver_by < pickup_until"
                )
            )
        ).scalar_one()
        assert broken == 0, f"{broken} loads with an incoherent time window"


class TestSupply:
    async def test_vehicles_are_available_now_not_only_later(
        self, db_session: AsyncSession
    ) -> None:
        """`candidate_vehicles()` needs trucks whose availability has started."""
        ready = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM vehicles "
                    "WHERE status IN ('AVAILABLE','RETURNING_EMPTY') "
                    "AND available_from <= now()"
                )
            )
        ).scalar_one()
        assert ready >= 20, f"only {ready} trucks available right now — {STALE_HINT}"

    async def test_every_open_load_still_has_a_feasible_truck(
        self, db_session: AsyncSession
    ) -> None:
        """The end-to-end consequence, checked directly.

        The individual assertions above explain *why* a demo breaks; this one
        catches it however it breaks, including causes nobody thought of.
        """
        unmatchable = (
            await db_session.execute(
                text(
                    """
                    SELECT count(*) FROM cargo_loads l
                     WHERE l.status = 'OPEN'
                       AND NOT EXISTS (
                             SELECT 1 FROM candidate_vehicles(l.id, 600) LIMIT 1
                           )
                    """
                )
            )
        ).scalar_one()
        assert unmatchable == 0, (
            f"{unmatchable} open loads have no feasible vehicle at any radius — "
            f"{STALE_HINT}"
        )


class TestTradeLayer:
    async def test_active_listings_have_not_expired(
        self, db_session: AsyncSession
    ) -> None:
        expired = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM trade_listings "
                    "WHERE status = 'ACTIVE' AND available_until <= now()"
                )
            )
        ).scalar_one()
        assert expired == 0, f"{expired} active listings already expired — {STALE_HINT}"

    async def test_active_requests_are_still_wanted(
        self, db_session: AsyncSession
    ) -> None:
        expired = (
            await db_session.execute(
                text(
                    "SELECT count(*) FROM trade_requests "
                    "WHERE status = 'ACTIVE' AND needed_by <= now()"
                )
            )
        ).scalar_one()
        assert expired == 0, f"{expired} active requests already overdue — {STALE_HINT}"


class TestDemoScript:
    async def test_the_scripted_demo_load_exists_and_is_matchable(
        self, db_session: AsyncSession
    ) -> None:
        """CLAUDE.md §10 step 2: Tashkent → Bukhara is the load on stage.

        If this one is unmatchable the demo fails in front of judges, so it is
        asserted separately rather than trusted to the aggregate above.
        """
        count = (
            await db_session.execute(
                text(
                    """
                    SELECT count(*) FROM candidate_vehicles(
                      (SELECT id FROM cargo_loads
                        WHERE status = 'OPEN'
                          AND pickup_city = 'Tashkent'
                          AND dropoff_city = 'Bukhara'
                        LIMIT 1), 300)
                    """
                )
            )
        ).scalar()
        assert count is not None, f"no open Tashkent → Bukhara load — {STALE_HINT}"
        assert count > 5, f"demo load has only {count} candidates — {STALE_HINT}"
