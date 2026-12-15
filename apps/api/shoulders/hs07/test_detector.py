"""Fixture buatan sendiri untuk timing, filter dan batas prefix."""

from dataclasses import replace
from datetime import timedelta

import pytest

from ..hs06.calibrate import locked
from ..hs06.detector import HS, IH
from ..synthetic import VALIDATION, bars, cases
from .detector import Profile, choose, evidence, grade, scan, timing

PARENT = locked()
CFG = Profile(0.75, 3, True)
Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16]


def detect(x, cfg=CFG):
    return scan(x, PARENT, cfg, asof=x[-1].close_at)


def test_first_qualified_close():
    assert timing((-0.4, 0.1), (0.5,), 0.3, CFG) == "impulse"
    assert timing((-0.1, 0.17), (0.27,), 0.2, CFG) == "direct"
    assert not timing((-0.1, 0.0), (0.1,), 0.2, CFG)
    assert not timing((-0.1, 0.05), (0.15,), 0.2, CFG)
    assert timing((-0.1, 0.05, 0.25), (0.15, 0.2), 0.2, CFG) == "follow"
    assert not timing((-0.1, 0.25, 0.35), (0.35, 0.1), 0.2, CFG)
    assert not timing((-0.1, 0.05, -0.1, 0.25), (0.15, -0.15, 0.35), 0.2, CFG)
    assert not timing((-0.1, 0.05, 0.04, 0.25), (0.15, -0.01, 0.21), 0.2, CFG)
    assert not timing((-0.1, 0.05, 0.06, 0.25), (0.15, 0.01, 0.19), 0.2, replace(CFG, wait=1))
    assert not timing((-0.1, 0.25), (-0.1,), 0.2, CFG)
    assert timing((-0.1, 0.05, 0.06, 0.07, 0.25), (0.15, 0.01, 0.01, 0.18), 0.2, CFG) == "follow"


@pytest.mark.parametrize("rule", [HS, IH])
def test_no_backdating_no_repeat_and_gap(rule):
    def seq(tail):
        y = Y + tail
        return bars(y if rule == HS else [40 - a for a in y])

    x = seq([12.9, 10])
    piv = tuple(b.date for b in x[5:10])
    assert not detect(x[:-1])
    assert detect(x) == [(rule, x[-1].date, piv)]
    assert not detect(seq([12.9, 13.1, 10]))
    assert not detect(x[:8] + x[9:])
    assert detect(seq([12])) == [(rule, x[-2].date, piv)]
    for tail in ([12.9, 10, 9, 8], [12.9, 10] + [11, 22, 9, 8] * 13):
        hits = detect(seq(tail))
        assert [h for h in hits if h[1] <= x[-1].date] == detect(x)
        assert len(hits) == len({(r, p[2]) for r, _, p in hits})


def test_recovery_requires_independent_support_and_tie():
    x = bars(Y + [10])
    _, _, _, opts = next(evidence(x, PARENT, asof=x[-1].close_at))
    a = next(iter(opts.values()))
    gate = PARENT[1].ordinary
    assert grade(a, gate, True) == "core"
    assert grade(replace(a, scales=0), gate, True) == "no_scale"
    b = replace(a, swing=replace(a.swing, lead=0.2))
    assert grade(b, gate, True) == "compensated"
    assert grade(b, gate, False) == "rejected"
    for attrs in ({"skew": 0.28}, {"retracement": 0.51}, {"lead": 0.01}):
        assert grade(replace(b, swing=replace(b.swing, **attrs)), gate, True) == "rejected"
    older = replace(
        a, swing=replace(a.swing, anchors=(a.anchors[0] - timedelta(days=1), *a.anchors[1:]))
    )
    for pair in ((a, older), (older, a)):
        assert choose((v, "core", "direct") for v in pair)[0] == a


def test_open_bar_duplicates_and_cutoff():
    x = bars(Y + [10])
    t = x[-1].close_at
    for data, cut in [
        (x, t - timedelta(seconds=1)),
        (x, t.replace(tzinfo=None)),
        (x + [x[-1]], t),
        (x[::-1], t),
        ([x[0].model_copy(update={"close": float("nan")})], t),
    ]:
        with pytest.raises(ValueError):
            scan(data, PARENT, CFG, asof=cut)


def test_synthetic_smoke():
    for rule, kind, _, _, y in cases(VALIDATION, count=2):
        x = bars(y)
        hits = detect(x)
        if kind in ("unbroken", "early", "flat", "wrong_trend"):
            assert not any((r, d) == (rule, x[-1].date) for r, d, _ in hits)
        assert detect(bars([v * 2 + 30 for v in y])) == hits
        for _, d, _ in hits:
            assert detect([b for b in x if b.date <= d]) == [h for h in hits if h[1] <= d]
