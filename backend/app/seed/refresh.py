"""Shift demo time windows forward so a stale database becomes usable again.

The seed writes everything relative to the moment it runs, which is correct —
and then calendar time passes. A database seeded ten days before a demo has
loads whose pickup window closed last week, and `candidate_vehicles()` filters
on exactly that: a truck available *now* cannot reach a pickup that was due in
the past. The market looks empty and the matching engine looks broken.

A full re-seed fixes it, but throws away anything created since. This moves the
windows instead, preserving every id, bid and trip. Run it before a demo:

    python -m app.seed.refresh

`python -m app.seed.seed` remains the way to get a pristine dataset.
"""

from __future__ import annotations

import asyncio
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal, dispose_engine

#: How far ahead the earliest open pickup should sit after a refresh. Not zero:
#: a load whose window opens this second is one the demo cannot show as
#: "upcoming", and a judge clicking through needs a few hours of headroom.
LEAD_HOURS = 6


STALENESS_SQL = """
SELECT EXTRACT(EPOCH FROM (now() + make_interval(hours => :lead)
                           - MIN(pickup_from)))/3600 AS shift_hours
  FROM cargo_loads
 WHERE status = 'OPEN'
"""

#: Every timestamp moves by the same offset, so the relationships the seed built
#: — pickup before delivery, trips inside their load's window, positions before
#: their trip ends — all survive intact.
SHIFT_SQL = """
UPDATE cargo_loads
   SET pickup_from  = pickup_from  + make_interval(hours => :h),
       pickup_until = pickup_until + make_interval(hours => :h),
       deliver_by   = deliver_by   + make_interval(hours => :h)
 WHERE status IN ('OPEN', 'MATCHED', 'IN_TRANSIT');

UPDATE vehicles
   SET available_from = LEAST(available_from + make_interval(hours => :h), now())
 WHERE status IN ('AVAILABLE', 'RETURNING_EMPTY');

UPDATE trade_listings
   SET available_from  = available_from  + make_interval(hours => :h),
       available_until = available_until + make_interval(hours => :h)
 WHERE status = 'ACTIVE';

UPDATE trade_requests
   SET needed_by = needed_by + make_interval(hours => :h)
 WHERE status = 'ACTIVE';

UPDATE vehicle_listings
   SET available_from  = available_from  + make_interval(hours => :h),
       available_until = available_until + make_interval(hours => :h)
 WHERE status = 'ACTIVE';
"""

VERIFY_SQL = """
SELECT count(*) FILTER (WHERE pickup_until <= now())  AS expired,
       count(*)                                       AS total,
       MIN(pickup_from)                                AS earliest
  FROM cargo_loads
 WHERE status = 'OPEN'
"""


async def refresh(session: AsyncSession) -> float:
    """Move every demo window forward. Returns the shift applied, in hours."""
    shift = (
        await session.execute(text(STALENESS_SQL), {"lead": LEAD_HOURS})
    ).scalar()

    if shift is None:
        raise SystemExit("no open loads — run `python -m app.seed.seed` first")

    shift_hours = float(shift)
    if shift_hours <= 0:
        # Already in the future. Moving anything now would only push the demo
        # data further out for no reason.
        return 0.0

    for statement in SHIFT_SQL.split(";"):
        if statement.strip():
            await session.execute(text(statement), {"h": shift_hours})
    await session.commit()
    return shift_hours


async def main() -> None:
    async with SessionLocal() as session:
        shift_hours = await refresh(session)
        row = (await session.execute(text(VERIFY_SQL))).mappings().one()

        if shift_hours == 0.0:
            print("  demo data is already current — nothing moved")
        else:
            print(f"  moved every demo window forward by {shift_hours:.1f} h")

        print(f"  open loads          {row['total']}")
        print(f"  expired windows     {row['expired']}")
        print(f"  earliest pickup     {row['earliest']}")

        if row["expired"]:
            print("\n  FAILED: open loads still have a closed pickup window")
            sys.exit(1)
        print("\n  OK: every open load is pickable in the future")

    await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
