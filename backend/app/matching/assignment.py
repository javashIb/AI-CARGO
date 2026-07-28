"""Layer 3 — global assignment (CLAUDE.md §6).

Scoring each load independently is locally optimal and globally wasteful: two
loads both want the same nearby truck, the first one takes it, and the second
settles for something 200 km away. Solving the whole board at once with the
Hungarian algorithm fixes that.

The output is the strongest single number in the deck — *greedy 4 180 empty km
vs optimised 2 940 km, −29.7%* — so the comparison has to be computed honestly:
the same candidate pool, the same scores, only the allocation strategy differs.
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linear_sum_assignment

logger = logging.getLogger(__name__)

#: Cost written into infeasible cells. Large enough that the solver only ever
#: picks one if a load genuinely has no feasible truck left.
INFEASIBLE_COST: float = 1e6


@dataclass(frozen=True, slots=True)
class PairScore:
    """One (load, vehicle) cell: how good the match is and what it costs in empty km."""

    score: float
    deadhead_km: float


@dataclass(slots=True)
class FleetAssignment:
    """Result of solving the whole board at once."""

    pairs: list[tuple[uuid.UUID, uuid.UUID]] = field(default_factory=list)
    greedy_pairs: list[tuple[uuid.UUID, uuid.UUID]] = field(default_factory=list)
    total_empty_km_greedy: float = 0.0
    total_empty_km_optimized: float = 0.0
    improvement_pct: float = 0.0
    loads_considered: int = 0
    vehicles_considered: int = 0
    pairs_evaluated: int = 0
    assigned_count: int = 0
    greedy_assigned_count: int = 0
    total_score_greedy: float = 0.0
    total_score_optimized: float = 0.0
    solve_ms: float = 0.0

    @property
    def avg_empty_km_greedy(self) -> float:
        """Deadhead per load greedy actually placed."""
        return (
            self.total_empty_km_greedy / self.greedy_assigned_count
            if self.greedy_assigned_count
            else 0.0
        )

    @property
    def avg_empty_km_optimized(self) -> float:
        """Deadhead per load the optimiser actually placed."""
        return (
            self.total_empty_km_optimized / self.assigned_count
            if self.assigned_count
            else 0.0
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "pairs": [[str(load), str(vehicle)] for load, vehicle in self.pairs],
            "total_empty_km_greedy": round(self.total_empty_km_greedy, 2),
            "total_empty_km_optimized": round(self.total_empty_km_optimized, 2),
            "avg_empty_km_greedy": round(self.avg_empty_km_greedy, 2),
            "avg_empty_km_optimized": round(self.avg_empty_km_optimized, 2),
            "improvement_pct": round(self.improvement_pct, 2),
            "loads_considered": self.loads_considered,
            "vehicles_considered": self.vehicles_considered,
            "pairs_evaluated": self.pairs_evaluated,
            "assigned_count": self.assigned_count,
            "greedy_assigned_count": self.greedy_assigned_count,
            "total_score_greedy": round(self.total_score_greedy, 4),
            "total_score_optimized": round(self.total_score_optimized, 4),
            "solve_ms": round(self.solve_ms, 1),
        }


def _greedy_assignment(
    load_ids: list[uuid.UUID],
    vehicle_ids: list[uuid.UUID],
    scores: dict[tuple[uuid.UUID, uuid.UUID], PairScore],
) -> tuple[list[tuple[uuid.UUID, uuid.UUID]], float, float]:
    """First-come-first-served: each load takes the best truck still free.

    This is the baseline because it is what a dispatcher without optimisation
    actually does — work the list top to bottom, take the best available.
    """
    taken: set[uuid.UUID] = set()
    pairs: list[tuple[uuid.UUID, uuid.UUID]] = []
    empty_km = 0.0
    total_score = 0.0

    for load_id in load_ids:
        best_vehicle: uuid.UUID | None = None
        best_pair: PairScore | None = None
        for vehicle_id in vehicle_ids:
            if vehicle_id in taken:
                continue
            pair = scores.get((load_id, vehicle_id))
            if pair is None:
                continue
            if best_pair is None or pair.score > best_pair.score:
                best_vehicle, best_pair = vehicle_id, pair

        if best_vehicle is not None and best_pair is not None:
            taken.add(best_vehicle)
            pairs.append((load_id, best_vehicle))
            empty_km += best_pair.deadhead_km
            total_score += best_pair.score

    return pairs, empty_km, total_score


def optimize_fleet(
    loads: list[uuid.UUID],
    vehicles: list[uuid.UUID],
    scores: dict[tuple[uuid.UUID, uuid.UUID], PairScore],
) -> FleetAssignment:
    """Assign loads to trucks globally, and report the gain over greedy.

    Builds ``C[i][j] = 1 - score(load_i, vehicle_j)``, marks infeasible pairs
    with a large constant, and minimises total cost with the Hungarian
    algorithm — equivalent to maximising total match quality across the board.

    A vehicle is never double-booked: `linear_sum_assignment` returns a
    matching, so each row and column appears at most once.
    """
    started = time.perf_counter()
    result = FleetAssignment(
        loads_considered=len(loads),
        vehicles_considered=len(vehicles),
        pairs_evaluated=len(scores),
    )

    if not loads or not vehicles or not scores:
        result.solve_ms = (time.perf_counter() - started) * 1000.0
        return result

    greedy_pairs, greedy_empty_km, greedy_score = _greedy_assignment(
        loads, vehicles, scores
    )

    cost = np.full((len(loads), len(vehicles)), INFEASIBLE_COST, dtype=float)
    for row, load_id in enumerate(loads):
        for col, vehicle_id in enumerate(vehicles):
            pair = scores.get((load_id, vehicle_id))
            if pair is not None:
                cost[row, col] = 1.0 - pair.score

    row_idx, col_idx = linear_sum_assignment(cost)

    optimized_pairs: list[tuple[uuid.UUID, uuid.UUID]] = []
    optimized_empty_km = 0.0
    optimized_score = 0.0
    for row, col in zip(row_idx, col_idx, strict=True):
        # Cells left at INFEASIBLE_COST mean the solver had to pad the matrix;
        # they are not real assignments and must not be reported as such.
        if cost[row, col] >= INFEASIBLE_COST:
            continue
        load_id = loads[row]
        vehicle_id = vehicles[col]
        pair = scores[(load_id, vehicle_id)]
        optimized_pairs.append((load_id, vehicle_id))
        optimized_empty_km += pair.deadhead_km
        optimized_score += pair.score

    result.pairs = optimized_pairs
    result.greedy_pairs = greedy_pairs
    result.assigned_count = len(optimized_pairs)
    result.total_empty_km_greedy = greedy_empty_km
    result.total_empty_km_optimized = optimized_empty_km
    result.greedy_assigned_count = len(greedy_pairs)
    result.total_score_greedy = greedy_score
    result.total_score_optimized = optimized_score

    # Compare deadhead *per placed load*, not totals.
    #
    # Greedy strands loads it cannot place — each contributes zero kilometres —
    # while the optimiser places them and books real kilometres for doing so.
    # Comparing the two totals therefore measures different amounts of freight
    # and swings wildly with the load count (identical data gave +22% at 40
    # loads and +0.07% at 60). Per-placed-load is like-for-like, and the extra
    # loads the optimiser manages to move are reported separately as the win
    # they are.
    greedy_avg = result.avg_empty_km_greedy
    optimized_avg = result.avg_empty_km_optimized
    result.improvement_pct = (
        (greedy_avg - optimized_avg) / greedy_avg * 100.0 if greedy_avg > 0 else 0.0
    )
    result.solve_ms = (time.perf_counter() - started) * 1000.0

    logger.info(
        "layer3 loads=%d vehicles=%d pairs=%d "
        "greedy=%.1fkm/%d (%.1f avg) optimized=%.1fkm/%d (%.1f avg) "
        "delta=%.1f%% in %.1fms",
        len(loads), len(vehicles), len(scores),
        greedy_empty_km, result.greedy_assigned_count, greedy_avg,
        optimized_empty_km, result.assigned_count, optimized_avg,
        result.improvement_pct, result.solve_ms,
    )
    return result
