from app.services.quote_identity import (
    normalized_decimal_odds,
    quote_changed,
    quote_fingerprint,
)


def test_fingerprint_is_stable_at_persisted_four_decimal_precision() -> None:
    first = quote_fingerprint("2.10001", False)
    equivalent = quote_fingerprint("2.10004", False)

    assert first == equivalent
    assert not quote_changed(first, "2.10004", False)
    assert normalized_decimal_odds("2.10005").as_tuple().exponent == -4
    assert quote_fingerprint("2.10005", False) == quote_fingerprint("2.1001", False)
    assert quote_fingerprint("2.10005", False) != first


def test_odds_or_suspension_changes_quote_identity() -> None:
    fingerprint = quote_fingerprint("2.1000", False)

    assert quote_changed(fingerprint, "2.1001", False)
    assert quote_changed(fingerprint, "2.1000", True)
    assert quote_changed(None, "2.1000", False)
