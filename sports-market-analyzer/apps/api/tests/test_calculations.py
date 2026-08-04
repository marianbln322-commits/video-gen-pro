import math

import pytest

from app.analysis.calculations import (
    arbitrage_implied_probability_sum,
    arbitrage_stake_distribution,
    expected_value_and_edge,
    implied_probability,
    is_arbitrage,
    is_robust_odds_outlier,
    leave_one_bookmaker_out_consensus,
    proportional_no_vig_normalization,
    theoretical_return,
)


def test_proportional_no_vig_probabilities_sum_to_one() -> None:
    probabilities = proportional_no_vig_normalization(
        {"home": 2.10, "draw": 3.40, "away": 3.60}
    )

    assert math.fsum(probabilities.values()) == pytest.approx(1.0)
    assert probabilities["home"] > probabilities["away"]


@pytest.mark.parametrize("odds", [1, 0, -2, float("nan"), float("inf")])
def test_decimal_odds_must_be_finite_and_greater_than_one(odds: float) -> None:
    with pytest.raises(ValueError, match="greater than 1"):
        implied_probability(odds)


def test_leave_one_out_consensus_excludes_the_evaluated_bookmaker() -> None:
    result = leave_one_bookmaker_out_consensus(
        {
            "evaluated": {"home": 0.90},
            "peer-a": {"home": 0.40},
            "peer-b": {"home": 0.60},
        },
        evaluated_bookmaker="evaluated",
        outcome="home",
    )

    assert result.peer_probabilities == (0.40, 0.60)
    assert result.probability == pytest.approx(0.50)


def test_expected_value_and_edge() -> None:
    result = expected_value_and_edge(2.20, 0.50)

    assert result.expected_value == pytest.approx(0.10)
    assert result.edge == pytest.approx(0.50 - 1 / 2.20)


def test_outlier_rule_is_strictly_greater_than_fifteen_percent_of_median() -> None:
    assert not is_robust_odds_outlier(2.30, [2.00, 2.00, 2.30])
    assert is_robust_odds_outlier(2.31, [2.00, 2.00, 2.31])


def test_arbitrage_detection_return_and_equalized_stakes() -> None:
    odds = [2.10, 2.10]
    stakes = arbitrage_stake_distribution(odds, 100.0)
    payouts = [stake * price for stake, price in zip(stakes, odds, strict=True)]

    assert is_arbitrage(odds)
    assert arbitrage_implied_probability_sum(odds) < 1
    assert math.fsum(stakes) == pytest.approx(100.0, abs=1e-12)
    assert max(payouts) - min(payouts) < 1e-10
    assert payouts[0] == pytest.approx(theoretical_return(odds, 100.0))


def test_non_arbitrage_and_invalid_total_stake() -> None:
    assert not is_arbitrage([1.90, 1.90])
    with pytest.raises(ValueError, match="total stake"):
        arbitrage_stake_distribution([2.10, 2.10], 0)
