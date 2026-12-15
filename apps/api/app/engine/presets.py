"""Versioned daily OHLC rules. Detectors cannot see a target or a return."""

from decimal import Decimal
from itertools import combinations
from statistics import median
from typing import Literal, get_args

from pydantic import BaseModel

from app.engine.rules import CandleSize, Evidence, Level, Pivot, Zone
from app.schemas import DAY

RuleName = Literal[
    "support_bounce",
    "resistance_rejection",
    "resistance_breakout",
    "support_breakdown",
    "bullish_retest",
    "bearish_retest",
    "ascending_triangle",
    "descending_triangle",
    "triple_bottom",
    "triple_top",
    "bullish_engulfing",
    "bearish_engulfing",
    "bullish_pin_bar",
    "bearish_pin_bar",
]
RULES = get_args(RuleName)
REASONS = dict(
    zip(
        RULES,
        [
            "Harga menguji support lalu ditutup di atas zona.",
            "Harga menguji resistance lalu ditutup di bawah zona.",
            "Penutupan pertama di atas zona resistance.",
            "Penutupan pertama di bawah zona support.",
            "Resistance yang ditembus bertahan sebagai support pada uji pertama.",
            "Support yang ditembus bertahan sebagai resistance pada uji pertama.",
            "Dua lembah naik dan harga menembus resistance.",
            "Dua puncak turun dan harga menembus support.",
            "Tiga lembah sejajar lalu harga melewati kedua puncak.",
            "Tiga puncak sejajar lalu harga melewati kedua lembah.",
            "Badan candle naik meliputi badan candle turun sebelumnya.",
            "Badan candle turun meliputi badan candle naik sebelumnya.",
            "Sumbu bawah dominan dengan badan kecil di atas.",
            "Sumbu atas dominan dengan badan kecil di bawah.",
        ],
        strict=True,
    )
)


class RuleProfile(BaseModel, frozen=True, extra="forbid"):
    revision: Literal["ohlc-1", "ohlc-2", "ohlc-3", "ohlc-4", "ohlc-5", "ohlc-6"] = "ohlc-1"
    window: Literal[30] = 30
    radius: Literal[2] = 2
    spread_window: Literal[14] = 14
    width_fraction: Literal["1/4"] = "1/4"
    min_separation: Literal[3] = 3
    retest_days: Literal[7] = 7
    pin_body_max: Literal["1/3"] = "1/3"
    pin_wick_min: Literal["2/3", "13/20"] = "2/3"
    pin_other_max: Literal["1/6"] = "1/6"

    @property
    def refined(self):
        return self.revision in ("ohlc-5", "ohlc-6")


PRESET = RuleProfile()
METHOD_PROFILES = {
    "3.1.0": PRESET,
    "3.1.1": RuleProfile(revision="ohlc-2"),
    "3.1.2": RuleProfile(revision="ohlc-3"),
    "3.1.3": RuleProfile(revision="ohlc-4"),
    "3.1.4": RuleProfile(revision="ohlc-5", pin_wick_min="13/20"),
    "3.1.5": RuleProfile(revision="ohlc-6", pin_wick_min="13/20"),
}
TREND_DAYS = 5


def prior_trend(bars, anchor, up, *, local=False):
    """Five prior closes. The optional two-move impulse can end at the anchor."""
    if (
        anchor < TREND_DAYS
        or bars[anchor].date - bars[anchor - TREND_DAYS].date != TREND_DAYS * DAY
    ):
        return False
    history = bars[anchor - TREND_DAYS : anchor]
    closes = [Decimal(str(b.close)) for b in history]
    # OLS slope numerator for equally spaced days. Require the net move to agree.
    slope = sum((i - 2) * price for i, price in enumerate(closes))
    change = closes[-1] - closes[0]
    if local:
        # A reversal may follow a recent impulse inside a choppy five-day interval.
        # Require two consecutive moves spanning at least half a typical daily range.
        sign = 1 if up else -1
        latest = Decimal(str(bars[anchor].close))
        for start, mid, end in (closes[-3:], (*closes[-2:], latest)):
            if sign * end > min(sign * v for v in closes):
                continue
            if min(sign * (start - mid), sign * (mid - end)) <= 0:
                continue
            span = median(Decimal(str(b.high)) - Decimal(str(b.low)) for b in history)
            if 2 * sign * (start - end) >= span:
                return True
    return slope < 0 and change < 0 if up else slope > 0 and change > 0


