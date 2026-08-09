"""Timestamps for the OpenAPI examples.

Examples in a schema are static text, so a date written by hand ages badly: the
Swagger page ends up telling a judge to pick up cargo last month, and "Try it
out" produces a load nobody will ever match. These are computed when the process
starts, so the documented request is always one a caller could actually send.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta


def in_hours(hours: float) -> str:
    """An ISO-8601 UTC timestamp `hours` from process start, to the minute."""
    moment = datetime.now(UTC) + timedelta(hours=hours)
    return moment.replace(minute=0, second=0, microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def in_days(days: float) -> str:
    """An ISO-8601 UTC timestamp `days` from process start."""
    return in_hours(days * 24)
