from datetime import date
from itertools import groupby
from math import floor, inf
from statistics import median
from time import monotonic
from uuid import UUID

import numpy as np
from pydantic import BaseModel

from app.engine.presets import distinct_turns, eligible, find_rules, is_rule, lookback, prior_trend
from app.engine.rules import DoubleRules, Evidence, confirm, confirm_double
from app.engine.swings import aligned_swings
from app.errors import ApiError
from app.schemas import Direction


class Signal(BaseModel):
    pattern_id: UUID
    direction: Direction
    start_date: date
    confirmation_date: date
    confirmation_price: float
    score: float | None
    evidence: Evidence = Evidence()


class Counts(BaseModel):
    checked: int = 0
    skipped_gap: int = 0
    passed_score: int | None = 0
    eligible_days: int | None = None
    passed_rule: int = 0
    accepted: int = 0


def check_time(deadline):
    if monotonic() >= deadline:
        raise ApiError(503, "BACKTEST_TIMEOUT", "Batas waktu backtest terlampaui.")


def lengths(duration):
    return sorted({max(5, 1 + floor(duration * f + 0.5)) for f in (0.75, 0.875, 1, 1.125, 1.25)})


def normalize(times, values):
    raw = np.interp(np.linspace(0, times[-1], 32), times, values)
    span = np.ptp(raw)
    if span == 0:
        raise ValueError("Flat template after resampling")
    return (raw - raw.min()) / span


def dtw(template, windows):
    """Banded dynamic programming across a batch. Only two rows are live."""
    count, n = windows.shape
    prev = np.full((n + 1, count), np.inf)
    steps = np.zeros_like(prev, dtype=int)
    prev[0] = 0
    for i, value in enumerate(template, 1):
        current = np.full_like(prev, np.inf)
        lengths = np.zeros_like(steps)
        for j in range(max(1, i - 3), min(n, i + 3) + 1):
            # Strict comparisons preserve diagonal, vertical, horizontal tie order.
            vertical = prev[j] < prev[j - 1]
            cost = np.where(vertical, prev[j], prev[j - 1])
            length = np.where(vertical, steps[j], steps[j - 1])
            horizontal = current[j - 1] < cost
            current[j] = np.where(horizontal, current[j - 1], cost) + np.abs(
                value - windows[:, j - 1]
            )
            lengths[j] = 1 + np.where(horizontal, lengths[j - 1], length)
        prev, steps = current, lengths
    return prev[n], steps[n]


def overlap_at_least_half(a, b):
    """IoU >= 0.5 on inclusive calendar intervals, including nested windows."""
    shared = (
        min(a.confirmation_date, b.confirmation_date) - max(a.start_date, b.start_date)
    ).days + 1
    span = (
        max(a.confirmation_date, b.confirmation_date) - min(a.start_date, b.start_date)
    ).days + 1
    return 2 * shared >= span


def top_five(matches):
    """Retrospective ranking of one direction's saved matches. Never drives a signal."""
    ranked = sorted(matches, key=lambda s: (-s.score, s.start_date, s.confirmation_date))
    kept = []
    for candidate in ranked:
        if not any(overlap_at_least_half(candidate, prior) for prior in kept):
            kept.append(candidate)
            if len(kept) == 5:
                break
    return kept


def dedupe(candidates):
    def group(s):
        return s.confirmation_date, s.direction

    kept = []
    ordered = sorted(candidates, key=lambda s: (group(s), -s.score, s.start_date, s.pattern_id))
    for _, bucket in groupby(ordered, key=group):
        winner = next(bucket)
        duplicate = False
        for prior in reversed(kept):
            if (winner.confirmation_date - prior.confirmation_date).days > 3:
                break
            if winner.direction != prior.direction:
                continue
            if overlap_at_least_half(prior, winner):
                duplicate = True
                break
        if not duplicate:
            kept.append(winner)
    return kept


