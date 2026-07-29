"""Tests for the matching engine — the only required test file (CLAUDE.md §1).

The engine is the claim being made on stage, so it is the thing that gets
tested. Everything else in the repo is demo surface; this is the product.
"""

from __future__ import annotations

import itertools
import math
import random
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.matching.assignment import PairScore, optimize_fleet
from app.matching.geo import (
    ROAD_FACTOR,
    angular_diff,
    bearing_deg,
    corridor_alignment,
    haversine_km,
    interpolate_point,
    road_km,
)
from app.matching.hungarian import linear_sum_assignment
from app.matching.scoring import (
    empty_km_eliminated,
    score_candidate,
    score_capacity_fit,
    score_cargo_affinity,
    score_price_fit,
    score_proximity,
    score_reliability,
)
from app.matching.weights import DEFAULT_WEIGHTS, MatchWeights
from app.seed.geo_uz import CITIES
from tests.conftest import NOW, make_candidate, make_load

TASHKENT = CITIES["Tashkent"]
BUKHARA = CITIES["Bukhara"]
ANDIJAN = CITIES["Andijan"]


# --------------------------------------------------------------------------- #
# geometry
# --------------------------------------------------------------------------- #


class TestGeo:
    def test_haversine_matches_known_distance(self) -> None:
        # Tashkent to Bukhara is ~440 km great-circle.
        assert haversine_km(TASHKENT, BUKHARA) == pytest.approx(440, abs=15)

    def test_haversine_is_symmetric_and_zero_on_identity(self) -> None:
        assert haversine_km(TASHKENT, TASHKENT) == pytest.approx(0.0)
        assert haversine_km(TASHKENT, BUKHARA) == pytest.approx(
            haversine_km(BUKHARA, TASHKENT)
        )

    def test_road_km_applies_the_road_factor(self) -> None:
        assert road_km(TASHKENT, BUKHARA) == pytest.approx(
            haversine_km(TASHKENT, BUKHARA) * ROAD_FACTOR
        )

    def test_bearing_is_in_range_and_roughly_westward(self) -> None:
        bearing = bearing_deg(TASHKENT, BUKHARA)
        assert 0.0 <= bearing < 360.0
        # Bukhara is west and slightly south of Tashkent.
        assert 230.0 < bearing < 280.0

    def test_angular_diff_wraps_correctly(self) -> None:
        assert angular_diff(10.0, 350.0) == pytest.approx(20.0)
        assert angular_diff(0.0, 180.0) == pytest.approx(180.0)
        assert angular_diff(90.0, 90.0) == pytest.approx(0.0)
        assert 0.0 <= angular_diff(123.0, 47.0) <= 180.0

    def test_interpolate_endpoints_and_midpoint(self) -> None:
        assert interpolate_point(TASHKENT, BUKHARA, 0.0) == TASHKENT
        assert interpolate_point(TASHKENT, BUKHARA, 1.0) == BUKHARA
        mid = interpolate_point(TASHKENT, BUKHARA, 0.5)
        total = haversine_km(TASHKENT, BUKHARA)
        assert haversine_km(TASHKENT, mid) == pytest.approx(total / 2, rel=0.02)

    def test_corridor_alignment_is_one_when_load_runs_homeward(self) -> None:
        # Truck in Tashkent, home in Bukhara, load Tashkent -> Bukhara.
        assert corridor_alignment(TASHKENT, BUKHARA, TASHKENT, BUKHARA) == pytest.approx(
            1.0, abs=1e-6
        )

    def test_corridor_alignment_floors_at_zero_when_load_runs_away(self) -> None:
        # Truck in Tashkent heading home to Bukhara (west); load runs east.
        assert corridor_alignment(TASHKENT, BUKHARA, TASHKENT, ANDIJAN) == 0.0

    def test_corridor_alignment_is_always_within_unit_interval(self) -> None:
        for home in CITIES.values():
            for dropoff in CITIES.values():
                value = corridor_alignment(TASHKENT, home, TASHKENT, dropoff)
                assert 0.0 <= value <= 1.0

    def test_corridor_alignment_is_zero_without_directional_information(self) -> None:
        assert corridor_alignment(TASHKENT, TASHKENT, TASHKENT, BUKHARA) == 0.0
        assert corridor_alignment(TASHKENT, BUKHARA, TASHKENT, TASHKENT) == 0.0


# --------------------------------------------------------------------------- #
# weights
# --------------------------------------------------------------------------- #


