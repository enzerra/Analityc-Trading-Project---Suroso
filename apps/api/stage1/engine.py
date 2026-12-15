"""Five causal SOL daily rules. Clocks use candle starts for anchors and closes for events."""

import itertools
from collections import Counter
from dataclasses import dataclass
from statistics import median

from recognition316.core import Decision, reject
from recognition316.inputs import DAY, original, validate
from recognition316.stream import Ledger

KEYS = tuple(range(4, 9))
REST = tuple(i for i in range(18) if i not in KEYS)


@dataclass(frozen=True, slots=True)
class Parameters:
    radii: tuple = (1, 2, 3, 5)
    mix: float = 0.5
    width: float = 0.25
    recovery: float = 0.30
    sweep: float = 0.65
    clearance: float = 0.25
    momentum: float = 0.10
    reach: float = 1.0

    def __post_init__(self):
        if (
            self.radii not in ((1, 2, 3, 5), (2,), (2, 3, 5))
            or not 0 <= self.mix <= 1
            or not 0 < self.width < 1
            or not 0 <= self.recovery <= 1
            or min(self.clearance, self.momentum, self.sweep, self.reach) < 0
        ):
            raise ValueError("Invalid zone parameters")


DEFAULT = Parameters()
PROFILE = {i: DEFAULT for i in KEYS}


@dataclass(frozen=True, slots=True)
class Pivot:
    pos: int
    radius: int
    price: float
    known: int


@dataclass(frozen=True, slots=True)
class Zone:
    center: float
    half: float
    points: tuple
    strength: float
    known: int

    def anchors(self, rows):
        return tuple(rows[p.pos].time for p in self.points)


def turns(past, sign, opt):
    """One result per extremum. A larger radius never backdates a smaller pivot."""
    prices = [c.low if sign == 1 else -c.high for c in past]
    out = []
    for j in range(max(1, len(past) - 35), len(past) - 1):
        for r in reversed(opt.radii):
            if j < r or j + r >= len(past):
                continue
            left = prices[j - r : j]
            if (
                prices[j] <= min(left)
                and prices[j] < max(left)
                and prices[j] < min(prices[j + 1 : j + r + 1])
            ):
                out.append(Pivot(j, r, prices[j] * sign, past[j + r].time + DAY))
                break
    return out


def volatility(past, mix):
    prior = past[-15:]
    spread = median(c.high - c.low for c in prior[-14:])
    tr = [max(b.high, a.close) - min(b.low, a.close) for a, b in itertools.pairwise(prior)]
    return (1 - mix) * spread + mix * sum(tr) / len(tr)


def levels(past, sign, opt):
    unit = volatility(past, opt.mix)
    if unit <= 0:
        return []
    half = opt.width * unit
    points = turns(past, sign, opt)
    groups = {}
    # Bounded diameter around each seed prevents a chain of nearby prices becoming one broad zone.
    for pivot in points:
        nearby = sorted(
            (p for p in points if abs(p.price - pivot.price) <= 2 * half and p != pivot),
            key=lambda p: (abs(p.price - pivot.price), -p.radius, -p.pos),
        )
        chosen = [pivot]
        for other in nearby:
            if all(
                abs(other.pos - p.pos) >= 3 and abs(other.price - p.price) <= 2 * half
                for p in chosen
            ):
                chosen.append(other)
        for members in ((pivot,), tuple(sorted(chosen, key=lambda p: p.pos))):
            ids = tuple(p.pos for p in members)
            if ids in groups:
                continue
            center = (max(p.price for p in members) + min(p.price for p in members)) / 2
            reaction = sum(
                min(
                    2,
                    max(0, max(sign * (b.close - p.price) for b in past[p.pos : p.pos + 3]) / unit),
                )
                for p in members
            ) / len(members)
            age = len(past) - members[-1].pos
            strength = (len(members) + 0.3 * reaction + 0.08 * max(p.radius for p in members)) / (
                1 + age / 45
            )
            groups[ids] = Zone(center, half, members, strength, max(p.known for p in members))
    return sorted(groups.values(), key=lambda z: -z.strength)


def simple(z, bars, why, state="CONFIRMED", touch=False):
    ids = z.anchors(bars) + ((bars[-1].time,) if touch else ())
    return Decision(state, why, ids, z.center, z.half, z.strength, max(p.radius for p in z.points))


