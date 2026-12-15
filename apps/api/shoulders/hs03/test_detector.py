"""Fixture manual dan simetri. Tidak memerlukan arsip pasar."""

from datetime import timedelta

import pytest

from ..synthetic import bars
from .detector import RULES, Profile, Shape, scan, select

CFG = Profile(0.20, 0.20, 0.20, 1.5)
Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12]


def run(y, profile=CFG):
    x = bars(y)
    return scan(x, profile, asof=x[-1].close_at)


@pytest.mark.parametrize("inverse", [False, True])
def test_mirror_and_prefix(inverse):
    y = [40 - v if inverse else v for v in Y]
    r = RULES[inverse]
    x = bars(y)
    d = x[-1].date
    expected = [(r, d, tuple(b.date for b in x[5:10]))]
    assert run(y) == expected == run([12 + v * 0.25 for v in y])
    for suffix in ([11, 18, 12, 40, 15], [16, 12, 15, 12] * 12):
        assert [e for e in run(y + suffix) if e[1] <= d] == expected
    assert run(y[:-1]) == []
    assert len([e for e in run(y + [y[-2], y[-1]]) if e[0] == r]) == 1


def test_gap_cutoff_and_bad_bars():
    x = bars(Y)
    kw = {"asof": x[-1].close_at}
    assert scan(x[:6] + x[7:], CFG, **kw) == []
    with pytest.raises(ValueError):
        scan(x, CFG, asof=x[-1].close_at - timedelta(seconds=1))
    with pytest.raises(ValueError):
        scan(x, CFG, asof=x[-1].close_at.replace(tzinfo=None))
    with pytest.raises(ValueError):
        scan(x + x[-1:], CFG, **kw)
    with pytest.raises(ValueError):
        scan(x[::-1], CFG, **kw)
    with pytest.raises(ValueError):
        scan([x[0].model_copy(update={"close": float("nan")})], CFG, **kw)


def test_touch_plateau_and_slow_break():
    assert not run(Y[:-1] + [13])
    assert not run(Y[:7] + [16] + Y[8:])
    assert not run([10] * 50)
    assert not run([20, 19, 18, 17, 16] + Y[5:])
    assert run(Y[:-1] + [16, 12])[0][2][-1] == bars(Y)[-1].date
    slow = Y[:-1] + [14, 13, 12]
    assert run(slow) and not run(slow, Profile(0.2, 0.2, 0.2, 1.0))
    # Riak pada bahu kanan, retracement 1/3 dan 1/7 dari tinggi total.
    noisy = Y[:9] + [14.5, 13.5, 16, 12]
    assert run(noisy)[0][1] == bars(noisy)[-1].date
    assert not run(noisy, Profile(0.2, 0.2, 0.1, 1.5))


def test_reject_weak_early_shoulder_and_keep_first_break():
    y = Y[:8] + [15, 15.5, 13, 16, 12]
    assert [d for _, d, _ in run(y)] == [bars(y)[-1].date]
    assert not run(Y[:8] + [15, 15.5, 12])
    x = bars(Y + [14, 12])
    assert [d for r, d, _ in run(Y + [14, 12]) if r == RULES[0]] == [x[10].date]


def test_tie_and_one_per_head():
    shape = Shape((5, 6, 7, 8, 9), 0, 0, 0, 0.5, 0.4, False)
    a = (5, 6, 7, 8, 9)
    b = (6, 7, 8, 9, 10)
    for pair in ((a, b), (b, a)):
        stream = [(RULES[0], 11, t, shape) for t in pair]
        stream.append((RULES[0], 12, b, shape))
        assert list(select(stream, CFG)) == [(RULES[0], 11, b)]
