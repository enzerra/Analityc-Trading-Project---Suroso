"""Point-in-time rankings using the existing 3.1.5 rules and DTW scorer."""

from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import date
from fractions import Fraction
from statistics import mean, median
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

import numpy as np
from pydantic import BaseModel, FiniteFloat, model_validator

from app.engine.evaluate import Match, Totals, evaluate, stats
from app.engine.matching import Signal, normalize, score_batch
from app.engine.presets import METHOD_PROFILES, find_rules
from app.engine.rules import Evidence
from app.onchain import Report
from app.schemas import DAY, Direction

WINDOW = 38
HISTORY_DAYS = 1461
MATCH_THRESHOLD = 85
MIN_SAMPLE = 10
REFERENCE_DAYS = 520
MIN_REFERENCE_WINDOWS = 8
NEAREST = 3
PROFILE = METHOD_PROFILES["3.1.5"]
Horizon = Literal[7, 14, 30]
METHODS: dict[str, Direction] = {
    "support_bounce": "bullish",
    "resistance_rejection": "bearish",
    "resistance_breakout": "bullish",
    "support_breakdown": "bearish",
    "bullish_retest": "bullish",
    "bullish_pin_bar": "bullish",
    "bearish_pin_bar": "bearish",
}
PATTERN_IDS = {name: uuid5(NAMESPACE_URL, f"backsketch/aggregator/{name}") for name in METHODS}


class Candle(BaseModel, frozen=True):
    date: date
    open: FiniteFloat
    high: FiniteFloat
    low: FiniteFloat
    close: FiniteFloat

    @model_validator(mode="after")
    def validate_bounds(self):
        if (
            not 0
            < self.low
            <= min(self.open, self.close)
            <= max(self.open, self.close)
            <= self.high
        ):
            raise ValueError("Invalid OHLC bounds")
        return self


class Fact(BaseModel):
    id: str
    text: str
    date: date


class ShapeComparison(BaseModel):
    baseline: float
    points_above_baseline: float
    reference_windows: int


class Recommendation(BaseModel):
    method_id: str
    name: str
    direction: Direction
    similarity: float
    totals: Totals
    small_sample: bool
    evidence: list[Fact]
    detected: bool = True
    shape_comparison: ShapeComparison | None = None
    onchain: Report | None = None


def rule_evidence(bars: list[Candle], method_id: str) -> Evidence | None:
    return next(
        (e for _, _, e in find_rules(bars, method_id, PROFILE, {bars[-1].date}, lambda: None)),
        None,
    )


def historical_bars(bars: list[Candle], as_of: date) -> list[Candle]:
    cutoff = as_of - WINDOW * DAY
    return [bar for bar in bars if as_of - HISTORY_DAYS * DAY <= bar.date <= cutoff]


def complete_positions(bars: list[Candle]) -> list[int]:
    return [
        start
        for start in range(len(bars) - WINDOW + 1)
        if bars[start + WINDOW - 1].date - bars[start].date == (WINDOW - 1) * DAY
    ]


def historical_match(history, position, method_id, evidence, similarity, prices, cutoff, horizon):
    last = history[position + WINDOW - 1]
    signal = Signal(
        pattern_id=PATTERN_IDS[method_id],
        direction=METHODS[method_id],
        start_date=history[position].date,
        confirmation_date=last.date,
        confirmation_price=last.close,
        score=similarity,
        evidence=evidence,
    )
    return evaluate(signal, prices, cutoff, horizon, 0)


def evidence_facts(evidence: Evidence, bar: Candle) -> list[Fact]:
    def money(value):
        return f"USD {value:.2f}"

    facts = [Fact(id="rule", date=bar.date, text=evidence.reason)]
    if evidence.zone:
        zone = evidence.zone
        position = "above" if bar.close > zone.upper else "below"
        facts.append(
            Fact(
                id="zone",
                date=bar.date,
                text=f"The latest price of {money(bar.close)} is {position} the zone at "
                f"{money(zone.lower)}–{money(zone.upper)}.",
            )
        )
    if evidence.breakout_date:
        facts.append(
            Fact(
                id="breakout",
                date=evidence.breakout_date,
                text=f"The initial breakout occurred on {evidence.breakout_date:%d-%m-%Y} UTC.",
            )
        )
    for i, pivot in enumerate(evidence.pivots):
        kind = "Peak" if pivot.kind == "peak" else "Trough"
        facts.append(
            Fact(
                id=f"pivot_{i}",
                date=pivot.date,
                text=f"{kind} on {pivot.date:%d-%m-%Y} UTC at {money(pivot.price)}.",
            )
        )
    if not evidence.zone and evidence.candles and (size := evidence.candles[-1]).span:
        side, wick = max(("upper", size.upper_wick), ("lower", size.lower_wick), key=lambda x: x[1])
        facts.append(
            Fact(
                id="wick",
                date=bar.date,
                text=f"The {side} wick spans {100 * wick / size.span:.1f}% of the candle range.",
            )
        )
    return facts