def distinct_turns(bars, anchor, pivots, up, *, require_prominence=False):
    """3.1.2 requires an actual trend extreme or two shoulders clear of the neckline."""
    if len(pivots) == 3:
        prior = [b.close for b in bars[anchor - TREND_DAYS : anchor]]
        first = pivots[0].price
        return first <= min(prior) if up else first >= max(prior)
    left, start, head, end, right = pivots
    if require_prominence:
        levels = [Decimal(str(p.price)) * (1 if up else -1) for p in pivots]
        a, b, c, d, e = levels
        if 8 * min(a - c, e - c, b - a, d - e) <= max(levels) - min(levels):
            return False
    # Cross-multiply rather than rounding the sloping neckline at the shoulder.
    base = Decimal(str(start.price))
    rise = Decimal(str(end.price)) - base
    days = (end.date - start.date).days
    for point in (left, head, right):
        offset = (Decimal(str(point.price)) - base) * days - rise * (point.date - start.date).days
        if (up and offset >= 0) or (not up and offset <= 0):
            return False
    return True


def is_rule(rule):
    return rule in RULES


def lookback(rule, profile=PRESET):
    """Number of complete bars before D, independent of whether a pattern formed."""
    strict = profile.revision != "ohlc-1"
    if rule.endswith("pin_bar"):
        return 0
    if rule.endswith("engulfing"):
        return 1 + TREND_DAYS if strict else 1
    if rule.endswith("retest"):
        return profile.window + profile.retest_days
    if rule.startswith("double"):
        return TREND_DAYS + 3 if strict else 4
    if rule in ("head_shoulders", "inverse_head_shoulders"):
        return TREND_DAYS + 5 if strict else 6
    if is_rule(rule):
        return profile.window
    raise ValueError("Unknown rule")


def eligible(bars, history):
    return {
        bars[i].date
        for i in range(history, len(bars))
        if bars[i].date - bars[i - history].date == history * DAY
    }


def dimensions(bar):
    opening, high, low, close = (Decimal(str(v)) for v in (bar.open, bar.high, bar.low, bar.close))
    return abs(close - opening), high - max(opening, close), min(opening, close) - low, high - low


def size(bar):
    body, upper, lower, span = dimensions(bar)
    return CandleSize(
        date=bar.date,
        body=body,
        upper_wick=upper,
        lower_wick=lower,
        span=span,
    )


def candle(bars, i, rule, up, profile=PRESET):
    b = bars[i]
    body, upper, lower, span = dimensions(b)
    if body <= 0 or span <= 0:
        return None
    if rule.endswith("engulfing"):
        a = bars[i - 1]
        if up:
            ok = a.close < a.open and b.open <= a.close and b.close >= a.open
        else:
            ok = a.close > a.open and b.open >= a.close and b.close <= a.open
        if not ok or not (b.open != a.close or b.close != a.open):
            return None
        if profile.revision != "ohlc-1" and (
            3 * body <= span or not prior_trend(bars, i - 1, up, local=profile.refined)
        ):
            return None
        if profile.revision in ("ohlc-3", "ohlc-4", "ohlc-5", "ohlc-6"):
            previous, _, _, full = dimensions(a)
            if 10 * previous <= full:
                return None
        return Evidence(candles=[size(a), size(b)])
    large, small = (lower, upper) if up else (upper, lower)
    if profile.refined:
        if 25 * body >= span and 3 * body <= span and 20 * large >= 13 * span and 6 * small <= span:
            return Evidence(candles=[size(b)])
        return None
    if 3 * body <= span and 3 * large >= 2 * span and 6 * small <= span:
        return Evidence(candles=[size(b)])
    return None


