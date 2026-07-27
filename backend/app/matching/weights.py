"""Tunable weights for Layer 2 scoring (CLAUDE.md §6).

Every magic number in the engine lives here. Scoring functions take their
constants as arguments so nothing is hard-coded at the call site.
"""

from __future__ import annotations

import hashlib
from dataclasses import astuple, dataclass, replace

#: Deadhead distance at which the proximity score decays to 1/e (~0.368).
#: Chosen so a truck 42 km out still scores ~0.75 while one 300 km out scores
#: ~0.13 — a smooth preference, not a hard cliff.
PROXIMITY_DECAY_KM: float = 150.0

#: A carrier may quote above the shipper's ceiling by this factor before the
#: price score bottoms out; real negotiations rarely die at exactly budget_max.
PRICE_TOLERANCE: float = 1.15

#: Completed trips beyond this count add no further reliability credit.
RELIABILITY_TRIP_CEILING: int = 50

#: Split of the reliability score between star rating and delivered volume.
RELIABILITY_RATING_SHARE: float = 0.7
RELIABILITY_VOLUME_SHARE: float = 0.3

#: Laplace smoothing for cargo affinity, so one lucky delivery does not read as
#: deep specialisation: (n_same + 1) / (n_total + AFFINITY_PRIOR).
AFFINITY_PRIOR: float = 3.0

#: Bonus applied to trucks already deadheading home — the whole thesis.
RETURNING_EMPTY_MULTIPLIER: float = 1.25


@dataclass(frozen=True)
class MatchWeights:
    """Relative importance of each scoring component. Must sum to 1.0."""

    proximity: float = 0.28       # closer truck = less deadhead
    backhaul: float = 0.20        # the differentiator
    price_fit: float = 0.18       # carrier cost vs shipper budget
    reliability: float = 0.14     # rating + completed trips
    capacity_fit: float = 0.12    # penalise hauling 2 t in a 40 t truck
    cargo_affinity: float = 0.08  # carrier's history with this cargo type

    def validate(self) -> None:
        """Raise if the weights do not form a convex combination.

        Without this, `total_score` silently stops being a value in [0, 1] and
        every number on the match screen becomes meaningless.
        """
        total = sum(astuple(self))
        if abs(total - 1.0) >= 1e-6:
            raise ValueError(f"MatchWeights must sum to 1.0, got {total!r}")
        for name, value in self.as_dict().items():
            if value < 0.0:
                raise ValueError(f"weight {name!r} must be non-negative, got {value!r}")

    def as_dict(self) -> dict[str, float]:
        """Component name -> weight, in declaration order."""
        return {
            "proximity": self.proximity,
            "backhaul": self.backhaul,
            "price_fit": self.price_fit,
            "reliability": self.reliability,
            "capacity_fit": self.capacity_fit,
            "cargo_affinity": self.cargo_affinity,
        }

    def weights_hash(self) -> str:
        """Stable 12-char digest for Redis cache keys.

        Uses sha256 rather than `hash()`, whose randomised seed would change
        between worker processes and silently defeat the cache.
        """
        payload = ":".join(f"{name}={value:.6f}" for name, value in self.as_dict().items())
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]

    def rebalanced(self, **overrides: float) -> MatchWeights:
        """A copy with some weights overridden and the rest scaled to re-sum to 1.

        Used by the tuning UI so a judge can drag the backhaul weight up and
        watch the ranking change without producing invalid totals.
        """
        updated = replace(self, **overrides)
        fixed = sum(overrides.values())
        if fixed > 1.0:
            raise ValueError("overridden weights already exceed 1.0")

        remaining = {k: v for k, v in updated.as_dict().items() if k not in overrides}
        remaining_total = sum(remaining.values())
        if remaining_total == 0.0:
            raise ValueError("cannot rebalance when all remaining weights are zero")

        scale = (1.0 - fixed) / remaining_total
        scaled = {name: value * scale for name, value in remaining.items()}
        return replace(updated, **scaled)


#: The production weighting. Anything else has to justify itself on stage.
DEFAULT_WEIGHTS = MatchWeights()
DEFAULT_WEIGHTS.validate()
