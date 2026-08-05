"""Pure probability, value, outlier, and arbitrage calculations.

These functions only describe market mathematics. They never place or recommend bets.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class ConsensusResult:
    """Leave-one-bookmaker-out probability and the peer values used to calculate it."""

    probability: float
    peer_probabilities: tuple[float, ...]


@dataclass(frozen=True)
class ValueResult:
    """Expected value and probability edge for one offered price."""

    expected_value: float
    edge: float


def _validated_odds(decimal_odds: float) -> float:
    odds = float(decimal_odds)
    if not math.isfinite(odds) or odds <= 1.0:
        raise ValueError("decimal odds must be finite and greater than 1")
    return odds


def _validated_probability(probability: float, *, name: str) -> float:
    value = float(probability)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and between 0 and 1")
    return value


def implied_probability(decimal_odds: float) -> float:
    """Return the raw implied probability for valid decimal odds."""
    return 1.0 / _validated_odds(decimal_odds)


def proportional_no_vig_normalization[OutcomeKey: Hashable](
    decimal_odds_by_outcome: Mapping[OutcomeKey, float],
) -> dict[OutcomeKey, float]:
    """Remove overround proportionally; returned probabilities sum to one."""
    if not decimal_odds_by_outcome:
        raise ValueError("at least one outcome is required")
    implied = {
        outcome: implied_probability(decimal_odds)
        for outcome, decimal_odds in decimal_odds_by_outcome.items()
    }
    overround = math.fsum(implied.values())
    return {outcome: probability / overround for outcome, probability in implied.items()}


def leave_one_bookmaker_out_consensus[BookmakerKey: Hashable, OutcomeKey: Hashable](
    probabilities_by_bookmaker: Mapping[BookmakerKey, Mapping[OutcomeKey, float]],
    *,
    evaluated_bookmaker: BookmakerKey,
    outcome: OutcomeKey,
) -> ConsensusResult:
    """Average an outcome's probabilities while excluding the evaluated bookmaker."""
    peers = tuple(
        _validated_probability(probabilities[outcome], name="peer probability")
        for bookmaker, probabilities in probabilities_by_bookmaker.items()
        if bookmaker != evaluated_bookmaker and outcome in probabilities
    )
    return ConsensusResult(
        probability=statistics.fmean(peers) if peers else 0.0,
        peer_probabilities=peers,
    )


def expected_value_and_edge(decimal_odds: float, consensus_probability: float) -> ValueResult:
    """Calculate unit-stake expected value and edge over the raw implied probability."""
    odds = _validated_odds(decimal_odds)
    consensus = _validated_probability(consensus_probability, name="consensus probability")
    return ValueResult(
        expected_value=consensus * odds - 1.0,
        edge=consensus - implied_probability(odds),
    )


def is_robust_odds_outlier(
    decimal_odds: float,
    comparison_odds: Sequence[float],
    *,
    relative_threshold: float = 0.15,
) -> bool:
    """Return true only when odds differ by more than the threshold from the median."""
    odds = _validated_odds(decimal_odds)
    if not comparison_odds:
        raise ValueError("at least one comparison price is required")
    threshold = float(relative_threshold)
    if not math.isfinite(threshold) or threshold < 0:
        raise ValueError("relative threshold must be finite and non-negative")
    median_odds = statistics.median(_validated_odds(item) for item in comparison_odds)
    return abs(odds - median_odds) / median_odds > threshold


def arbitrage_implied_probability_sum(decimal_odds: Sequence[float]) -> float:
    """Return the sum of best-price implied probabilities across all outcomes."""
    if len(decimal_odds) < 2:
        raise ValueError("at least two outcome prices are required")
    return math.fsum(implied_probability(odds) for odds in decimal_odds)


def is_arbitrage(decimal_odds: Sequence[float]) -> bool:
    """Detect a theoretical decimal-odds arbitrage before costs or limits."""
    return arbitrage_implied_probability_sum(decimal_odds) < 1.0


def theoretical_return(decimal_odds: Sequence[float], total_stake: float) -> float:
    """Return the equalized gross payout for a dutched total stake."""
    stake = float(total_stake)
    if not math.isfinite(stake) or stake <= 0:
        raise ValueError("total stake must be finite and greater than 0")
    return stake / arbitrage_implied_probability_sum(decimal_odds)


def arbitrage_stake_distribution(
    decimal_odds: Sequence[float], total_stake: float
) -> tuple[float, ...]:
    """Distribute a stake to equalize theoretical payout; this does not execute bets."""
    odds = tuple(_validated_odds(item) for item in decimal_odds)
    stake = float(total_stake)
    if not math.isfinite(stake) or stake <= 0:
        raise ValueError("total stake must be finite and greater than 0")
    implied_sum = arbitrage_implied_probability_sum(odds)
    stakes = [stake * implied_probability(item) / implied_sum for item in odds]
    # Reconcile floating-point residue while keeping equal payouts within machine tolerance.
    stakes[-1] += stake - math.fsum(stakes)
    return tuple(stakes)
