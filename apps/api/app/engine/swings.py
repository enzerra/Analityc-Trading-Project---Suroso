"""Fallback for unevenly spaced reversal legs. Only completed closes through D are read."""

from decimal import Decimal

import numpy as np

from app.engine.presets import distinct_turns, prior_trend
from app.engine.rules import Evidence, Level, Pivot
from app.schemas import DAY


def legs(prices, start, stop, rising):
    """Endpoints must be the extremes. An interior reversal may retrace at most half."""
    sign = 1 if rising else -1
    first = sign * prices[start]
    last = sign * prices[stop]
    peak = first
    for j in range(start + 1, stop):
        price = sign * prices[j]
        if price < first or price > last or 2 * (peak - price) > last - first:
            return False
        peak = max(peak, price)
    return True


def sequences(prices, turns, size, path=()):
    if len(path) == size:
        yield path
        return
    remaining = size - len(path)
    for pos, (j, low) in enumerate(turns):
        if len(turns) - pos < remaining:
            break
        if low != (len(path) % 2 == 0):
            continue
        if path and not legs(prices, path[-1], j, not low):
            continue
        yield from sequences(prices, turns[pos + 1 :], size, (*path, j))


def aligned_swings(bars, pattern, days, check, *, refined=False):
    """Yield one price vector for each valid sequence, with equal time per interior leg."""
    up = pattern.direction == "bullish"
    sign = 1 if up else -1
    double = pattern.rule_type.startswith("double")
    size = 3 if double else 5
    prices = [Decimal(str(b.close)) * sign for b in bars]
    first = 0
    for end, b in enumerate(bars):
        check()
        if end and b.date != bars[end - 1].date + DAY:
            first = end
        if b.date in days or end - first < 5 + size:
            continue
        duration = (3 if refined and not double else 2) * pattern.duration_days
        left = max(first + 5, end - duration + 1)
        turns = []
        for j in range(left, end):
            if prices[j - 1] > prices[j] < prices[j + 1]:
                turns.append((j, True))
            elif prices[j - 1] < prices[j] > prices[j + 1]:
                turns.append((j, False))
        for ids in sequences(prices, turns, size):
            start = ids[0]
            if not prior_trend(bars, start, up, local=refined):
                continue
            levels = [prices[j] for j in ids]
            height = max(levels) - min(levels)
            if (4 if double or refined else 8) * abs(levels[0] - levels[-1]) > height:
                continue
            if min(prices[ids[-1] : end]) < levels[-1]:
                continue
            if double:
                # A tiny oscillation beside a large incoming move is not a second swing.
                before = prices[start - 1 : end]
                if 8 * min(levels[1] - levels[0], levels[1] - levels[2]) < max(before) - min(
                    before
                ):
                    continue
                rise, run = Decimal(0), 1
            else:
                if levels[2] >= min(levels[0], levels[4]):
                    continue
                if refined and 4 * min(levels[0] - levels[2], levels[4] - levels[2]) < height:
                    continue
                rise, run = levels[3] - levels[1], ids[3] - ids[1]

            gaps = [
                (prices[j] - levels[1]) * run - rise * (j - ids[1]) for j in range(ids[-1], end + 1)
            ]
            if gaps[-1] <= 0 or max(gaps[:-1]) > 0:
                continue
            points = [
                Pivot(
                    date=bars[j].date,
                    price=bars[j].close,
                    kind="trough" if (k % 2 == 0) == up else "peak",
                    confirmed_on=b.date,
                )
                for k, j in enumerate(ids)
            ]
            if not distinct_turns(bars, start, points, up, require_prominence=True):
                continue
            neck = [
                Level(date=bars[j].date, price=sign * (levels[1] + rise * (j - ids[1]) / run))
                for j in (end - 1, end)
            ]
            proof = Evidence(
                pivots=points,
                neckline=neck,
                reason="Durasi antar-pivot disetarakan untuk skor. Harga asli menentukan penembusan.",
            )
            times = np.interp(np.linspace(0, size - 1, 32), np.arange(size), ids)
            vector = np.interp(
                times,
                np.arange(start, ids[-1] + 1),
                [bar.close for bar in bars[start : ids[-1] + 1]],
            )
            if not double:
                # Compare to the horizontal-neck template. Move both neck anchors to
                # their midpoint in the private scoring vector only. The correction
                # fades to zero at each shoulder and the head.
                tilt = sign * float(rise) / 2
                vector += np.interp(times, ids, [0, tilt, 0, -tilt, 0])
                proof.reason = "Durasi ayunan dan kemiringan garis leher dinormalisasi untuk skor. Penembusan memakai garis leher asli."
            yield start - 1, end, proof, vector
