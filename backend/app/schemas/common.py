"""Shared DTO primitives."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class GeoPoint(BaseModel):
    """A WGS-84 coordinate as the API speaks it: {lat, lng}.

    PostGIS stores POINT(x=lng y=lat); keeping the wire format explicit stops
    the axis order being silently swapped somewhere in the stack.
    """

    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)

    def to_wkt(self) -> str:
        return f"POINT({self.lng} {self.lat})"

    @classmethod
    def from_row(cls, lat: Any, lng: Any) -> GeoPoint | None:
        if lat is None or lng is None:
            return None
        return cls(lat=float(lat), lng=float(lng))


class Page(BaseModel):
    """Cursor-paginated envelope (CLAUDE.md §7)."""

    items: list[Any]
    next_cursor: str | None = None
    count: int = 0