def pivots(history, radius, *, one_side=None):
    """Strict extremes known before D. Outside bars have no intraday ordering."""
    result = []
    for i in range(radius, len(history) - radius):
        b = history[i]
        other = history[i - radius : i] + history[i + 1 : i + radius + 1]
        peak = all(b.high > p.high for p in other)
        trough = all(b.low < p.low for p in other)
        if one_side is not None:
            # An outside bar can anchor one boundary. Do not infer its intraday path.
            # Use the last bar of a two-day plateau, only after both adjacent
            # observations have moved away. A flat range is never a pivot.
            if one_side == "peak" and history[i - 1].high == b.high:
                peak = all(
                    b.high > p.high
                    for p in history[i - radius : i - 1] + history[i + 1 : i + radius + 1]
                )
            if one_side == "trough" and history[i - 1].low == b.low:
                trough = all(
                    b.low < p.low
                    for p in history[i - radius : i - 1] + history[i + 1 : i + radius + 1]
                )
            if not (peak if one_side == "peak" else trough):
                continue
            peak = one_side == "peak"
        elif peak == trough:
            continue
        result.append(
            Pivot(
                date=b.date,
                price=b.high if peak else b.low,
                kind="peak" if peak else "trough",
                confirmed_on=history[i + radius].date,
            )
        )
    return result


def zone(center, w):
    center = Decimal(str(center))
    return Zone(center=center, half_width=w, lower=center - w, upper=center + w)


def crosses(price, z, up):
    return price > z.upper if up else price < z.lower


def unbroken(history, since, z, up):
    return not any(b.date > since and crosses(b.close, z, up) for b in history)


def touch(b, z, up):
    edge = b.low if up else b.high
    return z.lower <= edge <= z.upper and crosses(b.close, z, up)


def breakout(history, b, points, w, up, profile, consumed, alternatives=None):
    kind = "peak" if up else "trough"
    recent = [p for p in reversed(points) if p.kind == kind]
    best = None
    for last, first in combinations(recent, 2):
        pair = (first.date, last.date)
        if pair in consumed:
            continue
        left, right = Decimal(str(first.price)), Decimal(str(last.price))
        if (last.date - first.date).days < profile.min_separation or abs(left - right) > 2 * w:
            continue
        z = zone((left + right) / 2, w)
        if crosses(b.close, z, up) and unbroken(history, first.date, z, up):
            # Consume all eligible pairs, even when the day has a more recent winner.
            consumed.add(pair)
            if profile.refined and 3 * abs(Decimal(str(b.close)) - Decimal(str(z.center))) < 4 * w:
                # A marginal first crossing cannot generate a late signal or a retest.
                continue
            if best is None:
                best = Evidence(pivots=[first, last], zone=z)
            elif alternatives is not None:
                alternatives.append(Evidence(pivots=[first, last], zone=z))
    return best


def converges(points, day, width, up):
    """Require a meaningful slope, narrowing swings and a breakout before the apex."""
    _, b, _, d = points
    high1, low1, high2, low2 = [Decimal(str(p.price)) * (1 if up else -1) for p in points]
    move = low2 - low1
    if move <= width or high2 - low2 >= high1 - low1:
        return False
    # At D the projected edge must still be on its side of the horizontal center.
    gap = (high1 + high2) / 2 - low2
    return gap * (d.date - b.date).days > move * (day - d.date).days


def holds_slope(history, first, second, up):
    """An opposite close beyond the sloped edge invalidates the pending triangle."""
    start = Decimal(str(first.price))
    change = Decimal(str(second.price)) - start
    duration = (second.date - first.date).days
    for candle in history:
        if candle.date <= first.date:
            continue
        offset = (Decimal(str(candle.close)) - start) * duration - change * (
            candle.date - first.date
        ).days
        if (up and offset < 0) or (not up and offset > 0):
            return False
    return True


