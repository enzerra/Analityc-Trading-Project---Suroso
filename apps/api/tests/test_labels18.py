"""Blind annotations must not reveal answers or turn a missing response into a negative."""

import json
from datetime import date, timedelta

import numpy as np
import pytest

from dataset import labels18 as panel
from dataset import sample18 as sampler


def series(n):
    days = [date(2023, 1, 1) + timedelta(days=j) for j in range(n)]
    x = np.array([[20 + i, 25 + i, 18 + i, 24 + i] for i in range(n)], dtype=float)
    return days, x


def examples():
    days, x = series(77)
    return [
        panel.Case("TEST", days[37], "random", None, x[:38]),
        panel.Case("TEST", days[76], "challenge", 3, x[-38:]),
    ]


def test_gap_future_and_split_boundary_excluded():
    days, x = series(82)
    days[38:] = [d + timedelta(days=1) for d in days[38:]]
    indices = sampler.eligible(days, x)
    assert list(indices) == [37, 75, 76, 77, 78, 79, 80, 81]
    assert sampler.eligible([d + timedelta(days=360) for d in series(38)[0]], x[:38]).size == 1
    assert not sampler.eligible(
        [date(2024, 5, 20) + timedelta(days=j) for j in range(38)], x[:38]
    ).size
    assert np.array_equal(
        sampler.ranks(x[None, :38])[0], sampler.ranks(np.stack((x[:38], x[38:76] * 20)))[0]
    )
    corrupt = x.copy()
    corrupt[0, 1] = 0
    with pytest.raises(ValueError):
        sampler.eligible(days, corrupt)


def test_payload_is_blind_and_binds_role_window_and_questions():
    cases = examples()
    a, b = [panel.packet(cases, r) for r in ("A", "B")]
    assert a == panel.packet(cases, "A")
    assert not set(a["cases"]) & set(b["cases"])
    for k, record in a["cases"].items():
        assert len(k) >= 12 and set(record) == {"x", "ask"}
        assert len(record["x"]) == 38
        assert np.min(record["x"]) == 0 and np.max(record["x"]) == 1
        assert record["ask"] in (list(range(18)), [6, 7])
    assert not any(
        v in json.dumps(a)
        for v in ("TEST", "2023-", "close_at", "score", "direction", "target", "challenge")
    )
    cases[0].x[-1, 3] += 0.5
    assert panel.packet(cases, "A")["batch"] != a["batch"]


def ballot(role, first, second):
    p = panel.packet(examples(), role)
    return {
        "batch": p["batch"],
        "role": role,
        "answers": {
            k: first if len(case["ask"]) == 18 else second for k, case in p["cases"].items()
        },
    }


def test_consensus_per_cell_tracks_conflict_abstention_and_unasked():
    a = ballot("A", "110?1" + "0" * 13, "10")
    b = ballot("B", "10011" + "0" * 13, "?0")
    y, states = panel.consensus(examples(), a, b)
    assert y[0, :5].tolist() == [1, -1, 0, -1, 1]
    assert y[1].tolist() == [-2] * 6 + [-1, 0] + [-2] * 10
    assert states[0, :5].tolist() == ["agree", "conflict", "agree", "unsure", "agree"]
    assert states[1, 0] == "unasked"
    with pytest.raises(ValueError):
        panel.consensus(examples(), a, a)
    with pytest.raises(ValueError):
        panel.consensus(examples(), b, a)


@pytest.mark.parametrize("bad", ["", "0", "01?", "2?", " 1", None, False])
def test_wrong_answer_shape_and_missing_ids_rejected(bad):
    with pytest.raises(ValueError):
        panel.decode(examples(), ballot("A", "0" * 18, bad), "A")
    payload = ballot("B", "1" * 18, "10")
    for obj in [
        dict(payload, batch="x"),
        dict(payload, answers={}),
        dict(payload, answers={**payload["answers"], "extra": "10"}),
    ]:
        with pytest.raises(ValueError):
            panel.decode(examples(), obj, "B")


def test_archive_preserves_mask_and_rejects_tampering(tmp_path):
    a = ballot("A", "10" + "?" * 16, "10")
    b = ballot("B", "10" + "?" * 16, "01")
    y, states = panel.consensus(examples(), a, b)
    root = tmp_path / "pair"
    panel.save(root, examples(), y, states, "consensus")
    panel.verify(root, examples(), y, states, "consensus")
    with np.load(root / "labels.npz", allow_pickle=False) as data:
        assert data["ohlc"].shape == (2, 38, 4)
        assert data["y"].shape == (2, 18)
        assert data["day"].tolist() == ["2023-02-07", "2023-03-18"]
        assert data["y"][1, 6] == -1
    with pytest.raises(FileExistsError):
        panel.save(root, examples(), y, states, "consensus")
    (root / "labels.csv").write_text("junk")
    with pytest.raises(ValueError):
        panel.verify(root, examples(), y, states, "consensus")


def test_real_sample_uses_only_bars_through_d_and_never_shares_a_candle():
    from dataset.sample18 import FOLDER, sample, series

    if not FOLDER.is_dir():
        pytest.skip("Private daily series unavailable")
    cases = sample()
    raw = {a: dict(zip(days, x, strict=True)) for a, days, x in series()}
    seen = set()
    assert len(cases) == 336
    assert len({c.asset for c in cases}) == 11
    for c in cases:
        for offset, row in enumerate(c.x):
            day = c.day - timedelta(days=37 - offset)
            assert (c.asset, day) not in seen
            seen.add((c.asset, day))
            assert np.array_equal(row, raw[c.asset][day])
    for split in ("dev", "test"):
        part = [c for c in cases if c.split == split]
        assert sum(c.family is None for c in part) == 24
        assert all(sum(k in c.ask for c in part) == 40 for k in range(18))
    y, states = panel.pilot(cases, panel.RESEARCH / "pilot.json")
    assert ((y == 1).sum(axis=0) > 0).all() and ((y == 0).sum(axis=0) > 0).all()
    assert int((y != -2).sum()) == 1440
    assert not (states == "agree").any()


def test_review_pages_exclude_keys_and_annotations(tmp_path):
    out = tmp_path / "review"
    panel.export(examples(), out)
    for role in "AB":
        page = (out / f"Penilai-{role}.html").read_text(encoding="utf8")
        raw = page.split('<script type="application/json" id="data">')[1].split("</script>")[0]
        assert json.loads(raw) == panel.packet(examples(), role)
        assert "2023-02" not in page
        assert "TEST" not in raw


def test_reject_duplicate_keys_in_ballot(tmp_path):
    path = tmp_path / "answers.json"
    path.write_text('{"answers":{"k":"11","k":"10"}}')
    with pytest.raises(ValueError, match="Duplicate"):
        panel.read(path)