class TestWeights:
    def test_defaults_sum_to_exactly_one(self) -> None:
        assert sum(DEFAULT_WEIGHTS.as_dict().values()) == pytest.approx(1.0, abs=1e-9)
        DEFAULT_WEIGHTS.validate()

    def test_validate_rejects_weights_that_do_not_sum_to_one(self) -> None:
        with pytest.raises(ValueError, match="sum to 1.0"):
            MatchWeights(proximity=0.9).validate()

    def test_validate_rejects_negative_weights(self) -> None:
        with pytest.raises(ValueError):
            MatchWeights(
                proximity=-0.1, backhaul=0.3, price_fit=0.18,
                reliability=0.14, capacity_fit=0.12, cargo_affinity=0.36,
            ).validate()

    def test_weights_hash_is_stable_and_discriminating(self) -> None:
        assert DEFAULT_WEIGHTS.weights_hash() == MatchWeights().weights_hash()
        heavier = DEFAULT_WEIGHTS.rebalanced(backhaul=0.4)
        assert heavier.weights_hash() != DEFAULT_WEIGHTS.weights_hash()

    def test_rebalanced_still_sums_to_one(self) -> None:
        for value in (0.0, 0.1, 0.35, 0.5):
            rebalanced = DEFAULT_WEIGHTS.rebalanced(backhaul=value)
            rebalanced.validate()
            assert rebalanced.backhaul == pytest.approx(value)


# --------------------------------------------------------------------------- #
# scoring components in isolation
# --------------------------------------------------------------------------- #


class TestProximity:
    def test_zero_deadhead_scores_one(self) -> None:
        assert score_proximity(0.0)[0] == pytest.approx(1.0)

    def test_decays_to_one_over_e_at_the_decay_constant(self) -> None:
        assert score_proximity(150.0)[0] == pytest.approx(1 / math.e, rel=1e-6)

    def test_is_monotonically_non_increasing(self) -> None:
        previous = 1.1
        for km in range(0, 900, 10):
            current = score_proximity(float(km))[0]
            assert current <= previous, f"proximity rose between {km - 10} and {km} km"
            previous = current

    def test_stays_within_unit_interval_including_absurd_input(self) -> None:
        for km in (0.0, 1.0, 42.0, 300.0, 5_000.0, -10.0):
            assert 0.0 <= score_proximity(km)[0] <= 1.0

    def test_matches_the_documented_example(self) -> None:
        # CLAUDE.md §6 quotes 42 km -> 0.755.
        assert score_proximity(42.1)[0] == pytest.approx(0.755, abs=0.002)


class TestPriceFit:
    def test_full_score_at_or_under_budget_floor(self) -> None:
        assert score_price_fit(100.0, 1_000, 200_000, 260_000)[0] == pytest.approx(1.0)

    def test_zero_score_beyond_the_tolerance_ceiling(self) -> None:
        # ceiling = budget_max * 1.15 = 299_000
        assert score_price_fit(400.0, 1_000, 200_000, 260_000)[0] == pytest.approx(0.0)

    def test_decays_monotonically_between_floor_and_ceiling(self) -> None:
        previous = 1.1
        for total_km in range(100, 400, 5):
            current = score_price_fit(float(total_km), 1_000, 200_000, 260_000)[0]
            assert current <= previous
            previous = current

    def test_reports_whether_the_quote_is_within_budget(self) -> None:
        _, raw = score_price_fit(250.0, 1_000, 200_000, 260_000)
        assert raw["within_budget"] is True
        _, raw = score_price_fit(280.0, 1_000, 200_000, 260_000)
        assert raw["within_budget"] is False

    def test_stays_within_unit_interval(self) -> None:
        for total_km in (0.0, 50.0, 250.0, 10_000.0):
            assert 0.0 <= score_price_fit(total_km, 3_200, 1_000_000, 1_400_000)[0] <= 1.0


class TestReliability:
    def test_floor_and_ceiling(self) -> None:
        assert score_reliability(1.0, 0)[0] == pytest.approx(0.0)
        assert score_reliability(5.0, 50)[0] == pytest.approx(1.0)

    def test_rating_dominates_volume(self) -> None:
        rating_only = score_reliability(5.0, 0)[0]
        volume_only = score_reliability(1.0, 100)[0]
        assert rating_only == pytest.approx(0.7)
        assert volume_only == pytest.approx(0.3)

    def test_is_monotonic_in_both_inputs(self) -> None:
        assert score_reliability(4.5, 10)[0] > score_reliability(4.0, 10)[0]
        assert score_reliability(4.5, 40)[0] > score_reliability(4.5, 10)[0]

    def test_clamps_out_of_range_input(self) -> None:
        for rating, trips in ((0.0, -5), (9.9, 10_000), (3.0, 0)):
            assert 0.0 <= score_reliability(rating, trips)[0] <= 1.0

    def test_extra_trips_beyond_the_ceiling_add_nothing(self) -> None:
        assert score_reliability(4.4, 50)[0] == pytest.approx(
            score_reliability(4.4, 5_000)[0]
        )