def rank(bars: list[Candle], as_of: date, horizon: Horizon):
    """Return ranked cards and their exact evaluated matches, using sorted unique candles."""
    query_start = as_of - (WINDOW - 1) * DAY
    query = [bar for bar in bars if query_start <= bar.date <= as_of]
    if len(query) != WINDOW:
        return [], {}
    current = {method: e for method in METHODS if (e := rule_evidence(query, method))}
    if not current:
        return [], {}
    try:
        template = normalize(range(WINDOW), [bar.close for bar in query])
    except ValueError:  # A constant close series has no comparable DTW shape.
        return [], {}

    cutoff = query_start - DAY
    history = historical_bars(bars, as_of)
    prices = {bar.date: bar.close for bar in history}
    positions = [
        start
        for start in complete_positions(history)
        if history[start + WINDOW - 1].date + horizon * DAY in prices
    ]
    if len(positions) < MIN_SAMPLE:
        return [], {}
    values = np.array([b.close for b in history])
    windows = np.lib.stride_tricks.sliding_window_view(values, WINDOW)[positions]
    valid, scores = score_batch(template, windows, "dtw")
    similar = [
        (positions[valid[i]], float(scores[i])) for i in np.flatnonzero(scores >= MATCH_THRESHOLD)
    ]
    recommendations = []
    matches: dict[str, list[Match]] = {}
    for method_id, evidence in current.items():
        rows = []
        for start, similarity in similar:
            window = history[start : start + WINDOW]
            found = rule_evidence(window, method_id)
            if found is None:
                continue
            rows.append(
                historical_match(
                    history, start, method_id, found, similarity, prices, cutoff, horizon
                )
            )
        if len(rows) < MIN_SAMPLE:
            continue
        matches[method_id] = sorted(rows, key=lambda row: (-row.score, row.confirmation_date))
        recommendations.append(
            Recommendation(
                method_id=method_id,
                name=method_id.replace("_", " ").title(),
                direction=METHODS[method_id],
                similarity=matches[method_id][0].score,
                totals=stats(rows, overall=True),
                small_sample=len(rows) < 30,
                evidence=evidence_facts(evidence, query[-1]),
            )
        )
    recommendations.sort(
        key=lambda r: (
            -Fraction(r.totals.correct, r.totals.evaluated),
            -r.totals.evaluated,
            -r.similarity,
            r.method_id,
        )
    )
    top = recommendations[:3]
    return top, {r.method_id: matches[r.method_id] for r in top}


def candle_shape(bar: Candle) -> tuple[float, float]:
    span = bar.high - bar.low
    if not span:
        return 0.5, 0.5
    return (bar.open - bar.low) / span, (bar.close - bar.low) / span


@dataclass
class LiveCatalog:
    bars: list[Candle]
    prices: dict[date, float]
    positions: list[int]
    windows: np.ndarray
    shapes: np.ndarray
    events: dict[str, list[tuple[int, Evidence]]]
    reference_limit: int = 0
    reference: dict[str, tuple[float, int]] = field(default_factory=dict)


def shape_scores(
    query: list[Candle], catalog: LiveCatalog, limit: int | None = None
) -> dict[int, float]:
    try:
        template = normalize(range(WINDOW), [bar.close for bar in query])
    except ValueError:
        return {}
    valid, dtw_scores = score_batch(template, catalog.windows[:limit], "dtw")
    candle_scores = 100 * (1 - np.abs(catalog.shapes[valid] - candle_shape(query[-1])).mean(axis=1))
    return {
        int(i): float(score)
        for i, score in zip(valid, 0.8 * dtw_scores + 0.2 * candle_scores, strict=True)
    }


