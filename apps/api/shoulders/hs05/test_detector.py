"""Fixture bentuk, pemisahan, prefix dan pembanding tanpa filter."""

from dataclasses import replace
from datetime import timedelta

import pytest

from ..calibrate import locked as regular
from ..hs04.calibrate import locked as inverse
from ..hs04.compare import methods
from ..synthetic import VALIDATION, bars, cases
from .detector import HS, IH, OPEN, Gate, Settings, context, scan, select, stream

Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12]
CFG = Settings(Gate(0.2, 0.35, 0.35, 0.35), Gate(0.2, 0.35, 0.35, 0.35))
ENGINES = (*regular(), inverse())


def run(y, cfg=CFG):
    x = bars(y)
    return scan(x, ENGINES, cfg, asof=x[-1].close_at)


@pytest.mark.parametrize("rule", [HS, IH])
def test_independent_gates_and_suffix(rule):
    ys = Y if rule == HS else [40 - v for v in Y]
    x = bars(ys)
    d = x[-1].date
    result = [(rule, d, tuple(b.date for b in x[5:10]))]
    assert run(ys) == result == run([v * 2 + 16 for v in ys])
    stop = replace(OPEN, clarity=10)
    assert bool(run(ys, Settings(stop, OPEN))) == (rule == IH)
    assert bool(run(ys, Settings(OPEN, stop))) == (rule == HS)
    assert not run(ys[:-1])
    assert not run(ys[:-1] + [13 if rule == HS else 27])
    for tail in ([13, 17, 10, 21], [57, 2, 17, 20] * 11):
        hits = run(ys + tail)
        assert [v for v in hits if v[1] <= d] == result
        assert len({(r, a[2]) for r, _, a in hits}) == len(hits)


def test_features_and_filters():
    assert context(Y, (5, 6, 7, 8, 9)) == pytest.approx((5 / 7, 3 / (0.35 * 7), 0))
    assert context(Y[:-1] + [200], (5, 6, 7, 8, 9)) == context(Y, (5, 6, 7, 8, 9))
    for g in (replace(OPEN, lead=0.8), replace(OPEN, clarity=1.5), replace(OPEN, skew=0.1)):
        assert not run(Y[:9] + [17, 12], Settings(g, OPEN))
    assert run(Y[:9] + [17, 12], Settings(OPEN, OPEN))
    # Leher sudah ditembus, tidak boleh merevisi konfirmasi ke tanggal baru.
    assert run(Y + [11, 10]) == run(Y)


def test_candle_validation_ties_and_gap():
    x = bars(Y)
    end = x[-1].close_at
    assert not scan(x[:5] + x[6:], ENGINES, CFG, asof=end)
    for seq, at in (
        (x, end - timedelta(seconds=1)),
        (x, end.replace(tzinfo=None)),
        (x + x[-1:], end),
        (x[::-1], end),
        ([x[0].model_copy(update={"close": 0})], end),
    ):
        with pytest.raises(ValueError):
            scan(seq, ENGINES, CFG, asof=at)
    r, d, opts = next(stream(x, ENGINES, asof=end))
    a = opts[0]
    b = replace(a, anchors=(a.anchors[0] - timedelta(days=1), *a.anchors[1:]))
    for pool in ((a, b), (b, a)):
        assert list(select([(r, d, pool)], CFG)) == [(r, d, a)]


def test_exact_parent_replay():
    _, ref = methods()
    for _, _, _, _, values in cases(VALIDATION, count=3):
        x = bars(values)
        expected = [e for r, m in ((HS, "HS-02"), (IH, "HS-04")) for e in ref[m](x) if e[0] == r]
        assert run(values, Settings(OPEN, OPEN)) == sorted(expected, key=lambda v: v[1])