def contained_wicks(history, flat, first, last, z, width, up):
    """A large wick through either edge contradicts a contained triangle."""
    run = (last.date - first.date).days
    slope = (last.price - first.price) / run
    allowance = 2 * float(width)
    for v in history:
        if v.date >= flat.date:
            overshoot = v.high - z.upper if up else z.lower - v.low
            if overshoot > allowance:
                return False
        if v.date >= first.date:
            support = first.price + slope * (v.date - first.date).days
            if (support - v.low if up else v.high - support) > allowance:
                return False
    return True


def triangle_edges(history, b, width, up, profile, consumed):
    """Pair alternating edges directly. Ignore minor inner pivots, never early exits."""
    flat = pivots(history, profile.radius, one_side="peak" if up else "trough")
    sloped = pivots(history, profile.radius, one_side="trough" if up else "peak")
    winner = None
    for a, d in combinations(flat, 2):
        pair = (a.date, d.date)
        if pair in consumed or (d.date - a.date).days < profile.min_separation:
            continue
        left, right = Decimal(str(a.price)), Decimal(str(d.price))
        if abs(left - right) > 2 * width:
            continue
        z = zone((left + right) / 2, width)
        if not crosses(b.close, z, up) or not unbroken(history, a.date, z, up):
            continue
        for c, e in combinations(sloped, 2):
            if not (a.date < c.date < d.date < e.date or c.date < a.date < e.date < d.date):
                continue
            if any(
                a.date <= v.date < c.date and (v.low < c.price if up else v.high > c.price)
                for v in history
            ):
                continue
            if not crosses(e.price, z, not up) or not converges([a, c, d, e], b.date, width, up):
                continue
            if not holds_slope(history, c, e, up):
                continue
            if profile.revision == "ohlc-6" and not contained_wicks(history, a, c, e, z, width, up):
                continue
            consumed.add(pair)
            points = sorted((a, c, d, e), key=lambda p: p.date)
            if winner is None or points[-1].date > winner.pivots[-1].date:
                winner = Evidence(pivots=points, zone=z)
    return winner


def three_tests(history, b, width, up, profile):
    """Find three separated visits to one zone and the true opposite extremes between them."""
    sign = 1 if up else -1
    touches = pivots(history, profile.radius, one_side="trough" if up else "peak")
    edge = [sign * (v.low if up else v.high) for v in history]
    opposite = [sign * (v.high if up else v.low) for v in history]
    for last, middle, first in combinations(reversed(touches), 3):
        a, m, f = [(p.date - history[0].date).days for p in (first, middle, last)]
        if min(m - a, f - m) < profile.min_separation:
            continue
        if profile.revision == "ohlc-6" and 2 * min(m - a, f - m) < max(m - a, f - m):
            continue
        floor = min(edge[a], edge[m], edge[f])
        ceiling = max(edge[a], edge[m], edge[f])
        spread = ceiling - floor
        # Permit a wider band only on long formations. Short ones must stay compact.
        if spread > float(width) * (4 if f - a >= 20 else 3) or min(edge[a:f]) < floor:
            continue
        c = max(range(a + 1, m), key=opposite.__getitem__)
        e = max(range(m + 1, f), key=opposite.__getitem__)
        # A shallow pause does not separate independent tests of the level.
        if min(c - a, m - c, e - m, f - e) < 2:
            continue
        smaller = min(opposite[c], opposite[e]) - ceiling
        larger = max(opposite[c], opposite[e]) - ceiling
        if smaller < max(4 * float(width), 2 * spread, larger / 2):
            continue
        half = max(width, (Decimal(str(ceiling)) - Decimal(str(floor))) / 2)
        z = zone(sign * (Decimal(str(floor)) + Decimal(str(ceiling))) / 2, half)
        if any(
            (bar.date > last.confirmed_on and not crosses(bar.low if up else bar.high, z, up))
            or crosses(bar.close, z, not up)
            for bar in history[f + 1 :]
        ):
            continue
        neck = sign * max(opposite[c], opposite[e])
        if sign * (b.close - neck) <= min(float(width), spread / 2) or not unbroken(
            history, last.date, zone(neck, 0), up
        ):
            continue
        peaks = [
            Pivot(
                date=history[j].date,
                price=sign * opposite[j],
                kind="peak" if up else "trough",
                confirmed_on=p.confirmed_on,
            )
            for j, p in ((c, middle), (e, last))
        ]
        return Evidence(
            pivots=[first, peaks[0], middle, peaks[1], last],
            zone=z,
            neckline=[Level(date=t, price=neck) for t in (history[c].date, b.date)],
        )
    return None


