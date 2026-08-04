"""Pure canonical market and settlement-rule normalization."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any


@dataclass(frozen=True)
class CanonicalMarket:
    """Provider-independent market identity safe for consensus grouping."""

    sport: str
    market_type: str
    line: Decimal | None
    settlement_rules: tuple[tuple[str, str | bool], ...]

    @property
    def identity(self) -> tuple[object, ...]:
        return (self.sport, self.market_type, self.line, self.settlement_rules)


_ALIASES: dict[str, dict[str, str]] = {
    "football": {
        "1x2": "1x2",
        "h2h": "1x2",
        "three_way": "1x2",
        "three_way_moneyline": "1x2",
        "dnb": "draw_no_bet",
        "draw_no_bet": "draw_no_bet",
        "double_chance": "double_chance",
        "dc": "double_chance",
        "total": "totals",
        "totals": "totals",
        "over_under": "totals",
        "btts": "btts",
        "both_teams_to_score": "btts",
        "asian_handicap": "asian_handicap",
        "ah": "asian_handicap",
    },
    "tennis": {
        "h2h": "h2h",
        "moneyline": "h2h",
        "match_winner": "h2h",
        "game_spread": "game_spread",
        "games_handicap": "game_spread",
        "game_total": "game_total",
        "total_games": "game_total",
        "set_spread": "set_spread",
        "sets_handicap": "set_spread",
    },
    "basketball": {
        "h2h": "moneyline",
        "moneyline": "moneyline",
        "match_winner": "moneyline",
        "spread": "spread",
        "handicap": "spread",
        "total": "total",
        "totals": "total",
        "over_under": "total",
    },
    "baseball": {
        "h2h": "moneyline",
        "moneyline": "moneyline",
        "match_winner": "moneyline",
        "run_line": "run_line",
        "runline": "run_line",
        "total": "total",
        "totals": "total",
        "over_under": "total",
    },
}

_LINE_MARKETS = {
    ("football", "totals"),
    ("football", "asian_handicap"),
    ("tennis", "game_spread"),
    ("tennis", "game_total"),
    ("tennis", "set_spread"),
    ("basketball", "spread"),
    ("basketball", "total"),
    ("baseball", "run_line"),
    ("baseball", "total"),
}


def _key(value: str) -> str:
    return "_".join(value.casefold().replace("-", " ").replace("/", " ").split())


def canonical_line(line: Decimal | float | int | str | None) -> Decimal | None:
    """Normalize a finite market line without changing its sign or meaning."""
    if line is None:
        return None
    try:
        result = Decimal(str(line))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("market line must be numeric") from exc
    if not result.is_finite():
        raise ValueError("market line must be finite")
    if result == 0:
        return Decimal("0")
    return result.normalize()


def _primitive_rules(rules: Mapping[str, Any]) -> tuple[tuple[str, str | bool], ...]:
    normalized: list[tuple[str, str | bool]] = []
    for raw_key, raw_value in rules.items():
        key = _key(raw_key)
        if isinstance(raw_value, bool):
            value: str | bool = raw_value
        elif isinstance(raw_value, str) and raw_value.strip():
            value = _key(raw_value)
        else:
            raise ValueError(f"settlement rule {raw_key!r} must be a non-empty string or boolean")
        normalized.append((key, value))
    return tuple(sorted(normalized))


def _require_boolean(rules: Mapping[str, Any], key: str) -> bool:
    if key not in rules or not isinstance(rules[key], bool):
        raise ValueError(f"{key} must be explicitly declared as a boolean")
    return rules[key]


def _baseball_pitcher_rule(rules: Mapping[str, Any]) -> str:
    declared = rules.get("pitcher_rule")
    if declared is not None:
        value = _key(declared) if isinstance(declared, str) else ""
        if value not in {"action", "listed_pitcher"}:
            raise ValueError("pitcher_rule must be 'action' or 'listed_pitcher'")
        boolean_keys_present = "action" in rules or "listed_pitcher" in rules
        if boolean_keys_present:
            action = rules.get("action")
            listed = rules.get("listed_pitcher")
            if not isinstance(action, bool) or not isinstance(listed, bool) or action == listed:
                raise ValueError("mixed pitcher rules must explicitly declare exactly one form")
            boolean_value = "action" if action else "listed_pitcher"
            if boolean_value != value:
                raise ValueError("mixed pitcher rule declarations are incompatible")
        return value
    action = rules.get("action")
    listed = rules.get("listed_pitcher")
    if not isinstance(action, bool) or not isinstance(listed, bool) or action == listed:
        raise ValueError("declare exactly one of action or listed_pitcher")
    return "action" if action else "listed_pitcher"


def normalize_market(
    sport: str,
    market: str,
    *,
    line: Decimal | float | int | str | None = None,
    settlement_rules: Mapping[str, Any] | None = None,
) -> CanonicalMarket:
    """Normalize aliases and reject absent or ambiguous sport settlement declarations."""
    sport_key = _key(sport)
    market_key = _key(market)
    try:
        market_type = _ALIASES[sport_key][market_key]
    except KeyError as exc:
        raise ValueError(f"unsupported {sport_key or 'sport'} market: {market}") from exc

    normalized_line = canonical_line(line)
    requires_line = (sport_key, market_type) in _LINE_MARKETS
    if requires_line and normalized_line is None:
        raise ValueError(f"{sport_key} {market_type} requires an explicit line")
    if not requires_line and normalized_line is not None:
        raise ValueError(f"{sport_key} {market_type} does not use a line")

    rules = dict(settlement_rules or {})
    canonical_rules: dict[str, str | bool] = {}
    if sport_key == "tennis" and market_type == "set_spread":
        retirement_rule = rules.get("retirement_rule")
        if not isinstance(retirement_rule, str) or not retirement_rule.strip():
            raise ValueError("tennis set spread requires an explicit retirement_rule")
        canonical_rules["retirement_rule"] = _key(retirement_rule)
        if "walkover_void" in rules:
            canonical_rules["walkover_void"] = _require_boolean(rules, "walkover_void")
    elif sport_key == "basketball":
        canonical_rules["overtime_included"] = _require_boolean(rules, "overtime_included")
    elif sport_key == "baseball":
        canonical_rules["pitcher_rule"] = _baseball_pitcher_rule(rules)
        canonical_rules["extra_innings_included"] = _require_boolean(
            rules, "extra_innings_included"
        )
    else:
        canonical_rules.update(dict(_primitive_rules(rules)))

    return CanonicalMarket(
        sport=sport_key,
        market_type=market_type,
        line=normalized_line,
        settlement_rules=_primitive_rules(canonical_rules),
    )
