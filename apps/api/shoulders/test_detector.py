"""Fixture buatan, termasuk sentuhan, plateau dan revisi suffix."""

from datetime import UTC, date, datetime, time
from types import SimpleNamespace

import pytest

from .detector import DAY, RULES, Profile, detect

P = Profile(0.20, 0.30, 0.5, 0.02)
Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12]
START = date(2025, 1, 1)


def fixture(y, gap=None):
    rows = []
    for j, p in enumerate(y):
        d = START + (j + int(gap is not None and j >= gap)) * DAY
        rows.append(
            SimpleNamespace(date=d, close=p, close_at=datetime.combine(d + DAY, time.min, UTC))
        )
    return rows


def run(y, gap=None):
    rows = fixture(y, gap)
    return detect(rows, P, asof=rows[-1].close_at)


@pytest.mark.parametrize("inverse", [False, True])
def test_prefix_and_mirror(inverse):
    src = [(40 - p if inverse else p) for p in Y]
    before = run(src)
    assert before == [
        (RULES[inverse], START + 10 * DAY, tuple(START + i * DAY for i in range(5, 10)))
    ]
    for suffix in ([100, 1, 9], [11, 17, 16, 10] * 10):
        assert [r for r in run(src + suffix) if r[1] <= START + 10 * DAY] == before
    assert run(src, 7) == []
    assert run([v * 5 + 10 for v in src]) == before


def test_plateau_touch_tilt_and_dedup():
    assert run(Y[:-1] + [13]) == []
    assert run(Y[:-1] + [16, 12])[0][2][-1] == START + 10 * DAY
    assert run(Y[:8] + [13.5, 16.5, 12])
    assert len([v for v in run(Y + [16, 12]) if v[0] == RULES[0]]) == 1
    assert not run(Y[:7] + [16] + Y[8:])
    assert not run([12] * 38)


def test_cutoff_and_duplicates():
    bars = fixture(Y)
    with pytest.raises(ValueError):
        detect(bars, P, asof=bars[-2].close_at)
    with pytest.raises(ValueError):
        detect(bars + [bars[-1]], P, asof=bars[-1].close_at)


def test_separate_queries():
    assert run([14, 16, 18, 17, 18] + Y[5:]) == []
    assert run(Y[:-2] + [14, 12]) == []
