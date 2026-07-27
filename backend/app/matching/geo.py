"""Pure geodesic helpers for the matching engine.

No database, no I/O, no global state — every function here is directly unit
testable, which matters because the backhaul thesis rests on `corridor_alignment`.

Coordinates are `(latitude, longitude)` in degrees. Distances are kilometres.

Real road routing is deliberately out of scope (CLAUDE.md §1 cut list); we
approximate driving distance as great-circle distance × ROAD_FACTOR.
"""

from __future__ import annotations

import math

#: Mean Earth radius in km (WGS-84 authalic sphere).
EARTH_RADIUS_KM: float = 6371.0088

#: Great-circle → road distance multiplier. Calibrated against the Uzbek
#: intercity network, where the M-39/A-380 corridors deviate meaningfully from
#: straight lines. Used everywhere instead of an OSRM dependency.
ROAD_FACTOR: float = 1.32

#: Planning speed for ETAs, km/h. Matches the SQL filter in candidate_vehicles(),
#: which divides road km by 60 to get hours.
AVG_SPEED_KMH: float = 60.0

#: A load's dropoff within this distance of a vehicle's home base counts as
#: "going my way" for backhaul purposes (CLAUDE.md §6).
BACKHAUL_HOME_RADIUS_KM: float = 100.0

Coord = tuple[float, float]


def haversine_km(a: Coord, b: Coord) -> float:
    """Great-circle distance between two (lat, lng) points, in kilometres."""
    lat1, lon1 = a
    lat2, lon2 = b

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    h = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, h)))


def road_km(a: Coord, b: Coord) -> float:
    """Estimated driving distance: great-circle × ROAD_FACTOR."""
    return haversine_km(a, b) * ROAD_FACTOR


def travel_hours(distance_km: float, speed_kmh: float = AVG_SPEED_KMH) -> float:
    """Hours to cover `distance_km` at planning speed."""
    if speed_kmh <= 0:
        raise ValueError("speed_kmh must be positive")
    return distance_km / speed_kmh


def bearing_deg(a: Coord, b: Coord) -> float:
    """Initial great-circle bearing from `a` to `b`, in degrees clockwise from north.

    Returns a value in [0, 360). Identical points yield 0.0.
    """
    lat1, lon1 = a
    lat2, lon2 = b

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_lambda = math.radians(lon2 - lon1)

    y = math.sin(d_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(
        d_lambda
    )
    if x == 0.0 and y == 0.0:
        return 0.0
    return (math.degrees(math.atan2(y, x)) + 360.0) % 360.0


def angular_diff(bearing_a: float, bearing_b: float) -> float:
    """Smallest absolute angle between two bearings, in degrees within [0, 180]."""
    diff = abs(bearing_a - bearing_b) % 360.0
    return 360.0 - diff if diff > 180.0 else diff


def destination_point(origin: Coord, bearing: float, distance_km: float) -> Coord:
    """Point reached by travelling `distance_km` from `origin` along `bearing`."""
    phi1 = math.radians(origin[0])
    lambda1 = math.radians(origin[1])
    theta = math.radians(bearing)
    delta = distance_km / EARTH_RADIUS_KM

    phi2 = math.asin(
        math.sin(phi1) * math.cos(delta) + math.cos(phi1) * math.sin(delta) * math.cos(theta)
    )
    lambda2 = lambda1 + math.atan2(
        math.sin(theta) * math.sin(delta) * math.cos(phi1),
        math.cos(delta) - math.sin(phi1) * math.sin(phi2),
    )
    return (math.degrees(phi2), (math.degrees(lambda2) + 540.0) % 360.0 - 180.0)


def interpolate_point(a: Coord, b: Coord, t: float) -> Coord:
    """Point a fraction `t` of the way from `a` to `b` along the great circle.

    `t` is clamped to [0, 1]. Used to place trucks mid-corridor rather than
    parked in city centres.
    """
    t = max(0.0, min(1.0, t))
    if t == 0.0:
        return a
    if t == 1.0:
        return b
    total = haversine_km(a, b)
    if total == 0.0:
        return a
    return destination_point(a, bearing_deg(a, b), total * t)


def corridor_alignment(
    vehicle_pos: Coord,
    home_base: Coord,
    pickup: Coord,
    dropoff: Coord,
) -> float:
    """How well a load's direction agrees with the vehicle's route home, in [0, 1].

    The backhaul question is not "is the truck close?" but "is this load already
    going where the truck must go anyway?". We compare two bearings:

      * homeward:  vehicle's current position → its home base
      * load:      pickup → dropoff

    The score is ``cos(angle)`` between them, floored at 0 — a load heading the
    opposite way scores 0 rather than going negative and dragging the total down.

    Returns 0.0 when the vehicle is already home or the load has no extent,
    since neither case carries directional information.
    """
    if haversine_km(vehicle_pos, home_base) < 1e-6:
        return 0.0
    if haversine_km(pickup, dropoff) < 1e-6:
        return 0.0

    homeward = bearing_deg(vehicle_pos, home_base)
    load_direction = bearing_deg(pickup, dropoff)
    angle = angular_diff(homeward, load_direction)
    return max(0.0, math.cos(math.radians(angle)))