class TestCapacityFit:
    def test_rewards_filling_the_truck(self) -> None:
        full = score_capacity_fit(20_000, 80.0, 20_000, 80.0)[0]
        sparse = score_capacity_fit(2_000, 8.0, 40_000, 90.0)[0]
        assert full == pytest.approx(1.0)
        assert sparse < 0.15
        assert full > sparse

    def test_binding_dimension_wins(self) -> None:
        # Light but bulky: volume binds, not weight. The raw dict rounds to 4dp
        # for display, so compare the score against the exact ratio.
        score, raw = score_capacity_fit(4_000, 85.0, 40_000, 86.0)
        assert raw["by_volume"] > raw["by_weight"]
        assert score == pytest.approx(85.0 / 86.0)

    def test_is_capped_at_one_even_if_overfilled(self) -> None:
        assert score_capacity_fit(50_000, 200.0, 20_000, 80.0)[0] == 1.0

    def test_handles_degenerate_vehicle_dimensions(self) -> None:
        assert 0.0 <= score_capacity_fit(1_000, 5.0, 0, 0.0)[0] <= 1.0


class TestCargoAffinity:
    def test_laplace_prior_keeps_a_single_trip_honest(self) -> None:
        # One matching delivery out of one is not specialisation.
        assert score_cargo_affinity(1, 1)[0] == pytest.approx(2 / 4)

    def test_no_history_gives_the_prior_not_zero(self) -> None:
        assert score_cargo_affinity(0, 0)[0] == pytest.approx(1 / 3)

    def test_specialist_outranks_generalist(self) -> None:
        specialist = score_cargo_affinity(40, 45)[0]
        generalist = score_cargo_affinity(5, 45)[0]
        assert specialist > generalist

    def test_stays_within_unit_interval(self) -> None:
        for same, total in ((0, 0), (1, 1), (10, 10), (0, 500), (500, 500)):
            assert 0.0 <= score_cargo_affinity(same, total)[0] <= 1.0


# --------------------------------------------------------------------------- #
# the backhaul thesis
# --------------------------------------------------------------------------- #


class TestBackhaul:
    def test_returning_empty_truck_outranks_equidistant_idle_truck(self) -> None:
        """The core claim: same distance, but one is already going that way.

        Two trucks sit in Tashkent, both 40 km from pickup, identical in every
        commercial respect. One is deadheading home to Bukhara; the load is
        bound for Bukhara. It must win.
        """
        load = make_load(pickup=TASHKENT, dropoff=BUKHARA)

        backhauler = make_candidate(
            deadhead_km=40.0,
            status="RETURNING_EMPTY",
            home_base=BUKHARA,
            current_location=TASHKENT,
        )
        idle = make_candidate(
            deadhead_km=40.0,
            status="AVAILABLE",
            home_base=TASHKENT,
            current_location=TASHKENT,
        )

        backhaul_score = score_candidate(
            backhauler, load, weights=DEFAULT_WEIGHTS, now=NOW
        )
        idle_score = score_candidate(idle, load, weights=DEFAULT_WEIGHTS, now=NOW)

        assert backhaul_score.total_score > idle_score.total_score
        assert backhaul_score.is_backhaul is True
        assert idle_score.is_backhaul is False

    def test_backhaul_match_reports_real_empty_kilometres_saved(self) -> None:
        load = make_load(pickup=TASHKENT, dropoff=BUKHARA)
        backhauler = make_candidate(
            deadhead_km=40.0,
            status="RETURNING_EMPTY",
            home_base=BUKHARA,
            current_location=TASHKENT,
        )
        result = score_candidate(backhauler, load, weights=DEFAULT_WEIGHTS, now=NOW)

        # Without the platform the truck drives Tashkent -> Bukhara empty (~580 km
        # by road). With it, it drives 40 km to pickup and arrives home loaded.
        assert result.empty_km_saved > 400.0
        assert result.co2_saved_kg > 0.0

    def test_empty_km_saved_is_zero_when_the_load_runs_the_wrong_way(self) -> None:
        # Truck in Tashkent going home to Bukhara; load runs to Andijan instead.
        load = make_load(pickup=TASHKENT, dropoff=ANDIJAN)
        candidate = make_candidate(
            deadhead_km=20.0,
            status="RETURNING_EMPTY",
            home_base=BUKHARA,
            current_location=TASHKENT,
        )
        assert empty_km_eliminated(candidate, load) == 0.0

    def test_returning_empty_flag_alone_does_not_fabricate_a_backhaul(self) -> None:
        load = make_load(pickup=TASHKENT, dropoff=ANDIJAN)
        candidate = make_candidate(
            status="RETURNING_EMPTY", home_base=BUKHARA, current_location=TASHKENT
        )
        result = score_candidate(candidate, load, weights=DEFAULT_WEIGHTS, now=NOW)
        assert result.is_backhaul is False


