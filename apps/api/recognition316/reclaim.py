"""Second isolated hypothesis. Keep exact 3.1.5 evidence, then test for a wick recovery."""

from dataclasses import dataclass

from app.engine.presets import METHOD_PROFILES, structural

from .core import Trial, reject
from .fit import load_profile
from .inputs import RULES, transport


@dataclass(frozen=True, slots=True)
class Reclaim(Trial):
    volatility: str = "median"

    def bounce(self, v, unit):
        d = v.d
        profile = METHOD_PROFILES["3.1.5"]
        if d < profile.window:
            return reject("warmup")
        step = v.rows[-1].time - v.rows[-2].time
        bars = transport(v.rows[-(profile.window + profile.radius + 1) :], step)
        up = v.sign > 0
        old = structural(bars[:-1], bars[-1], RULES[4 if up else 5], up, profile, set())
        if old is not None:
            pivot = d - (bars[-1].date - old.pivots[0].date).days
            return v.signal(
                [pivot, d],
                "3.1.5",
                True,
                float(old.zone.center) * v.sign,
                float(old.zone.half_width),
            )
        low = v.l
        close = v.c
        span = v.h[d] - low[d]
        if (
            span <= 0
            or min(v.o[d], close[d]) - low[d] < span / 3
            or close[d] - low[d] < 0.60 * span
        ):
            return reject("wick or recovery too short")
        w = unit / 4
        for j in reversed(v.turns[0]):
            if d - j > 35:
                break
            level = low[j]
            if not level - 0.75 * unit <= low[d] <= level + w:
                continue
            if min(close[d - 1], close[d]) <= level + w:
                continue
            if min(close[j + 1 : d]) < level - w or min(low[j + 1 : d]) < level - 2 * w:
                continue
            return v.signal([j, d], "wick recovery", True, level, w)
        return reject("no intact level swept and recovered")


def recovery_profile():
    return load_profile() | {4: Reclaim(), 5: Reclaim()}
