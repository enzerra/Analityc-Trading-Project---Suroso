"""Shape only. Fixed 38 completed UTC candles, no horizon or future return."""

from dataclasses import replace
from math import isclose

from recognition316.core import Decision, reject
from recognition316.inputs import DAY, validate
from stage1.engine import volatility

from . import retest_eve

NAME = "retest-first-v1"


def classify(window, *, asof):
    """Return the frozen detector and the candidate on exactly the same chart."""
    bars = validate(window, DAY, asof)
    if len(window) != 38 or len(bars) != 38 or bars[-1].time - bars[0].time != 37 * DAY:
        raise ValueError("Expected exactly 38 consecutive, closed UTC candles")
    old = retest_eve.latest(bars, asof=asof)[8]
    return old, first_touch(bars, old)


def first_touch(bars, proposal: Decision) -> Decision:
    """Use the same upper edge to judge all contacts, even across fallback rules."""
    if proposal.state not in ("CONFIRMED", "FORMING"):
        return proposal
    t = bars[0].time
    a, b, j = [(anchor - t) // DAY for anchor in proposal.anchors]
    if not 0 <= a < b < j or not 30 <= j <= 36:
        raise ValueError("Invalid breakout references")
    peak = max(bars[a].high, bars[b].high)
    unit = volatility(bars[j - 30 : j], 0.5)
    if unit <= 0:
        return reject("no range")
    # A strong breakout may retest slightly above the wicks. Fix the band before D.
    strong = bars[j].close - peak >= 0.50 * unit
    pad = (0.20 if strong else 0.15) * unit
    top = min(peak + pad, bars[j].close - 0.02 * unit)
    floor = proposal.line - proposal.width
    if top < peak or floor >= top:
        return reject("breakout lacks clearance")

    # Reconstructing line + width can differ from the edge by one floating-point step.
    def above(value):
        return value > top and not isclose(value, top, rel_tol=1e-12)

    if any(not above(c.low) for c in bars[j + 1 : -1]):
        return reject("earlier contact with breakout zone")
    zone = replace(proposal, line=(floor + top) / 2, width=(top - floor) / 2)
    d = bars[-1]
    if above(d.low):
        return replace(zone, state="FORMING", reason="waiting for first contact")
    if d.low < floor or not above(d.close):
        return reject("first contact did not hold above zone")
    if proposal.state == "FORMING":
        # A near retest needs an actual rejection, not just a small distance to a high.
        wick = min(d.open, d.close) - d.low
        if not strong or wick < 0.25 * unit or d.close - top < 0.35 * unit:
            return reject("insufficient near-touch recovery")
        return replace(zone, state="CONFIRMED", reason="strong rejection on first contact")
    return zone