# --------------------------------------------------------------------------- #
# composite scoring and explainability
# --------------------------------------------------------------------------- #


class TestScoreCandidate:
    def test_total_score_is_within_unit_interval(self) -> None:
        load = make_load()
        for deadhead in (0.0, 25.0, 120.0, 480.0):
            for status in ("AVAILABLE", "RETURNING_EMPTY"):
                result = score_candidate(
                    make_candidate(deadhead_km=deadhead, status=status),
                    load,
                    weights=DEFAULT_WEIGHTS,
                    now=NOW,
                )
                assert 0.0 <= result.total_score <= 1.0

    def test_contributions_sum_to_the_total_score(self) -> None:
        """The breakdown must reconcile, or the match screen is lying."""
        result = score_candidate(make_candidate(), make_load(), weights=DEFAULT_WEIGHTS, now=NOW)
        summed = sum(part["contribution"] for part in result.score_breakdown.values())
        assert summed == pytest.approx(result.total_score, abs=5e-4)

    def test_breakdown_covers_every_weighted_component(self) -> None:
        result = score_candidate(make_candidate(), make_load(), weights=DEFAULT_WEIGHTS, now=NOW)
        assert set(result.score_breakdown) == set(DEFAULT_WEIGHTS.as_dict())
        for part in result.score_breakdown.values():
            assert set(part) == {"raw", "norm", "weight", "contribution"}
            assert 0.0 <= part["norm"] <= 1.0

    def test_explanation_is_never_empty(self) -> None:
        """A match that cannot explain itself is a bug (CLAUDE.md §6)."""
        load = make_load()
        for deadhead in (5.0, 90.0, 300.0, 590.0):
            for rating in (3.2, 4.9):
                for status in ("AVAILABLE", "RETURNING_EMPTY"):
                    result = score_candidate(
                        make_candidate(
                            deadhead_km=deadhead, carrier_rating=rating, status=status
                        ),
                        load,
                        weights=DEFAULT_WEIGHTS,
                        now=NOW,
                    )
                    assert result.explanation, "empty explanation list"

    def test_backhaul_emits_its_reason_chip(self) -> None:
        result = score_candidate(
            make_candidate(
                deadhead_km=40.0, status="RETURNING_EMPTY",
                home_base=BUKHARA, current_location=TASHKENT,
            ),
            make_load(pickup=TASHKENT, dropoff=BUKHARA),
            weights=DEFAULT_WEIGHTS,
            now=NOW,
        )
        assert any(key.startswith("BACKHAUL_ELIMINATES_") for key in result.explanation)
        assert "ALREADY_RETURNING_EMPTY" in result.explanation

    def test_top_rated_carrier_chip_requires_both_rating_and_volume(self) -> None:
        load = make_load()
        rated_but_new = score_candidate(
            make_candidate(carrier_rating=4.9, carrier_completed_trips=3),
            load, weights=DEFAULT_WEIGHTS, now=NOW,
        )
        rated_and_proven = score_candidate(
            make_candidate(carrier_rating=4.9, carrier_completed_trips=60),
            load, weights=DEFAULT_WEIGHTS, now=NOW,
        )
        assert "TOP_RATED_CARRIER" not in rated_but_new.explanation
        assert "TOP_RATED_CARRIER" in rated_and_proven.explanation

    def test_eta_pickup_never_precedes_the_pickup_window(self) -> None:
        load = make_load()
        result = score_candidate(
            make_candidate(deadhead_km=1.0), load, weights=DEFAULT_WEIGHTS, now=NOW
        )
        assert result.eta_pickup is not None
        assert result.eta_pickup >= load.pickup_from
        assert result.eta_delivery is not None
        assert result.eta_delivery > result.eta_pickup

    def test_suggested_price_respects_the_shipper_budget(self) -> None:
        load = make_load()
        for deadhead in (0.0, 60.0, 400.0):
            result = score_candidate(
                make_candidate(deadhead_km=deadhead), load,
                weights=DEFAULT_WEIGHTS, now=NOW,
            )
            assert load.budget_min_uzs <= result.suggested_price_uzs <= load.budget_max_uzs

    def test_closer_is_never_worse_all_else_equal(self) -> None:
        load = make_load()
        previous = 1.1
        for deadhead in (0.0, 20.0, 60.0, 140.0, 300.0, 550.0):
            result = score_candidate(
                make_candidate(deadhead_km=deadhead), load,
                weights=DEFAULT_WEIGHTS, now=NOW,
            )
            assert result.total_score <= previous
            previous = result.total_score

    def test_identical_inputs_produce_identical_output(self) -> None:
        """Determinism — the demo must not reshuffle between rehearsal and stage."""
        candidate = make_candidate()
        load = make_load()
        first = score_candidate(candidate, load, weights=DEFAULT_WEIGHTS, now=NOW)
        second = score_candidate(candidate, load, weights=DEFAULT_WEIGHTS, now=NOW)
        assert first.total_score == second.total_score
        assert first.explanation == second.explanation
        assert first.score_breakdown == second.score_breakdown

    def test_ranking_is_stable_across_repeated_runs(self) -> None:
        load = make_load()
        candidates = [
            make_candidate(deadhead_km=km, carrier_rating=rating)
            for km, rating in ((30.0, 4.2), (75.0, 4.9), (12.0, 3.8), (200.0, 5.0))
        ]

        def rank() -> list[str]:
            scored = [
                score_candidate(c, load, weights=DEFAULT_WEIGHTS, now=NOW)
                for c in candidates
            ]
            scored.sort(
                key=lambda s: (-s.total_score, s.deadhead_km, str(s.candidate.vehicle_id))
            )
            return [str(s.candidate.vehicle_id) for s in scored]

        assert rank() == rank() == rank()


