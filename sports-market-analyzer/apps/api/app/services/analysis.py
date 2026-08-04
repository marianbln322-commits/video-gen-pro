"""Bookmaker-independent value analysis with explicit hard filters."""

import statistics
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import and_, func, select, update
from sqlalchemy.orm import Session

from app.analysis.calculations import (
    expected_value_and_edge,
    implied_probability,
    is_robust_odds_outlier,
    leave_one_bookmaker_out_consensus,
    proportional_no_vig_normalization,
)
from app.core.config import Settings, get_settings
from app.core.timezones import snapshot_age_seconds
from app.models import (
    AnalysisResult,
    Bookmaker,
    Event,
    Market,
    OddsSnapshot,
    Opportunity,
    Selection,
)


def _latest_rows(session: Session):
    latest = (
        select(
            OddsSnapshot.selection_id.label("selection_id"),
            func.max(OddsSnapshot.last_seen_at).label("last_seen_at"),
        )
        .group_by(OddsSnapshot.selection_id)
        .subquery()
    )
    return session.execute(
        select(OddsSnapshot, Selection, Market, Bookmaker, Event)
        .join(
            latest,
            and_(
                latest.c.selection_id == OddsSnapshot.selection_id,
                latest.c.last_seen_at == OddsSnapshot.last_seen_at,
            ),
        )
        .join(Selection, Selection.id == OddsSnapshot.selection_id)
        .join(Market, Market.id == Selection.market_id)
        .join(Bookmaker, Bookmaker.id == Market.bookmaker_id)
        .join(Event, Event.id == Market.event_id)
    ).all()


def _group_key(row) -> tuple[Any, ...]:
    market = row[2]
    return (
        market.event_id,
        market.market_type,
        market.period,
        market.settlement_scope,
        str(market.line) if market.line is not None else None,
    )


def _score(
    *,
    ev: float,
    age_seconds: float,
    candidate_probabilities: list[float],
    book_count: int,
    settings: Settings,
) -> tuple[float, dict[str, Any]]:
    value = min(100.0, max(0.0, ev / 0.10 * 100))
    freshness = min(
        100.0,
        max(0.0, 100 * (1 - age_seconds / settings.standard_feed_max_age_seconds)),
    )
    spread = statistics.pstdev(candidate_probabilities) if len(candidate_probabilities) > 1 else 0
    agreement = min(100.0, max(0.0, 100 * (1 - spread / 0.08)))
    coverage = min(100.0, book_count / settings.high_confidence_bookmakers * 100)
    components = {
        "value": round(value, 2),
        "freshness": round(freshness, 2),
        "agreement": round(agreement, 2),
        "coverage": round(coverage, 2),
        "weights": {
            "value": settings.score_value_weight,
            "freshness": settings.score_freshness_weight,
            "agreement": settings.score_agreement_weight,
            "coverage": settings.score_coverage_weight,
            "liquidity": 0.0,
        },
        "note": (
            "Liquidity is unavailable; its weight is redistributed to freshness, "
            "agreement, and coverage."
        ),
    }
    score = (
        value * settings.score_value_weight
        + freshness * settings.score_freshness_weight
        + agreement * settings.score_agreement_weight
        + coverage * settings.score_coverage_weight
    )
    return round(score, 2), components


def _upsert_result(
    session: Session,
    snapshot: OddsSnapshot,
    *,
    consensus: float,
    implied: float,
    no_vig: float,
    ev: float,
    edge: float,
    score: float,
    eligible: bool,
    review_required: bool,
    quarantined: bool,
    reasons: list[str],
    components: dict[str, Any],
    analyzed_at: datetime,
) -> AnalysisResult:
    result = session.scalar(
        select(AnalysisResult).where(AnalysisResult.odds_snapshot_id == snapshot.id)
    )
    values = {
        "consensus_probability": Decimal(str(round(consensus, 8))),
        "implied_probability": Decimal(str(round(implied, 8))),
        "no_vig_probability": Decimal(str(round(no_vig, 8))),
        "expected_value": Decimal(str(round(ev, 8))),
        "edge": Decimal(str(round(edge, 8))),
        "score": Decimal(str(score)),
        "eligible": eligible,
        "review_required": review_required,
        "quarantined": quarantined,
        "reasons": reasons,
        "score_components": components,
        "analyzed_at": analyzed_at,
    }
    if result is None:
        result = AnalysisResult(odds_snapshot_id=snapshot.id, **values)
        session.add(result)
        session.flush()
    else:
        for key, value in values.items():
            setattr(result, key, value)
    return result