def structural(history, b, rule, up, profile, consumed, alternatives=None):
    w = (
        median(
            Decimal(str(x.high)) - Decimal(str(x.low)) for x in history[-profile.spread_window :]
        )
        / 4
    )
    if w <= 0:
        return None
    support = "trough" if up else "peak"
    refined = profile.refined
    if refined and rule.startswith("triple"):
        return three_tests(history, b, w, up, profile)
    if refined and rule.endswith("triangle"):
        return triangle_edges(history, b, w, up, profile, consumed)
    bounce = rule in ("support_bounce", "resistance_rejection")
    side = support if bounce else ("peak" if up else "trough")
    points = pivots(history, profile.radius, one_side=side if refined else None)
    if bounce:
        if refined and 5 * (b.close - b.low if up else b.high - b.close) < b.high - b.low:
            return None
        for p in reversed(points):
            if p.kind != support or (b.date - p.date).days < profile.min_separation:
                continue
            z = zone(p.price, w)
            # A deep sweep invalidates the level even when the close recovered.
            if profile.revision == "ohlc-6" and any(
                v.date > p.date
                and (z.lower - v.low if up else v.high - z.upper)
                > float(w) * (1 if v.date >= history[-2].date else 2)
                for v in history
            ):
                continue
            approach = crosses(history[-1].close, z, up)
            if refined and not approach:
                # D can complete the rejection if yesterday closed inside the zone.
                approach = not crosses(history[-1].close, z, not up) and crosses(
                    history[-2].close, z, up
                )
            if touch(b, z, up) and approach and unbroken(history, p.date, z, not up):
                return Evidence(pivots=[p], zone=z)
        return None
    if rule in ("resistance_breakout", "support_breakdown") or rule.endswith("retest"):
        return breakout(history, b, points, w, up, profile, consumed, alternatives)
    # Collapse consecutive extrema of the same kind for alternating geometric patterns.
    turns = []
    for p in points:
        if turns and turns[-1].kind == p.kind:
            if (p.price - turns[-1].price) * (1 if p.kind == "peak" else -1) > 0:
                turns[-1] = p
        else:
            turns.append(p)
    if rule.endswith("triangle"):
        if len(turns) < 4:
            return None
        a, c, d, e = turns[-4:]
        # Keep evidence chronological even when the sloping side comes first.
        if profile.revision == "ohlc-4" and a.kind == support:
            a, c, d, e = c, a, e, d
        left, right = Decimal(str(a.price)), Decimal(str(d.price))
        if (
            c.kind != support
            or abs(left - right) > 2 * w
            or (e.price - c.price) * (1 if up else -1) <= 0
        ):
            return None
        z = zone((left + right) / 2, w)
        if profile.revision in ("ohlc-3", "ohlc-4") and not converges([a, c, d, e], b.date, w, up):
            return None
        if profile.revision == "ohlc-4" and not holds_slope(history, c, e, up):
            return None
        if (
            crosses(b.close, z, up)
            and unbroken(history, a.date, z, up)
            and crosses(e.price, z, not up)
        ):
            pair = (a.date, d.date)
            if pair not in consumed:
                consumed.add(pair)
                return Evidence(pivots=turns[-4:], zone=z)
        return None
    # A smaller swing can form after the third touch and before the first break.
    # Prefer the latest valid triple. Never relabel a fourth test as the old triple.
    for end in range(len(turns), 4, -1):
        if end != len(turns) and profile.revision != "ohlc-4":
            break
        result = triple(history, b, turns[end - 5 : end], w, up, support, profile)
        if result:
            return result
    return None