# --------------------------------------------------------------------------- #
# Layer 3 — global assignment
# --------------------------------------------------------------------------- #


class TestHungarian:
    """The in-repo solver replaces scipy, so it has to be proved optimal.

    For small matrices the optimum can be found by brute force, which is an
    independent check rather than a restatement of the implementation.
    """

    @staticmethod
    def _brute_force(cost: list[list[float]]) -> float:
        rows, cols = len(cost), len(cost[0])
        best = float("inf")
        # Assign every row to a distinct column (rows <= cols assumed here).
        for combo in itertools.permutations(range(cols), rows):
            total = sum(cost[i][combo[i]] for i in range(rows))
            best = min(best, total)
        return best

    def test_matches_brute_force_optimum(self) -> None:
        rng = random.Random(20260729)
        for _ in range(40):
            rows = rng.randint(1, 5)
            cols = rng.randint(rows, 6)
            cost = [
                [round(rng.uniform(0, 10), 3) for _ in range(cols)]
                for _ in range(rows)
            ]
            row_idx, col_idx = linear_sum_assignment(cost)
            total = sum(cost[r][c] for r, c in zip(row_idx, col_idx, strict=True))
            assert total == pytest.approx(self._brute_force(cost), abs=1e-9)

    def test_handles_more_rows_than_columns(self) -> None:
        """Transposed internally; every column must still be used exactly once."""
        cost = [[4.0, 1.0], [2.0, 3.0], [9.0, 9.0]]
        row_idx, col_idx = linear_sum_assignment(cost)
        assert len(row_idx) == 2
        assert len(set(row_idx)) == 2
        assert sorted(col_idx) == [0, 1]
        total = sum(cost[r][c] for r, c in zip(row_idx, col_idx, strict=True))
        assert total == pytest.approx(3.0)  # rows 1->0 (2.0) and 0->1 (1.0)

    def test_assigns_each_row_and_column_at_most_once(self) -> None:
        rng = random.Random(7)
        cost = [[rng.uniform(0, 5) for _ in range(7)] for _ in range(7)]
        row_idx, col_idx = linear_sum_assignment(cost)
        assert sorted(row_idx) == list(range(7))
        assert sorted(col_idx) == list(range(7))

    def test_results_are_sorted_by_row(self) -> None:
        cost = [[5.0, 1.0, 3.0], [2.0, 8.0, 4.0]]
        row_idx, _ = linear_sum_assignment(cost)
        assert row_idx == sorted(row_idx)

    def test_degenerate_shapes_are_safe(self) -> None:
        assert linear_sum_assignment([]) == ([], [])
        assert linear_sum_assignment([[]]) == ([], [])

    def test_identical_costs_still_produce_a_full_matching(self) -> None:
        cost = [[1.0] * 4 for _ in range(4)]
        row_idx, col_idx = linear_sum_assignment(cost)
        assert sorted(row_idx) == [0, 1, 2, 3]
        assert sorted(col_idx) == [0, 1, 2, 3]


