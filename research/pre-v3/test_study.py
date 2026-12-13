import numpy as np
import pytest

from study import confirm, dc, pip_indices, rank_scores, sketch


def test_highest_vertical_error_and_tie():
    assert pip_indices([0, 3, 0, 3, 0], 3) == [0, 1, 4]
    assert pip_indices([0, 3, 0, 3, 0], 5) == [0, 1, 2, 3, 4]


def test_directional_reversal_before_recording():
    assert dc([10, 20, 19.8]) == []
    assert dc([10, 20, 19.8, 10]) == [(1, "peak")]
    assert dc([20, 10, 10.1, 20]) == [(1, "trough")]


@pytest.mark.parametrize("method", ["LOCAL", "PIP", "DC"])
def test_first_break_only(method):
    def check(v):
        return confirm(v, "DB", method, 0.125)

    assert check([10, 4, 8, 4, 9])
    assert not check([10, 4, 8, 4, 8])
    assert not check([10, 4, 8, 4, 9, 10])
    assert not check([10, 4, 8, 5, 9])
    assert confirm([10, 4, 8, 5, 9], "DB", method, 0.25)
    assert confirm([10, 16, 12, 16, 11], "DT", method, 0.125)
    assert confirm([5, 10, 7, 14, 7, 10, 5], "HS", method, 0.125)
    assert confirm([15, 10, 13, 6, 13, 10, 15], "IH", method, 0.125)
    assert not confirm([4] * 7, "HS", method, 0.125)


def test_screen_y_inversion_and_duplicate_x():
    curve = sketch("(0,9)(1,7)(1,3)(2,1)")
    assert np.allclose(curve, np.linspace(0, 1, 32))
    with pytest.raises(ValueError):
        sketch("(0,9)(1,9)")


def test_rank_ties():
    d = np.ones((8, 8))
    top, mrr = rank_scores(d)
    assert np.allclose(top, 1 / 8)
    assert np.allclose(mrr, np.mean(1 / np.arange(1, 9)))
    d = 1 - np.eye(8)
    top, mrr = rank_scores(d)
    assert np.allclose(top, 1) and np.allclose(mrr, 1)
