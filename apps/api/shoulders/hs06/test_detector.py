"""Uji waktu terbentuknya pivot, cermin, duplikasi, gap dan kontrol."""

from dataclasses import replace
from datetime import timedelta

import pytest

from ..hs05.calibrate import locked
from ..hs05.detector import scan as old_scan
from ..synthetic import VALIDATION, bars, cases
from .detector import HS, IH, Profile, day_options, pivots, scan, units

Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12]
ENG, GATES = locked()
CFG = Profile(3, 0.4, 0.2)


def run(y, cfg=CFG):
    x = bars(y)
    return scan(x, ENG, GATES, cfg, asof=x[-1].close_at)


def test_partial_reversals_and_plateaus():
    y = [10, 12, 12, 11.7, 11.6, 10, 11, 14]
    vol = [1] * len(y)
    fine = list(pivots(y, vol, 0.25))
    coarse = list(pivots(y, vol, 1.4))
    assert fine[1].index == coarse[1].index == 2
    assert fine[1].known == 3 and coarse[1].known == 5
    for k in range(1, len(y) + 1):
        assert list(pivots(y[:k], vol[:k], 1.4)) == [v for v in coarse if v.known < k]
    assert not list(pivots([2, 2, 2], [1, 1, 1], 0.35))
    x = bars(Y)
    assert units(x)[:7] == units(x[:7])
    assert units(x)[1] == pytest.approx(1.0)
    x[1] = x[1].model_copy(update={"high": 18})
    assert units(x)[1] == pytest.approx(4.05)


@pytest.mark.parametrize("r", [HS, IH])
def test_scale_overlay_and_suffix(r):
    y = Y if r == HS else [40 - v for v in Y]
    x = bars(y)
    d = x[-1].date
    idx = tuple(b.date for b in x[5:10])
    assert run(y) == [(r, d, idx)]
    f = dict(day_options(x, ENG, CFG))[r]
    assert len(f.levels[idx]) >= 2
    assert len(f.anchors()) == 1 and idx in f.additions
    assert run([v * 5 + 6 for v in y]) == run(y)
    for tail in ([16, 12, 11], [11, 15, 17, 18, 12] * 10):
        events = run(y + tail)
        assert [v for v in events if v[1] <= d] == run(y)
        assert len(events) == len({(t, a[2]) for t, _, a in events})
    assert not run(y[:-1])
    assert not run(y[:-1] + [13 if r == HS else 27])


def test_alternative_neckline_and_repeated_break():
    y = Y[:7] + [14, 13.2, 20, 13, 16, 12]
    f = dict(day_options(bars(y), ENG, CFG))[HS]
    base = dict(day_options(bars(y), ENG, replace(CFG, tolerance=0)))[HS]
    assert len(f.levels) > len(base.levels)
    assert len(f.additions) > 1
    assert not dict(day_options(bars(Y + [11]), ENG, CFG))[HS].anchors()


def test_invalid_bars():
    x = bars(Y)
    end = x[-1].close_at
    assert not scan(x[:6] + x[7:], ENG, GATES, CFG, asof=end)
    for sample, t in [
        (x, end - timedelta(seconds=1)),
        (x, end.replace(tzinfo=None)),
        (x + x[-1:], end),
        (x[::-1], end),
        ([x[0].model_copy(update={"low": float("nan")})], end),
    ]:
        with pytest.raises(ValueError):
            scan(sample, ENG, GATES, CFG, asof=t)


def test_control_and_synthetic():
    off = replace(CFG, scales=())
    for r, kind, _, label, prices in cases(VALIDATION, count=3):
        x = bars(prices)
        assert run(prices, off) == old_scan(x, ENG, GATES, asof=x[-1].close_at)
        if kind in ("balanced", "flat", "wrong_trend", "unbroken"):
            f = dict(day_options(x, ENG, CFG, both=True))[r]
            assert bool(f.anchors()) == bool(label)