class TestOptimizeFleet:
    def test_never_double_books_a_vehicle(self) -> None:
        loads = [uuid.uuid4() for _ in range(5)]
        vehicles = [uuid.uuid4() for _ in range(5)]
        scores = {
            (load, vehicle): PairScore(score=0.5 + 0.01 * (i + j), deadhead_km=10.0 * (i + 1))
            for i, load in enumerate(loads)
            for j, vehicle in enumerate(vehicles)
        }

        result = optimize_fleet(loads, vehicles, scores)
        assigned_vehicles = [vehicle for _, vehicle in result.pairs]
        assigned_loads = [load for load, _ in result.pairs]

        assert len(assigned_vehicles) == len(set(assigned_vehicles))
        assert len(assigned_loads) == len(set(assigned_loads))

    def test_beats_greedy_when_greedy_strands_a_load(self) -> None:
        """The textbook contention case greedy gets wrong.

        Load A marginally prefers the near truck; load B can *only* use it
        sensibly. Greedy hands it to A and leaves B a 400 km deadhead.
        """
        load_a, load_b = uuid.uuid4(), uuid.uuid4()
        near, far = uuid.uuid4(), uuid.uuid4()

        scores = {
            (load_a, near): PairScore(score=0.82, deadhead_km=20.0),
            (load_a, far): PairScore(score=0.78, deadhead_km=60.0),
            (load_b, near): PairScore(score=0.80, deadhead_km=25.0),
            (load_b, far): PairScore(score=0.30, deadhead_km=400.0),
        }

        result = optimize_fleet([load_a, load_b], [near, far], scores)

        assert result.total_empty_km_greedy == pytest.approx(420.0)
        assert result.total_empty_km_optimized == pytest.approx(85.0)
        assert result.improvement_pct > 0.0
        assert result.assigned_count == 2

    def test_handles_infeasible_pairs_without_assigning_them(self) -> None:
        loads = [uuid.uuid4() for _ in range(3)]
        vehicles = [uuid.uuid4() for _ in range(3)]
        # Only one feasible pairing exists.
        scores = {(loads[0], vehicles[0]): PairScore(score=0.9, deadhead_km=10.0)}

        result = optimize_fleet(loads, vehicles, scores)

        assert result.assigned_count == 1
        assert result.pairs == [(loads[0], vehicles[0])]

    def test_empty_input_is_safe(self) -> None:
        result = optimize_fleet([], [], {})
        assert result.pairs == []
        assert result.improvement_pct == 0.0
        assert result.assigned_count == 0

    def test_reports_matrix_dimensions_for_the_ui(self) -> None:
        loads = [uuid.uuid4() for _ in range(4)]
        vehicles = [uuid.uuid4() for _ in range(6)]
        scores = {
            (load, vehicle): PairScore(score=0.5, deadhead_km=30.0)
            for load in loads
            for vehicle in vehicles
        }
        result = optimize_fleet(loads, vehicles, scores)
        assert result.loads_considered == 4
        assert result.vehicles_considered == 6
        assert result.pairs_evaluated == 24
        assert result.solve_ms >= 0.0


# --------------------------------------------------------------------------- #
# Layer 1 — hard constraints, enforced in SQL
# --------------------------------------------------------------------------- #


async def _seeded_load_id(session: AsyncSession) -> uuid.UUID:
    row = (
        await session.execute(
            text(
                "SELECT id FROM cargo_loads WHERE status = 'OPEN' "
                "AND pickup_city = 'Tashkent' AND dropoff_city = 'Bukhara' LIMIT 1"
            )
        )
    ).scalar()
    if row is None:
        pytest.skip("database has no seeded demo load — run `make seed`")
    return row


