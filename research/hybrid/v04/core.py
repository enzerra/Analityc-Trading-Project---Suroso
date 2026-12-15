"""Profil 0.4 eksperimental. Tidak membaca harga setelah D atau label."""

from dataclasses import dataclass, replace
from math import exp, log

from detector import Profile, setup
from v03.core import decide, prepare
from v04.fast import candidates


@dataclass(frozen=True)
class Variant:
    timing: float = 0.25
    shortfall: float = 0.0
    tolerance: float = 0.05
    terminal: bool = False

    def __post_init__(self):
        if not (
            0 <= self.timing <= 1
            and 0 <= self.shortfall <= 10
            and 0 <= self.tolerance <= 1
        ):
            raise ValueError("variant")


def end_position(points):
    prefix = [z for _, z in points[:-1]]
    span = max(prefix) - min(prefix)
    if span <= 1e-12:
        return None
    return (points[-1][1] - prefix[0]) / span


def evidence(rows, tpl):
    pivots = Profile(tpl, "ED", 5).ref["points"]
    target = end_position(pivots)
    sign = 1 if pivots[-1][1] > pivots[-2][1] else -1
    for r in rows:
        p = prepare((r,))[0]
        value = end_position(r["pivots"])
        gap = (
            0.0
            if value is None or target is None
            else min(1.0, max(0.0, sign * (target - value)))
        )
        last = log(r["sections"][-1][0]) ** 2 if p["recoverable"] else 0.0
        yield dict(p, shortfall=gap, last=last, input_start=r["input_start"])


def adjust(rows, variant):
    for row in rows:
        penalty = variant.shortfall * max(0.0, row["shortfall"] - variant.tolerance)
        cost = row["cost"] + row["n"] * penalty
        yield dict(
            row,
            cost=cost,
            q=exp(-cost / row["n"]),
            penalty=penalty,
            recoverable=row["recoverable"] + (row["last"] if variant.terminal else 0.0),
        )


def select(rows, config, variant, full=False):
    return decide(adjust(rows, variant), replace(config, penalty=variant.timing), full)


def detect(y, runs, form, config, variant, source=None, template=None):
    if config.metric != "ED" or config.pivots != 5:
        raise ValueError("profile ED5 required")
    tpl = template if template is not None else setup(form)
    rows = evidence(candidates(y, runs, tpl, source), tpl)
    return select(rows, config, variant, True)