def analyze_latest(session: Session, *, now: datetime | None = None) -> dict[str, int]:
    """Analyze current complete markets and replace the active opportunity projection."""
    settings = get_settings()
    analyzed_at = (now or datetime.now(UTC)).astimezone(UTC)
    rows = _latest_rows(session)
    groups: dict[tuple[Any, ...], list[Any]] = defaultdict(list)
    for row in rows:
        groups[_group_key(row)].append(row)

    session.execute(
        update(Opportunity).where(Opportunity.status == "active").values(status="expired")
    )
    analyzed = eligible_count = quarantined_count = 0

    for group_rows in groups.values():
        by_market: dict[Any, list[Any]] = defaultdict(list)
        for row in group_rows:
            by_market[row[2].id].append(row)
        book_count = len({row[3].id for row in group_rows})
        key_sets = [{item[1].key for item in market_rows} for market_rows in by_market.values()]
        complete = bool(key_sets) and len(by_market) == book_count and all(
            keys == key_sets[0] and len(keys) >= 2 for keys in key_sets
        )
        mutually_exclusive = all(
            market_rows[0][2].metadata_json.get("mutually_exclusive", True)
            for market_rows in by_market.values()
        )

        normalized_by_book: dict[Any, dict[str, float]] = {}
        for market_rows in by_market.values():
            bookmaker_id = market_rows[0][3].id
            normalized_by_book[bookmaker_id] = proportional_no_vig_normalization(
                {item[1].key: float(item[0].decimal_odds) for item in market_rows}
            )

        for row in group_rows:
            snapshot, selection, _market, bookmaker, event = row
            reasons: list[str] = []
            age = snapshot_age_seconds(
                now=analyzed_at, provider_timestamp=snapshot.provider_timestamp
            )
            odds = float(snapshot.decimal_odds)
            implied = implied_probability(odds)
            no_vig = normalized_by_book.get(bookmaker.id, {}).get(selection.key, implied)
            consensus_result = leave_one_bookmaker_out_consensus(
                normalized_by_book,
                evaluated_bookmaker=bookmaker.id,
                outcome=selection.key,
            )
            consensus = consensus_result.probability
            peer_probabilities = list(consensus_result.peer_probabilities)
            if consensus:
                value = expected_value_and_edge(odds, consensus)
                ev, edge = value.expected_value, value.edge
            else:
                ev = edge = -1.0
            candidate_odds = [
                float(item[0].decimal_odds) for item in group_rows if item[1].key == selection.key
            ]
            outlier = is_robust_odds_outlier(odds, candidate_odds)
            quarantined = outlier

            if event.status != "upcoming":
                reasons.append("event_not_upcoming")
            stop_before = timedelta(seconds=settings.stop_recommendations_before_seconds)
            if event.starts_at <= analyzed_at + stop_before:
                reasons.append("event_starts_too_soon")
            if age > settings.standard_feed_max_age_seconds:
                reasons.append("stale_snapshot")
            if book_count < settings.min_bookmakers:
                reasons.append("insufficient_bookmakers")
            if not complete or not mutually_exclusive:
                reasons.append("incomplete_or_nonexclusive_market")
            if snapshot.suspended:
                reasons.append("suspended")
            if float(event.mapping_confidence) < settings.min_mapping_confidence:
                reasons.append("low_mapping_confidence")
            if not settings.min_odds <= float(snapshot.decimal_odds) <= settings.max_odds:
                reasons.append("odds_out_of_range")
            if outlier:
                reasons.append("single_provider_outlier_unconfirmed")
            if ev < settings.min_ev:
                reasons.append("ev_below_minimum")
            if edge < settings.min_edge:
                reasons.append("edge_below_minimum")

            score, components = _score(
                ev=ev,
                age_seconds=age,
                candidate_probabilities=peer_probabilities,
                book_count=book_count,
                settings=settings,
            )
            if score < settings.min_opportunity_score:
                reasons.append("score_below_minimum")
            review_required = ev > 0.08
            if ev > 0.10:
                reasons.append("ev_above_promotion_cap")
            eligible = not reasons
            result = _upsert_result(
                session,
                snapshot,
                consensus=consensus,
                implied=implied,
                no_vig=no_vig,
                ev=ev,
                edge=edge,
                score=score,
                eligible=eligible,
                review_required=review_required,
                quarantined=quarantined,
                reasons=reasons,
                components=components,
                analyzed_at=analyzed_at,
            )
            analyzed += 1
            quarantined_count += int(quarantined)
            if eligible:
                eligible_count += 1
                opportunity = session.scalar(
                    select(Opportunity).where(Opportunity.analysis_result_id == result.id)
                )
                if opportunity is None:
                    opportunity = Opportunity(
                        analysis_result_id=result.id,
                        event_id=event.id,
                        selection_id=selection.id,
                        odds_snapshot_id=snapshot.id,
                        status="active",
                        review_required=review_required,
                        expires_at=min(
                            event.starts_at - stop_before,
                            snapshot.provider_timestamp
                            + timedelta(seconds=settings.standard_feed_max_age_seconds),
                        ),
                    )
                    session.add(opportunity)
                else:
                    opportunity.status = "active"
                    opportunity.review_required = review_required
                    opportunity.expires_at = min(
                        event.starts_at - stop_before,
                        snapshot.provider_timestamp
                        + timedelta(seconds=settings.standard_feed_max_age_seconds),
                    )
    session.commit()
    return {
        "markets": len(groups),
        "selections_analyzed": analyzed,
        "opportunities": eligible_count,
        "quarantined": quarantined_count,
    }