def triple(history, b, turns, w, up, support, profile):
    if turns[-1].kind != support:
        return None
    a, c, d, e, f = turns
    z = zone(median([a.price, d.price, f.price]), w)
    if any(not z.lower <= p.price <= z.upper for p in (a, d, f)):
        return None
    if not all(crosses(p.price, z, up) for p in (c, e)):
        return None
    if profile.revision == "ohlc-4" and any(
        (bar.date > f.date and crosses(bar.close, z, not up))
        or (bar.date > f.confirmed_on and not crosses(bar.low if up else bar.high, z, up))
        for bar in history
    ):
        return None
    neck = (max if up else min)(c.price, e.price)
    if crosses(b.close, zone(neck, 0), up) and unbroken(history, f.date, zone(neck, 0), up):
        return Evidence(
            pivots=turns, zone=z, neckline=[Level(date=p.date, price=neck) for p in (c, b)]
        )
    return None


def retest_contact(candidate, b, up, profile):
    """Return (first attempt, held). Invalid attempts consume the original breakout."""
    z = candidate.zone
    edge = b.low if up else b.high
    extra = 0
    if profile.refined:
        first, last = candidate.pivots
        # Only distinctly separated anchors create an extra near-side margin.
        if abs(first.price - last.price) > z.half_width:
            extra = z.half_width / 4
    reached = edge <= z.upper + extra if up else edge >= z.lower - extra
    held = (edge >= z.lower if up else edge <= z.upper) and crosses(b.close, z, up)
    return reached, reached and held


def find_rules(bars, rule, profile, days, check):
    """Stream one event per day. Each breakout gets only one retest attempt."""
    up = RULES.index(rule) % 2 == 0
    retest = rule.endswith("retest")
    pending = []
    consumed = set()
    for i, b in enumerate(bars):
        check()
        if i and b.date != bars[i - 1].date + DAY:
            pending.clear()
            consumed.clear()
        if rule.endswith(("engulfing", "pin_bar")):
            if b.date not in days:
                continue
            evidence = candle(bars, i, rule, up, profile)
            first = bars[i - 1].date if rule.endswith("engulfing") else b.date
        else:
            if i < profile.window or b.date - bars[i - profile.window].date != profile.window * DAY:
                continue
            alternatives = (
                [] if retest and profile.revision in ("ohlc-4", "ohlc-5", "ohlc-6") else None
            )
            left = i - profile.window
            if profile.refined:
                # The two extra neighbours only confirm pivots at the left boundary.
                # They cannot be anchors themselves or extend across a gap.
                for _ in range(profile.radius):
                    if not left or bars[left - 1].date + DAY != bars[left].date:
                        break
                    left -= 1
            detected = structural(bars[left:i], b, rule, up, profile, consumed, alternatives)
            evidence = detected
            if retest:
                evidence = None
                remaining = []
                for candidate in pending:
                    if (b.date - candidate.breakout_date).days > profile.retest_days:
                        continue
                    reached, held = retest_contact(candidate, b, up, profile)
                    if not reached:
                        remaining.append(candidate)
                    elif held:
                        # Newest successful retest wins a same-day tie.
                        evidence = candidate
                pending = remaining
                if detected:
                    # Older pairs first so the primary zone still wins an exact tie.
                    for other in reversed(alternatives or []):
                        other.breakout_date = b.date
                        pending.append(other)
                    detected.breakout_date = b.date
                    pending.append(detected)
            if b.date not in days or not evidence:
                continue
            first = evidence.pivots[0].date
        if evidence:
            evidence.rule = rule
            evidence.reason = REASONS[rule]
            if retest and profile.refined and not touch(b, evidence.zone, up):
                evidence.reason += " Sumbu mendekati batas luar sesuai selisih dua pivot."
            if not evidence.candles:
                evidence.candles = [size(b)]
            yield first, b, evidence
