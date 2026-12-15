"""Fixture manual, kontrol sintetis, simetri dan kausalitas."""

from dataclasses import replace
from datetime import timedelta

import pytest

from ..synthetic import VALIDATION, bars, cases
from .detector import RULES, Profile, confirmed, proposals, scan, select, threshold

P = Profile(0.5, 0.1, 0.22)
Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12]


def run(y, cfg=P):
    x = bars(y)
    return scan(x, cfg, asof=x[-1].close_at)


def test_zone_and_first_raw_break():
    assert threshold(0, P) == 0.02 and threshold(1, P) == 0.15
    assert confirmed((-0.4, 0.01), (0.41,), 0.2, P)
    assert not confirmed((-0.1, 0.03), (0.13,), 0.2, P)
    assert confirmed((-0.1, 0.03, 0.12), (0.13, 0.09), 0.2, P)
    assert not confirmed((-0.1, 0.03, 0.12), (0.13, 0.09), 0.2, replace(P, strict=True))
    assert not confirmed((-0.1, 0.12, 0.2), (0.22, 0.08), 0.2, P)
    assert not confirmed((-0.4, 0.01, 0.2), (0.41, 0.19), 0.2, P)
    assert not confirmed((-0.1, 0.03, -0.02, 0.3), (0.13, -0.05, 0.32), 0.2, P)
    assert not confirmed((-0.1, 0.03, 0.05, 0.06, 0.11), (0.13, 0.02, 0.01, 0.05), 0.2, P)
    assert not confirmed((0, 0), (0.1,), 0.2, P)
    assert not confirmed((0.01, 0.3), (0.29,), 0.2, P)
    assert confirmed((-0.27, -0.16, -0.05, 0.06), (0.11, 0.11, 0.11), 0.2, P)
    assert not confirmed((-0.27, -0.04, -0.05, 0.06), (0.23, -0.01, 0.11), 0.2, P)


@pytest.mark.parametrize("inverse", [False, True])
def test_timing_mirror_and_suffix(inverse):
    y = Y[:-1] + [13.3, 12.9, 12]
    if inverse:
        y = [40 - v for v in y]
    x = bars(y)
    d = x[-1].date
    expected = [(RULES[inverse], d, tuple(b.date for b in x[5:10]))]
    assert run(y) == expected == run([v * 8 + 6 for v in y])
    assert not run(y[:-1]) and not run(y, replace(P, strict=True))
    for tail in ([11, 22, 8], [10, 31, 15, 17] * 13):
        assert [s for s in run(y + tail) if s[1] <= d] == expected
    assert not run(y, replace(P, adaptive=False))
    # Kontrol lama memerlukan langkah minimal 10% H untuk tembus tipis.
    faster = Y[:-1] + [13.65, 12.9, 12]
    if inverse:
        faster = [40 - v for v in faster]
    assert run(faster, replace(P, adaptive=False))[0][1] == x[-2].date
    assert run(faster) == expected


def test_noise_and_balance():
    noisy = Y[:8] + [17, 18.7, 13, 16, 12]
    assert run(noisy) and not run(noisy, replace(P, allowance=0))
    assert not run(Y[:8] + [15, 19, 13, 16, 12])
    tilted = Y[:8] + [14, 17.7, 12]
    assert run(tilted) and not run(tilted, replace(P, adjusted=False))
    assert not run(Y[:9] + [19.9, 12])


def test_utc_gap_and_ties():
    assert not run([10] * 55)
    assert not run(Y[:-1] + [13])
    assert not run([20, 19, 18, 17, 16] + Y[5:])
    assert run(Y[:-1] + [16, 12])[0][2][-1] == bars(Y)[-1].date
    x = bars(Y)
    end = x[-1].close_at
    assert not scan(x[:6] + x[7:], P, asof=end)
    for seq, cut in [
        (x, end - timedelta(seconds=1)),
        (x, end.replace(tzinfo=None)),
        (x + x[-1:], end),
        (x[::-1], end),
        ([x[0].model_copy(update={"close": float("nan")})], end),
    ]:
        with pytest.raises(ValueError):
            scan(seq, P, asof=cut)
    r, d, a, v = next(proposals(x, asof=end))
    alt = (a[0] - timedelta(days=1), *a[1:])
    for one, two in ((a, alt), (alt, a)):
        assert list(
            select([(r, d, one, v), (r, d, two, v), (r, d + timedelta(days=2), a, v)], P)
        ) == [(r, d, a)]


def test_synthetic_before_market():
    for rule, kind, _, y, values in cases(VALIDATION, count=2):
        hits = run(values)
        assert len(hits) == len({(r, a[2]) for r, _, a in hits})
        if kind in ("balanced", "unequal", "wrong_trend", "unbroken", "flat"):
            assert any(r == rule and d == bars(values)[-1].date for r, d, _ in hits) == bool(y)