def score_batch(template, batch, method):
    width = batch.shape[1]
    x = np.linspace(0, width - 1, 32)
    lo = x.astype(int)
    hi = np.minimum(lo + 1, width - 1)
    raw = batch[:, lo] + (batch[:, hi] - batch[:, lo]) * (x - lo)
    spans = np.ptp(raw, axis=1)
    valid = np.flatnonzero(spans > 0)
    raw = raw[valid]
    if not len(raw):
        return valid, np.empty(0)
    vectors = (raw - raw.min(axis=1, keepdims=True)) / spans[valid, None]
    if method == "dtw":
        cost, steps = dtw(template, vectors)
        distance = cost / steps
    else:
        distance = np.mean(np.abs(vectors - template), axis=1)
    return valid, np.clip(100 * (1 - distance), 0, 100)


def limit_breakout(batch):
    """Bound only the final sample of the private scoring copy, never the source bars."""
    prior = batch[:, :-1]
    low = prior.min(axis=1)
    high = prior.max(axis=1)
    buffer = 0.2 * (high - low)
    batch[:, -1] = np.clip(batch[:, -1], low - buffer, high + buffer)


def clear_reversal(signal, history, profile):
    """Filter marginal breaks relative to the actual formation, regardless of score path."""
    points = signal.evidence.pivots
    sign = 1 if signal.direction == "bullish" else -1
    levels = [p.price * sign for p in points]
    height = max(levels) - min(levels)
    margin = sign * (signal.confirmation_price - signal.evidence.neckline[-1].price)
    if len(points) == 5:
        if profile.revision == "ohlc-6":
            left = (points[2].date - points[0].date).days
            right = (points[4].date - points[2].date).days
            if 3 * min(left, right) < max(left, right) or 5 * abs(levels[0] - levels[4]) > height:
                return False
            if 3 * min(levels[0] - levels[2], levels[4] - levels[2]) < height:
                return False
        prominence = 4 if profile.revision == "ohlc-6" else 6
        if prominence * min(levels[1] - levels[0], levels[3] - levels[4]) < height:
            return False
    elif 5 * height < 2 * median(b.high - b.low for b in history):
        return False
    return 20 * margin >= height


