"""Regression checks for a disjoint extension of the frozen 18-pattern pilot."""

from datetime import date, timedelta

import numpy as np
import pytest

from dataset import expand18 as ex
from dataset import labels18, sample18


def case(asset, day):
    return sample18.Case(asset, day, "challenge", 3, np.tile([3.0, 5.0, 1.0, 2.0], (38, 1)))


def test_overlap_check_includes_full_history_and_all_versions():
    end = date(2022, 9, 1)
    first = case("A", end)
    ex.check_disjoint([first, case("B", end), case("A", end + timedelta(days=38))])
    for diff in (0, 1, -37, 37):
        with pytest.raises(ValueError):
            ex.check_disjoint([first, case("A", end + timedelta(days=diff))])
    with pytest.raises(ValueError):
        ex.check_disjoint([case("A", sample18.CUT)])


def test_changed_prices_and_incomplete_archives_fail_closed(tmp_path):
    path = tmp_path / "ASSET-USD-86400"
    path.mkdir()
    with pytest.raises(FileNotFoundError):
        list(ex.extra_series(tmp_path, {"ASSET": "wrong"}))
    with pytest.raises(ValueError):
        ex.validate("ASSET", [[1609459200, 8, 14, 9, 10, 4]], "incorrect")
    with pytest.raises(ValueError):
        ex.validate("ASSET", [[1609459200, 12, 14, 9, 10, 4]], None)


def test_retrieval_prefers_clear_shapes_and_ignores_other_cases():
    def example(tail):
        arr = np.array([130] * (38 - len(tail)) + tail, dtype=float)
        return np.column_stack((arr, arr + 1, arr - 1, arr))

    ih = example([144, 135, 120, 108, 98, 106, 111, 100, 80, 96, 111, 105, 98, 109, 118])
    db = example([140, 135, 120, 100, 90, 101, 113, 102, 91, 100, 118])
    control = example(list(range(80, 118)))
    result = ex.priority(np.stack([ih, db, control]))
    assert result.shape == (3, 9)
    assert result[0, 1] > max(result[1, 1], result[2, 1])
    assert result[1, 0] > result[2, 0]
    np.testing.assert_allclose(result[0], ex.priority(ih[None])[0])
    assert np.isfinite(ex.priority(np.ones((1, 38, 4)))).all()


def test_separate_addition_ballot_keeps_original_answers_and_unasked_cells():
    a = case("A", date(2024, 2, 19))
    b = case("B", date(2025, 6, 20))

    def ballot(c, pick):
        p = labels18.packet([c], "pilot")
        return {"role": "pilot", "batch": p["batch"], "answers": dict.fromkeys(p["cases"], pick)}

    y, status = ex.join([a], [b], ballot(a, "10"), ballot(b, "?1"))
    assert y[:, 6:8].tolist() == [[1, 0], [-1, 1]]
    assert (y[:, :6] == -2).all() and status[1, 6] == "unsure"
    with pytest.raises(ValueError):
        ex.join([a], [b], ballot(a, "01"), ballot(a, "01"))
    with pytest.raises(ValueError):
        ex.join([a], [a], ballot(a, "01"), ballot(a, "10"))


def test_frozen_extension_alignment_quotas_and_positive_coverage():
    if not ex.INPUT.is_dir() or not sample18.FOLDER.is_dir():
        pytest.skip("Private daily archives not present")
    old, new = ex.expanded()
    assert len(old) == 336 and len(new) == 576
    assert not {c.asset for c in old} & {c.asset for c in new}
    src = {s: dict(zip(days, prices, strict=True)) for s, days, prices in ex.extra_series()}
    seen = set()
    for c in new:
        assert len(c.x) == 38
        for j, row in enumerate(c.x):
            day = c.day - timedelta(days=37 - j)
            assert (c.asset, day) not in seen
            seen.add((c.asset, day))
            assert np.array_equal(row, src[c.asset][day])
    y, state = ex.labels(old, new)
    earlier = labels18.pilot(old, labels18.RESEARCH / "pilot.json")
    assert np.array_equal(y[:336], earlier[0])
    assert np.array_equal(state[:336], earlier[1])
    assert int((y != -2).sum()) == 2848
    for split in ("dev", "test"):
        select = np.array([c.split == split for c in new])
        part = [c for c in new if c.split == split]
        assert sum(c.family is None for c in part) == 8
        assert [sum(c.family == f for c in part) for f in range(9)] == [
            32,
            40,
            24,
            24,
            40,
            32,
            40,
            24,
            24,
        ]
        assert ((y[336:][select] == 1).sum(axis=0) > 0).all()