async def _candidate_count(session: AsyncSession, load_id: uuid.UUID, radius: int = 300) -> int:
    return int(
        (
            await session.execute(
                text("SELECT count(*) FROM candidate_vehicles(:lid, :r)"),
                {"lid": load_id, "r": radius},
            )
        ).scalar_one()
    )


async def _insert_vehicle(session: AsyncSession, **overrides: object) -> uuid.UUID:
    """Insert a vehicle beside the demo pickup. Rolled back with the fixture."""
    carrier_id = (
        await session.execute(text("SELECT id FROM users LIMIT 1"))
    ).scalar_one()

    fields: dict[str, object] = {
        "carrier_id": carrier_id,
        "plate_number": f"99 T {uuid.uuid4().hex[:6]}",
        "v_type": "TENT",
        "capacity_kg": 40_000,
        "volume_m3": 90.0,
        "has_adr": False,
        "adr_classes": [],
        "temp_min_c": None,
        "temp_max_c": None,
        "status": "AVAILABLE",
        "lat": 41.2995,
        "lng": 69.2401,
        "available_offset_hours": 0,
    }
    fields.update(overrides)

    return (
        await session.execute(
            text(
                """
                INSERT INTO vehicles (
                    carrier_id, plate_number, v_type, capacity_kg, volume_m3,
                    has_adr, adr_classes, temp_min_c, temp_max_c, status,
                    current_location, home_base, available_from, cost_per_km_uzs
                ) VALUES (
                    :carrier_id, :plate_number, CAST(:v_type AS vehicle_type),
                    :capacity_kg, :volume_m3, :has_adr, :adr_classes,
                    :temp_min_c, :temp_max_c, CAST(:status AS vehicle_status),
                    ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                    ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                    now() + make_interval(hours => :available_offset_hours),
                    3200
                ) RETURNING id
                """
            ),
            fields,
        )
    ).scalar_one()


