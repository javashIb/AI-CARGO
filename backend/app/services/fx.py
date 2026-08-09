"""Currency conversion into UZS.

Every sum in this database is stored in UZS, because the matching engine and the
analytics compare amounts against each other and the moment two rows hold
different units those comparisons are quietly wrong. A price entered in dollars
is converted here, once, at write time — and the rate that was used is stored
next to it so the original figure can always be shown back exactly.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import AppError
from app.models.enums import CurrencyCode


async def rate_for(session: AsyncSession, currency: CurrencyCode) -> Decimal:
    """The stored rate into UZS.

    A missing rate is an error rather than a default of 1: silently treating
    $1,000 as 1,000 so'm would under-price a load by four orders of magnitude.
    """
    if currency == CurrencyCode.UZS:
        return Decimal(1)

    rate = (
        await session.execute(
            text("SELECT rate_to_uzs FROM fx_rates WHERE code = CAST(:c AS currency_code)"),
            {"c": currency.value},
        )
    ).scalar()

    if rate is None:
        raise AppError(
            f"{currency.value} uchun kurs sozlanmagan",
            code="FX_RATE_MISSING",
            status_code=503,
        )
    return Decimal(rate)


async def to_uzs(
    session: AsyncSession, amount: float | int | None, currency: CurrencyCode
) -> tuple[int | None, Decimal]:
    """Convert `amount` to whole so'm, returning it with the rate applied.

    Both halves are returned because both are stored: the sum drives every
    comparison, the rate lets the original entry be rendered back without a
    second copy of the number that could drift.
    """
    rate = await rate_for(session, currency)
    if amount is None:
        return None, rate
    return int(round(Decimal(str(amount)) * rate)), rate


async def all_rates(session: AsyncSession) -> dict[str, float]:
    """Every configured rate, for the client's currency picker."""
    rows = (
        await session.execute(text("SELECT code::text, rate_to_uzs FROM fx_rates"))
    ).all()
    return {code: float(rate) for code, rate in rows}
