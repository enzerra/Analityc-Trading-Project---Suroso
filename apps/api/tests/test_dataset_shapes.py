import numpy as np
import pytest


def test_generated_patterns_reproducible_and_separate_failed_breakouts():
    from dataset.shapes import synthetic

    curves, labels = synthetic(20)
    assert curves.shape == (100, 32) and np.isfinite(curves).all()
    np.testing.assert_array_equal(curves, synthetic(20)[0])
    assert len(np.unique(curves, axis=0)) == 100
    assert set(labels) == {"DB", "DT", "HS", "IH", "no_break"}
    for code in ("DB", "DT", "HS", "IH"):
        sub = curves[labels == code]
        assert len(sub) == 20
        line = sub[:, 1:-1]
        if code in ("DB", "IH"):
            assert np.all(sub[:, -1] > line.max(axis=1))
        else:
            assert np.all(sub[:, -1] < line.min(axis=1))


def test_sketch_resampling_handles_duplicate_x_and_flips_y():
    from dataset.shapes import sketch

    q = sketch("(0,90)(0,110)(31,0)")
    np.testing.assert_allclose(q, np.linspace(0, 1, 32), atol=1e-6)
    with pytest.raises(ValueError):
        sketch("(0,90)(8,90)")


def test_qetch_splits_participants_and_removes_identifiers():
    from dataset.shapes import TASKS, sketches

    rows = [
        {
            "WorkerId": f"private{id}",
            **{f"Answer.{task}-drawpts": f"(0,90)(9,{id + 2})(31,0)" for task in TASKS},
        }
        for id in range(20)
    ]
    data = sketches(rows)
    assert set(data) == {"x", "task", "split", "group"}
    assert data["x"].shape == (160, 32)
    assert set(data["split"]) == {"train", "validation", "test"}
    for group in set(data["group"]):
        ix = data["group"] == group
        assert len(set(data["split"][ix])) == 1 and set(data["task"][ix]) == set(TASKS)
    assert all(not arr.dtype.hasobject and b"private" not in arr.tobytes() for arr in data.values())
    with pytest.raises(ValueError):
        sketches(rows + [rows[0]])