@pytest.mark.db
class TestHardFilters:
    async def test_seeded_demo_load_has_a_usable_candidate_pool(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        assert await _candidate_count(db_session, load_id) > 5

    async def test_a_matching_vehicle_is_included(self, db_session: AsyncSession) -> None:
        """Control case — proves the exclusion tests below mean something."""
        load_id = await _seeded_load_id(db_session)
        before = await _candidate_count(db_session, load_id)
        await _insert_vehicle(db_session)
        assert await _candidate_count(db_session, load_id) == before + 1

    async def test_excludes_vehicles_that_cannot_carry_the_weight(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        weight = (
            await db_session.execute(
                text("SELECT weight_kg FROM cargo_loads WHERE id = :id"), {"id": load_id}
            )
        ).scalar_one()

        before = await _candidate_count(db_session, load_id)
        await _insert_vehicle(db_session, capacity_kg=int(weight) - 1)
        assert await _candidate_count(db_session, load_id) == before

    async def test_excludes_vehicles_that_cannot_take_the_volume(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        volume = float(
            (
                await db_session.execute(
                    text("SELECT volume_m3 FROM cargo_loads WHERE id = :id"),
                    {"id": load_id},
                )
            ).scalar_one()
        )

        before = await _candidate_count(db_session, load_id)
        await _insert_vehicle(db_session, volume_m3=max(0.5, volume - 1.0))
        assert await _candidate_count(db_session, load_id) == before

    async def test_excludes_wrong_vehicle_type_when_the_load_restricts_it(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        await db_session.execute(
            text(
                "UPDATE cargo_loads SET allowed_v_types = "
                "ARRAY['REEFER']::vehicle_type[] WHERE id = :id"
            ),
            {"id": load_id},
        )
        before = await _candidate_count(db_session, load_id)
        await _insert_vehicle(db_session, v_type="TENT")
        assert await _candidate_count(db_session, load_id) == before

    async def test_excludes_vehicles_without_the_required_adr_permit(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        await db_session.execute(
            text(
                "UPDATE cargo_loads SET requires_adr = TRUE, adr_class = '5.1' "
                "WHERE id = :id"
            ),
            {"id": load_id},
        )
        before = await _candidate_count(db_session, load_id)
        await _insert_vehicle(db_session, has_adr=False, adr_classes=[])
        assert await _candidate_count(db_session, load_id) == before

        # ...and admits one that does hold it.
        await _insert_vehicle(db_session, has_adr=True, adr_classes=["5.1"])
        assert await _candidate_count(db_session, load_id) == before + 1

    async def test_excludes_reefers_outside_the_temperature_envelope(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        await db_session.execute(
            text("UPDATE cargo_loads SET temp_min_c = -18, temp_max_c = -12 WHERE id = :id"),
            {"id": load_id},
        )
        before = await _candidate_count(db_session, load_id)

        # Can only reach 0 °C — cannot hold -18.
        await _insert_vehicle(db_session, v_type="REEFER", temp_min_c=0, temp_max_c=8)
        assert await _candidate_count(db_session, load_id) == before

        await _insert_vehicle(db_session, v_type="REEFER", temp_min_c=-22, temp_max_c=5)
        assert await _candidate_count(db_session, load_id) == before + 1

    async def test_excludes_vehicles_that_cannot_reach_pickup_in_time(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        before = await _candidate_count(db_session, load_id)
        # Parked right at the pickup point, so distance is not what disqualifies
        # it — it simply is not free until long after the window has shut.
        await _insert_vehicle(db_session, available_offset_hours=24 * 30)
        assert await _candidate_count(db_session, load_id) == before

    async def test_excludes_vehicles_that_are_not_available_or_returning_empty(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        before = await _candidate_count(db_session, load_id)
        for status in ("EN_ROUTE", "MAINTENANCE", "OFFLINE"):
            await _insert_vehicle(db_session, status=status)
        assert await _candidate_count(db_session, load_id) == before

    async def test_radius_widening_never_shrinks_the_pool(
        self, db_session: AsyncSession
    ) -> None:
        load_id = await _seeded_load_id(db_session)
        counts = [await _candidate_count(db_session, load_id, r) for r in (150, 300, 600)]
        assert counts == sorted(counts)


@pytest.mark.db
class TestEngineAgainstSeededData:
    async def test_match_load_returns_ranked_explained_matches(
        self, db_session: AsyncSession
    ) -> None:
        from app.matching.engine import match_load

        load_id = await _seeded_load_id(db_session)
        run = await match_load(db_session, load_id, top_n=10, persist=False)

        assert len(run) > 0
        assert [result.rank for result in run] == list(range(1, len(run) + 1))
        for result in run:
            assert result.scored.explanation
            assert 0.0 <= result.scored.total_score <= 1.0
            summed = sum(
                part["contribution"] for part in result.scored.score_breakdown.values()
            )
            assert summed == pytest.approx(result.scored.total_score, abs=5e-4)

        scores = [result.scored.total_score for result in run]
        assert scores == sorted(scores, reverse=True)

    async def test_demo_load_surfaces_at_least_one_backhaul(
        self, db_session: AsyncSession
    ) -> None:
        """Without this the demo has nothing to point at."""
        from app.matching.engine import match_load

        load_id = await _seeded_load_id(db_session)
        run = await match_load(db_session, load_id, top_n=10, persist=False)
        assert any(result.scored.is_backhaul for result in run)

    async def test_match_load_stays_inside_the_latency_budget(
        self, db_session: AsyncSession
    ) -> None:
        from app.matching.engine import match_load

        load_id = await _seeded_load_id(db_session)
        await match_load(db_session, load_id, persist=False)  # warm the caches
        run = await match_load(db_session, load_id, persist=False)
        assert run.elapsed_ms < 400.0, f"match_load took {run.elapsed_ms:.0f}ms"

    async def test_fleet_optimizer_improves_on_greedy(
        self, db_session: AsyncSession
    ) -> None:
        from app.matching.engine import match_fleet

        assignment = await match_fleet(db_session, None, limit=25)
        assert assignment.assigned_count > 0
        assert assignment.improvement_pct > 0.0

        assigned_vehicles = [vehicle for _, vehicle in assignment.pairs]
        assert len(assigned_vehicles) == len(set(assigned_vehicles))

    async def test_trade_match_returns_arithmetically_sound_quotes(
        self, db_session: AsyncSession
    ) -> None:
        from app.matching.engine import match_trade

        request_id = (
            await db_session.execute(
                text(
                    "SELECT id FROM trade_requests WHERE category = 'cotton' "
                    "AND status = 'ACTIVE' LIMIT 1"
                )
            )
        ).scalar()
        if request_id is None:
            pytest.skip("no seeded cotton trade request — run `make seed`")

        quotes = await match_trade(db_session, request_id)
        assert len(quotes) >= 3
        for quote in quotes:
            assert quote.total_landed_uzs == quote.goods_cost_uzs + quote.logistics_cost_uzs
            assert quote.goods_cost_uzs > 0
            assert quote.logistics_cost_uzs > 0
            assert quote.matched_quantity > 0
