"""Real Uzbek freight geography (CLAUDE.md §8).

Coordinates are genuine city centres; the corridors are the actual intercity
freight lanes. The demo's credibility rests on these being real — a judge from
Tashkent will notice if Bukhara is in the wrong place.

Distance helpers are re-exported from `app.matching.geo` so the seed and the
matching engine can never drift onto two different definitions of a kilometre.
"""

from __future__ import annotations

import random

from app.matching.geo import (
    Coord,
    bearing_deg,
    destination_point,
    haversine_km,
    interpolate_point,
    road_km,
)

__all__ = [
    "CITIES",
    "CORRIDORS",
    "Coord",
    "haversine_km",
    "road_km",
    "jitter",
    "point_along_corridor",
    "corridor_pairs",
    "nearest_city",
    "bearing_deg",
    "interpolate_point",
]

#: (latitude, longitude) of each city centre.
CITIES: dict[str, Coord] = {
    "Tashkent": (41.2995, 69.2401),
    "Samarkand": (39.6270, 66.9750),
    "Bukhara": (39.7747, 64.4286),
    "Namangan": (40.9983, 71.6726),
    "Andijan": (40.7821, 72.3442),
    "Nukus": (42.4531, 59.6103),
    "Fergana": (40.3842, 71.7843),
    "Qarshi": (38.8606, 65.7847),
    "Termez": (37.2242, 67.2783),
    "Urgench": (41.5500, 60.6333),
    "Navoiy": (40.0844, 65.3792),
    "Jizzakh": (40.1158, 67.8422),
    "Guliston": (40.4897, 68.7842),
    "Khiva": (41.3775, 60.3639),
}

#: Major freight corridors, as (origin, destination) city pairs.
CORRIDORS: list[tuple[str, str]] = [
    ("Tashkent", "Samarkand"),
    ("Samarkand", "Bukhara"),
    ("Bukhara", "Urgench"),
    ("Urgench", "Nukus"),
    ("Tashkent", "Andijan"),
    ("Tashkent", "Qarshi"),
    ("Qarshi", "Termez"),
]

#: Tashkent is the gravity centre of Uzbek freight; weight it accordingly when
#: choosing endpoints so the seeded market looks like the real one.
CITY_WEIGHTS: dict[str, float] = {
    "Tashkent": 5.0,
    "Samarkand": 2.5,
    "Bukhara": 2.0,
    "Namangan": 1.5,
    "Andijan": 1.5,
    "Fergana": 1.4,
    "Qarshi": 1.2,
    "Navoiy": 1.2,
    "Jizzakh": 1.0,
    "Guliston": 0.9,
    "Urgench": 0.9,
    "Termez": 0.8,
    "Nukus": 0.7,
    "Khiva": 0.6,
}

#: Plausible street names per city, for human-looking pickup/dropoff addresses.
STREETS: tuple[str, ...] = (
    "Amir Temur ko'chasi",
    "Mustaqillik shoh ko'chasi",
    "Navoiy ko'chasi",
    "Bobur ko'chasi",
    "Chilonzor ko'chasi",
    "Yunusobod ko'chasi",
    "Sanoat ko'chasi",
    "Temiryo'l ko'chasi",
    "Tinchlik ko'chasi",
    "Do'stlik ko'chasi",
    "Bunyodkor shoh ko'chasi",
    "Farg'ona yo'li",
)


def jitter(point: Coord, radius_km: float, rng: random.Random) -> Coord:
    """Scatter a point uniformly within `radius_km` of `point`.

    Warehouses sit around a city, not on its centroid. Uses sqrt on the radius
    so points are spread evenly over the disc rather than clumped in the middle.
    """
    if radius_km <= 0:
        return point
    distance = radius_km * (rng.random() ** 0.5)
    bearing = rng.uniform(0.0, 360.0)
    return destination_point(point, bearing, distance)


def point_along_corridor(
    origin_city: str,
    destination_city: str,
    fraction: float,
    rng: random.Random | None = None,
    spread_km: float = 12.0,
) -> Coord:
    """A point `fraction` of the way along a corridor, nudged off the exact line.

    Trucks in motion are somewhere on the road between two cities. Placing them
    exactly on the geodesic looks synthetic on a map, so we add a small offset.
    """
    start = CITIES[origin_city]
    end = CITIES[destination_city]
    on_line = interpolate_point(start, end, fraction)
    if rng is None or spread_km <= 0:
        return on_line
    return jitter(on_line, spread_km, rng)


def corridor_pairs(include_reverse: bool = True) -> list[tuple[str, str]]:
    """Corridors, optionally with their return legs.

    The return legs matter: they are precisely where the deadhead problem lives.
    """
    if not include_reverse:
        return list(CORRIDORS)
    return [*CORRIDORS, *[(b, a) for a, b in CORRIDORS]]


def nearest_city(point: Coord) -> tuple[str, float]:
    """Closest city to `point`, with the great-circle distance in km."""
    best_name = ""
    best_distance = float("inf")
    for name, coord in CITIES.items():
        distance = haversine_km(point, coord)
        if distance < best_distance:
            best_name, best_distance = name, distance
    return best_name, best_distance


def weighted_city(rng: random.Random, exclude: str | None = None) -> str:
    """Pick a city weighted by freight volume, optionally excluding one."""
    names = [name for name in CITIES if name != exclude]
    weights = [CITY_WEIGHTS.get(name, 1.0) for name in names]
    return rng.choices(names, weights=weights, k=1)[0]


def street_address(rng: random.Random, city: str) -> str:
    """A plausible Uzbek street address inside `city`."""
    return f"{rng.choice(STREETS)}, {rng.randint(1, 180)}, {city}"