def select(bars, k, opt, zones, unit):
    # A support (positive orientation) can bounce up or break down.
    bounce = k in (4, 5)
    sign = 1 if k in (4, 7) else -1
    b = bars[-1]
    span = b.high - b.low
    if not span or unit <= 0:
        return reject("zero span or volatility")
    edge = b.low if sign == 1 else b.high
    pending = None
    failures = Counter()
    for z in zones:
        w = z.half
        start = z.points[0].pos
        num = len(z.points)
        distance = sign * (edge - z.center)
        end = sign * (b.close - z.center)
        history = bars[start + 1 : -1]
        prior = sign * (bars[-2].close - z.center)
        if bounce:
            if distance > w or distance < -max(w, opt.sweep * unit):
                failures["outside"] += 1
                continue
            if end <= w or (end - distance) / span < opt.recovery:
                failures["close"] += 1
                continue
            if not (prior > w or (prior >= -w and sign * (bars[-3].close - z.center) > w)):
                failures["approach"] += 1
                continue
            if distance < -w:
                wick = min(sign * b.open, sign * b.close) - sign * edge
                if wick < span / 3 or end - distance < 0.60 * span:
                    failures["weak sweep"] += 1
                    continue
            if any(
                sign * (p.close - z.center) < -w
                or sign * ((p.low if sign == 1 else p.high) - z.center) < -2 * w
                for p in history
            ):
                failures["broken"] += 1
                continue
            if (
                z.points[0].radius == 1
                and num == 1
                and max(sign * (p.close - z.center) for p in history) < 0.4 * unit
            ):
                failures["shallow"] += 1
                continue
            return simple(z, bars, "wick recovery" if distance < -w else "held zone", touch=True)
        if num < 2:
            failures["single touch"] += 1
            continue
        if any(sign * (p.close - z.center) < -w for p in bars[start:-1]):
            failures["already broken"] += 1
            continue
        if end >= -w:
            if not pending and end <= 3 * w:
                pending = simple(z, bars, "boundary intact", "FORMING")
            failures["no break"] += 1
            continue
        if -end < (1 + opt.clearance) * w or prior - end < opt.momentum * unit:
            failures["marginal break"] += 1
            continue
        return simple(z, bars, "first close beyond zone")
    return pending or reject(", ".join(f"{key}={n}" for key, n in failures.items()) or "no pivots")


def contact(bar, z, opt):
    return bar.low <= z.line + opt.reach * z.width


def retest(bar, previous, opt):
    waiting = None
    for stamp, z in reversed(previous):
        if not stamp < bar.time <= stamp + 7 * DAY:
            continue
        reached = contact(bar, z, opt)
        if reached and (bar.low < z.line - z.width or bar.close <= z.line + z.width):
            continue
        decision = Decision(
            "CONFIRMED" if reached else "FORMING",
            "first held retest" if reached else "awaiting first contact",
            (*z.anchors, stamp),
            z.line,
            z.width,
            z.score,
            z.scale,
        )
        if reached:
            return decision
        waiting = waiting or decision
    return waiting or reject("no eligible first retest")


def inspect(bars, config, previous, indices=KEYS, trace=None):
    cache = {}
    out = {}
    for k in indices:
        if k == 8:
            out[k] = retest(bars[-1], previous, config[k])
            continue
        if len(bars) < 31:
            out[k] = reject("warmup")
            continue
        opt = config[k]
        sign = 1 if k in (4, 7) else -1
        key = (sign, opt.radii, opt.mix, opt.width)
        if key not in cache:
            cache[key] = (levels(bars[:-1], sign, opt), volatility(bars[:-1], opt.mix))
        zones, unit = cache[key]
        out[k] = select(bars, k, opt, zones, unit)
        if trace is not None:
            trace(k, bars, zones, out[k])
    return out


class Live(Ledger):
    """One source per instance, one callback per rule and closed D."""

    def __init__(self, config=None, logger=None, trace=None):
        super().__init__("SOL-USD", DAY, logger)
        self.cfg = dict(PROFILE if config is None else config)
        self.history = []
        self.pending = []
        self.trace = trace

    def push(self, c, *, asof):
        if not validate([c], DAY, asof):
            raise ValueError("Unclosed candle")
        start = len(self.events)
        if self.history:
            delta = c.time - self.history[-1].time
            if delta <= 0:
                raise ValueError("Unordered or duplicate")
            if delta != DAY:
                self.gap(c.time + DAY)
                self.history.clear()
                self.pending.clear()
        self.history = (self.history + [c])[-38:]
        out = inspect(self.history, self.cfg, self.pending, trace=self.trace)
        self.commit(out, c.time + DAY)
        self.pending = [
            (t, z)
            for t, z in self.pending
            if c.time - t < 7 * DAY and not contact(c, z, self.cfg[8])
        ]
        emitted = self.events[start:]
        if any(e.k == 6 and e.state == "CONFIRMED" for e in emitted):
            self.pending.append((c.time, out[6]))
        return emitted


def historical(rows, config=None, logger=None, asof=None):
    """Historical reference reconstructs all prior contacts from the raw prefix."""
    if not rows:
        return []
    cfg = PROFILE if config is None else config
    ledger = Ledger("SOL-USD", DAY, logger)
    start = 0
    breaks = {}
    for i, c in enumerate(validate(rows, DAY, rows[-1].time + DAY if asof is None else asof)):
        if i and rows[i - 1].time + DAY != c.time:
            ledger.gap(c.time + DAY)
            start = i
        previous = [
            (rows[j].time, breaks[j])
            for j in range(max(start, i - 7), i)
            if j in breaks and not any(contact(b, breaks[j], cfg[8]) for b in rows[j + 1 : i])
        ]
        out = inspect(rows[max(start, i - 37) : i + 1], cfg, previous)
        n = len(ledger.events)
        ledger.commit(out, c.time + DAY)
        if any(e.k == 6 and e.state == "CONFIRMED" for e in ledger.events[n:]):
            breaks[i] = out[6]
    return ledger.events


def compare_all(rows, config):
    """Run baseline independently and replace exactly the five study keys for shadow evaluation."""
    old = original(rows, DAY)
    comparison = {key: v for key, v in old.items() if key[0] in REST}
    for e in historical(rows, config):
        if e.state == "CONFIRMED":
            comparison[e.k, e.at - DAY] = e
    return old, comparison