def scan(
    bars,
    pattern,
    threshold,
    method,
    deadline=inf,
    *,
    legacy=False,
    double_rules: DoubleRules | None = None,
    preset=None,
):
    if is_rule(pattern.rule_type):
        if preset is None:
            raise ValueError("Missing rule profile")
        history = lookback(pattern.rule_type, preset)
        days = eligible(bars, history)
        count = len(days)
        counts = Counts(
            checked=count,
            eligible_days=count,
            passed_score=None,
            skipped_gap=max(0, (bars[-1].date - bars[0].date).days + 1 - history - count)
            if bars
            else 0,
        )
        signals = []
        for first, last, evidence in find_rules(
            bars, pattern.rule_type, preset, days, lambda: check_time(deadline)
        ):
            signals.append(
                Signal(
                    pattern_id=pattern.pattern_id,
                    direction=pattern.direction,
                    start_date=first,
                    confirmation_date=last.date,
                    confirmation_price=last.close,
                    score=None,
                    evidence=evidence,
                )
            )
        counts.accepted = counts.passed_rule = len(signals)
        return signals, counts
    adaptive = pattern.rule_type != "custom" and not legacy
    use_dc = adaptive and double_rules is not None and pattern.rule_type.startswith("double")
    if adaptive:
        # Three (or five) internal pivots plus a bar at either end.
        minimum = 5 if pattern.rule_type.startswith("double") else 7
        sizes = range(minimum, 2 * pattern.duration_days + 2)
    else:
        sizes = lengths(pattern.duration_days)
    if not bars:
        return [], Counts()
    try:
        template = normalize([p.t for p in pattern.points], [p.p for p in pattern.points])
    except ValueError:
        raise ApiError(422, "VALIDATION_ERROR", "Template datar setelah interpolasi.") from None
    dates = [b.date for b in bars]
    values = np.array([b.price for b in bars], dtype=np.float64)
    strict = adaptive and preset is not None and preset.revision != "ohlc-1"
    refined = strict and preset.refined
    history = lookback(pattern.rule_type, preset) if strict else min(sizes) - 1
    counts = Counts(eligible_days=len(eligible(bars, history)))
    candidates = []

    def record(start, stop, score, evidence):
        signal = Signal(
            pattern_id=pattern.pattern_id,
            direction=pattern.direction,
            start_date=dates[start],
            confirmation_date=dates[stop],
            confirmation_price=values[stop],
            score=score,
            evidence=evidence,
        )
        if refined:
            anchor = stop - (dates[stop] - evidence.pivots[0].date).days
            if not clear_reversal(signal, bars[anchor:stop], preset):
                return
        candidates.append(signal)

    # Built-in windows are short. Batch a full four-year series of a given width
    # without increasing peak memory on long user-drawn templates.
    batch_size = 1461 if adaptive else 512
    for size in sizes:
        check_time(deadline)
        # A window of N sorted distinct bars is complete iff the endpoints span N-1 days.
        positions = np.array(
            [
                i
                for i in range(len(bars) - size + 1)
                if (dates[i + size - 1] - dates[i]).days == size - 1
            ],
            dtype=int,
        )
        counts.skipped_gap += max(0, (dates[-1] - dates[0]).days + 2 - size) - len(positions)
        counts.checked += len(positions)
        if not len(positions):
            continue
        windows = np.lib.stride_tricks.sliding_window_view(values, size)
        for offset in range(0, len(positions), batch_size):
            check_time(deadline)
            indices = positions[offset : offset + batch_size]
            # Advanced indexing makes a copy. Confirmation still reads the original window.
            batch = windows[indices]
            if adaptive:
                limit_breakout(batch)
            valid, scores = score_batch(template, batch, method)
            for j in np.flatnonzero(scores >= threshold):
                counts.passed_score += 1
                start = indices[valid[j]]
                stop = start + size - 1
                if pattern.rule_type == "custom":
                    evidence = Evidence()
                elif use_dc:
                    evidence = confirm_double(
                        pattern.rule_type, windows[start].tolist(), dates[start], double_rules
                    )
                else:
                    evidence = confirm(
                        pattern.rule_type, windows[start].tolist(), dates[start], adaptive=adaptive
                    )
                if evidence is None:
                    continue
                if strict:
                    anchor = start + (evidence.pivots[0].date - dates[start]).days
                    up = pattern.direction == "bullish"
                    if not prior_trend(bars, anchor, up, local=refined):
                        continue
                    if preset.revision in (
                        "ohlc-3",
                        "ohlc-4",
                        "ohlc-5",
                        "ohlc-6",
                    ) and not distinct_turns(
                        bars,
                        anchor,
                        evidence.pivots,
                        up,
                        require_prominence=preset.revision in ("ohlc-4", "ohlc-5", "ohlc-6"),
                    ):
                        continue
                record(start, stop, scores[j], evidence)

    if strict and preset.revision in ("ohlc-4", "ohlc-5", "ohlc-6"):
        # A successful full-window match takes precedence on its own day.
        matched = {s.confirmation_date for s in candidates}
        extra = list(
            aligned_swings(bars, pattern, matched, lambda: check_time(deadline), refined=refined)
        )
        if extra:
            trim = 2 if use_dc else 1
            core = pattern.points[trim:-trim]
            reference = normalize([p.t - core[0].t for p in core], [p.p for p in core])
            valid, scores = score_batch(reference, np.array([row[3] for row in extra]), method)
            counts.checked += len(extra)
            for j in np.flatnonzero(scores >= threshold):
                start, stop, evidence, _ = extra[valid[j]]
                counts.passed_score += 1
                record(start, stop, scores[j], evidence)
    counts.passed_rule = len(candidates)
    output = dedupe(candidates)
    counts.accepted = len(output)
    return output, counts
