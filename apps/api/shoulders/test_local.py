"""Penembusan, pembalikan dan kriteria sasaran HS-02."""

import pytest

from .detector import RULES
from .local import Local, scan
from .study import scores
from .test_detector import P, Y, fixture

L = Local(0.10, 0.30, 0.10)


@pytest.mark.parametrize("inverse", [True, False])
def test_thin_cross_is_strict_and_reflected(inverse):
    def run(end, thin=True):
        src = [*Y[:-1], end]
        x = fixture([40 - v if inverse else v for v in src])
        return scan(x, P, L, asof=x[-1].close_at, thin=thin)

    assert not run(13)
    assert not run(12.99, False)
    assert run(12.99)[0][0] == RULES[int(inverse)]


def test_no_duplicate_reentry_gap_or_unfinished():
    x = fixture(Y + [16, 12, 17, 9])
    assert len(scan(x, P, L, asof=x[-1].close_at)) == 1
    gap = fixture(Y, 5)
    assert not scan(gap, P, L, asof=gap[-1].close_at)
    with pytest.raises(ValueError):
        scan(x, P, L, asof=x[-2].close_at)


def test_minimum_independent_per_rule():
    assert not scores([])["meets"]
    assert not scores([(1, 1)] * 79 + [(1, 0)] * 21)["meets"]
    assert not scores([(1, 1)] * 84 + [(0, 1)] * 16)["meets"]
    assert scores([(1, 1)] * 68 + [(1, 0)] * 17 + [(0, 1)] * 12)["meets"]