def fit_reference(catalog: LiveCatalog, all_positions: list[int]):
    """Compare live scores and rule-negative controls against the same older patterns."""
    since = catalog.bars[-1].date - (REFERENCE_DAYS - 1) * DAY
    control_starts = [p for p in all_positions if catalog.bars[p].date >= since][::-WINDOW]
    if len(control_starts) < MIN_REFERENCE_WINDOWS:
        return
    # The final candle of every reference pattern precedes the first control window.
    limit = bisect_left(catalog.positions, control_starts[-1] - WINDOW + 1)
    templates = {
        method: [index for index, _ in events if index < limit]
        for method, events in catalog.events.items()
    }
    observed = {
        method: {catalog.positions[index] for index, _ in events}
        for method, events in catalog.events.items()
    }
    comparisons = {m: [] for m, indexes in templates.items() if len(indexes) >= NEAREST}
    if not comparisons:
        return
    for start in control_starts:
        scores = shape_scores(catalog.bars[start : start + WINDOW], catalog, limit)
        for method, values in comparisons.items():
            if start not in observed[method]:
                best = sorted((scores[i] for i in templates[method] if i in scores), reverse=True)
                if len(best) >= NEAREST:
                    values.append(mean(best[:NEAREST]))
    catalog.reference_limit = limit
    catalog.reference = {
        m: (median(values), len(values))
        for m, values in comparisons.items()
        if len(values) >= MIN_REFERENCE_WINDOWS
    }


def build_live_catalog(history: list[Candle]) -> LiveCatalog:
    """Index completed rules once. Their geometry is independent of today's ticks."""
    events = {method: [] for method in METHODS}
    all_positions = complete_positions(history)
    shapes = []
    positions = []
    for start in all_positions:
        window = history[start : start + WINDOW]
        found = {method: e for method in METHODS if (e := rule_evidence(window, method))}
        if not found:
            continue
        index = len(positions)
        positions.append(start)
        shapes.append(candle_shape(window[-1]))
        for method, evidence in found.items():
            events[method].append((index, evidence))
    windows = np.empty((0, WINDOW))
    if positions:
        values = np.array([bar.close for bar in history])
        windows = np.lib.stride_tricks.sliding_window_view(values, WINDOW)[positions]
    catalog = LiveCatalog(
        history, {b.date: b.close for b in history}, positions, windows, np.array(shapes), events
    )
    if positions:
        fit_reference(catalog, all_positions)
    return catalog


def rank_live(query: list[Candle], catalog: LiveCatalog, horizon: Horizon):
    """Rank developing patterns by resemblance; evaluate the past matches separately."""
    if len(query) != WINDOW or not catalog.positions:
        return [], {}
    current = query[-1]
    scores = shape_scores(query, catalog)
    cards = []
    matches = {}
    cutoff = query[0].date - DAY
    for method, events in catalog.events.items():
        ordered = sorted(
            ((scores[index], index, evidence) for index, evidence in events if index in scores),
            key=lambda row: (-row[0], row[1]),
        )
        if not ordered:
            continue
        nearest = ordered[:NEAREST]
        comparison = None
        if method in catalog.reference:
            reference_neighbors = [row for row in ordered if row[1] < catalog.reference_limit]
            if len(reference_neighbors) >= NEAREST:
                nearest = reference_neighbors[:NEAREST]
                baseline, count = catalog.reference[method]
                comparison = ShapeComparison(
                    baseline=baseline,
                    points_above_baseline=mean(row[0] for row in nearest) - baseline,
                    reference_windows=count,
                )
        rows = [
            historical_match(
                catalog.bars,
                catalog.positions[index],
                method,
                evidence,
                score,
                catalog.prices,
                cutoff,
                horizon,
            )
            for score, index, evidence in ordered
            if score >= MATCH_THRESHOLD
            and catalog.bars[catalog.positions[index] + WINDOW - 1].date + horizon * DAY
            in catalog.prices
        ]
        matches[method] = rows
        totals = stats(rows, overall=True)
        if len(rows) < MIN_SAMPLE:
            totals.accuracy_pct = None
        detected = rule_evidence(query, method)
        best_date = catalog.bars[catalog.positions[nearest[0][1]] + WINDOW - 1].date
        facts = [
            Fact(
                id="analogue",
                date=best_date,
                text=f"The closest historical shape occurred on {best_date:%d-%m-%Y} UTC.",
            )
        ]
        if detected:
            facts.extend(evidence_facts(detected, current))
        else:
            facts.append(
                Fact(
                    id="developing",
                    date=current.date,
                    text="The latest candle is still forming. The pattern remains a candidate.",
                )
            )
        cards.append(
            Recommendation(
                method_id=method,
                name=method.replace("_", " ").title(),
                direction=METHODS[method],
                similarity=mean(row[0] for row in nearest),
                totals=totals,
                small_sample=MIN_SAMPLE <= len(rows) < 30,
                evidence=facts,
                detected=detected is not None,
                shape_comparison=comparison,
            )
        )
    cards.sort(
        key=lambda card: (
            card.shape_comparison is None,
            -card.shape_comparison.points_above_baseline
            if card.shape_comparison
            else -card.similarity,
            card.method_id,
        )
    )
    top = cards[:NEAREST]
    return top, {card.method_id: matches[card.method_id] for card in top}
