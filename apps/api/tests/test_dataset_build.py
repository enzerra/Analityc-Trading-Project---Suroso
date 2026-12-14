import json
from datetime import date

import numpy as np
import pytest
from test_dataset_features import market

from dataset.sources import DAY


def test_write_split_numeric_inputs_and_nullable_targets(tmp_path):
    from dataset.build import write_series

    out = tmp_path / "demo"
    meta = write_series(out, market(100), DAY, 0)
    assert meta["candles"] == 100 and meta["examples"] == 67
    assert meta["labels"]["14d"]["ok"] == 53
    with (
        np.load(out / "X.npz", allow_pickle=False) as x,
        np.load(out / "y.npz", allow_pickle=False) as y,
    ):
        assert x["curve"].shape == (67, 32)
        np.testing.assert_array_equal(x["close_at"], y["close_at"])
        assert x["curve"][0, 0] == 0 and x["curve"][0, -1] == 1
        assert not any(name.startswith(("status_", "direction_", "return_")) for name in x)
        assert y["direction_7d"][-1] == "" and np.isnan(y["return_7d"][-1])
        assert np.isfinite(x["volume_ratio"]).all()
    with pytest.raises(FileExistsError):
        write_series(out, market(100), DAY, 0)


def test_historical_labels_do_not_convert_unknown_or_ambiguous_to_negative():
    from dataset.build import label_matrix

    days = [date(2020, 4, d) for d in (26, 27, 28, 29, 30)]
    ai = {days[0]: "DB+IH", days[1]: "NONE", days[2]: "?"}
    chosen = {(days[3], "DT"): 0, (days[4], "HS"): 1}
    mat = label_matrix(days, ai, chosen)
    assert mat.tolist() == [[1, 0, 0, 1], [0, 0, 0, 0], [-1] * 4, [-1, 0, -1, -1], [-1, -1, 1, -1]]


def test_verification_checks_artifacts_and_source_revisions(tmp_path):
    from dataset.build import check_input, fingerprint, verify_output

    f = tmp_path / "test.bin"
    f.write_bytes(b"known")
    manifest = {"sha256": fingerprint(tmp_path)}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    verify_output(tmp_path)
    f.write_bytes(b"edited")
    with pytest.raises(ValueError, match="checksum"):
        verify_output(tmp_path)
    with pytest.raises(ValueError, match="input"):
        check_input("SOL", b"unverified")


def test_walk_forward_keeps_calendar_day_labels_inside_their_fold(tmp_path):
    from dataset.build import write_series
    from dataset.folds import walk_forward

    series = tmp_path / "demo"
    write_series(series, market(1200), DAY, 0)
    folds = list(walk_forward(series, 14))
    assert [f[0] for f in folds] == ["2024", "2025", "2026"]
    for name, (x, y), (xt, yt) in folds:
        assert max(x["close_at"]) < name
        assert {t[:4] for t in xt["close_at"]} == {name}
        assert len(y) == len(x["curve"]) and len(yt) == len(xt["curve"])
        assert set(y) == set(yt) == {"up"}
        assert not any(k.startswith("return_") for k in x)
    assert folds[0][1][0]["close_at"][-1] == "2023-12-17T00:00:00Z"
    with pytest.raises(ValueError):
        list(walk_forward(series, 12))
