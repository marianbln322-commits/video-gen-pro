"""Pure quote identity and change-detection helpers."""

import hashlib
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

_ODDS_QUANTUM = Decimal("0.0001")


def normalized_decimal_odds(decimal_odds: Decimal | float | str) -> Decimal:
    """Match PostgreSQL NUMERIC(10, 4) rounding before persistence and hashing."""
    odds = Decimal(str(decimal_odds))
    if not odds.is_finite() or odds <= 1:
        raise ValueError("decimal odds must be finite and greater than 1")
    try:
        return odds.quantize(_ODDS_QUANTUM, rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise ValueError("decimal odds exceed supported precision") from exc


def quote_fingerprint(decimal_odds: Decimal | float | str, suspended: bool) -> str:
    """Fingerprint the canonical persisted quote fields at four-decimal precision."""
    odds = normalized_decimal_odds(decimal_odds)
    if not isinstance(suspended, bool):
        raise TypeError("suspended must be a boolean")
    return hashlib.sha256(f"{odds:.4f}|{suspended}".encode()).hexdigest()


def quote_changed(
    previous_fingerprint: str | None,
    decimal_odds: Decimal | float | str,
    suspended: bool,
) -> bool:
    """Return whether a quote differs from the latest stored fingerprint."""
    return previous_fingerprint != quote_fingerprint(decimal_odds, suspended)
