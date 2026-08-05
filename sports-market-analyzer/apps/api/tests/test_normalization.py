from decimal import Decimal

import pytest

from app.normalization import canonical_line, normalize_market


@pytest.mark.parametrize(
    ("alias", "canonical"),
    [
        ("h2h", "1x2"),
        ("1X2", "1x2"),
        ("DNB", "draw_no_bet"),
        ("double chance", "double_chance"),
        ("over/under", "totals"),
        ("both teams to score", "btts"),
        ("AH", "asian_handicap"),
    ],
)
def test_football_aliases(alias: str, canonical: str) -> None:
    line = "2.500" if canonical == "totals" else "-0.500" if canonical == "asian_handicap" else None
    result = normalize_market("football", alias, line=line)
    assert result.market_type == canonical


def test_lines_are_canonical_and_required_only_for_line_markets() -> None:
    assert canonical_line("-0.500") == Decimal("-0.5")
    assert canonical_line("-0.000") == Decimal("0")
    with pytest.raises(ValueError, match="requires an explicit line"):
        normalize_market("tennis", "game total")
    with pytest.raises(ValueError, match="does not use a line"):
        normalize_market("tennis", "h2h", line=1.5)


@pytest.mark.parametrize(
    ("alias", "canonical", "line"),
    [
        ("match winner", "h2h", None),
        ("games handicap", "game_spread", -2.5),
        ("total games", "game_total", 22.5),
    ],
)
def test_tennis_markets(alias: str, canonical: str, line: float | None) -> None:
    result = normalize_market("tennis", alias, line=line)
    assert result.market_type == canonical


def test_tennis_set_spread_requires_declared_compatible_settlement_rules() -> None:
    with pytest.raises(ValueError, match="retirement_rule"):
        normalize_market("tennis", "set spread", line=-1.5)

    void = normalize_market(
        "tennis",
        "set spread",
        line=-1.5,
        settlement_rules={"retirement_rule": "void", "walkover_void": True},
    )
    settle_if_decided = normalize_market(
        "tennis",
        "set spread",
        line=-1.5,
        settlement_rules={"retirement_rule": "settle if decided", "walkover_void": True},
    )
    assert void.identity != settle_if_decided.identity


@pytest.mark.parametrize("market", ["moneyline", "spread", "total"])
def test_basketball_requires_explicit_overtime_rule(market: str) -> None:
    line = None if market == "moneyline" else 4.5
    with pytest.raises(ValueError, match="overtime_included"):
        normalize_market("basketball", market, line=line)

    result = normalize_market(
        "basketball", market, line=line, settlement_rules={"overtime_included": True}
    )
    assert ("overtime_included", True) in result.settlement_rules


@pytest.mark.parametrize("market", ["moneyline", "run line", "total"])
def test_baseball_requires_pitcher_and_extra_innings_rules(market: str) -> None:
    line = None if market == "moneyline" else 1.5
    with pytest.raises(ValueError, match="action or listed_pitcher"):
        normalize_market(
            "baseball",
            market,
            line=line,
            settlement_rules={"extra_innings_included": True},
        )

    result = normalize_market(
        "baseball",
        market,
        line=line,
        settlement_rules={
            "action": True,
            "listed_pitcher": False,
            "extra_innings_included": True,
        },
    )
    assert ("pitcher_rule", "action") in result.settlement_rules
    assert ("extra_innings_included", True) in result.settlement_rules


def test_incompatible_or_unsupported_rules_are_not_guessed() -> None:
    with pytest.raises(ValueError, match="exactly one"):
        normalize_market(
            "baseball",
            "moneyline",
            settlement_rules={
                "action": True,
                "listed_pitcher": True,
                "extra_innings_included": True,
            },
        )
    with pytest.raises(ValueError, match="incompatible"):
        normalize_market(
            "baseball",
            "moneyline",
            settlement_rules={
                "pitcher_rule": "action",
                "action": False,
                "listed_pitcher": True,
                "extra_innings_included": True,
            },
        )
    with pytest.raises(ValueError, match="unsupported"):
        normalize_market("football", "qualify")
