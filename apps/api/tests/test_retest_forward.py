from datetime import timedelta

import pytest

from dataset.sources import DAY, Candle, midnight


def bars(start, n):
    return [Candle(midnight(start) + i * DAY, 10, 12, 9, 11, 1) for i in range(n)]


def test_first_batch_accepts_only_complete_new_daily_windows():
    from focus3.retest_forward import FIRST_DAY, panel

    source = bars(FIRST_DAY - timedelta(days=37), 44)
    rows = panel(source, FIRST_DAY, asof=midnight(FIRST_DAY + timedelta(days=7)))
    assert [r["day"] for r in rows] == [
        (FIRST_DAY + timedelta(days=i)).isoformat() for i in range(7)
    ]
    assert all(len(r["bars"]) == 38 for r in rows)
    with pytest.raises(ValueError, match="closed"):
        panel(source, FIRST_DAY, asof=midnight(FIRST_DAY + timedelta(days=6)))
    with pytest.raises(ValueError, match="missing"):
        panel(source[:10] + source[11:], FIRST_DAY, asof=midnight(FIRST_DAY + timedelta(days=7)))
    with pytest.raises(ValueError, match="batch"):
        panel(source, FIRST_DAY - timedelta(days=1), asof=midnight(FIRST_DAY + timedelta(days=14)))


def test_cumulative_results_refuse_overlapping_batches():
    from focus3.retest_forward import combined

    r = {"day": "2026-12-15"}
    with pytest.raises(ValueError, match="overlap"):
        combined([[r], [r]])
    assert combined([[r], [{"day": "2026-12-22"}]]) == [r, {"day": "2026-12-22"}]


def test_score_records_blind_consensus_and_refuses_overlap(tmp_path, monkeypatch):
    import json

    from focus3 import retest_forward as fwd
    from stage1.panels import manifest

    monkeypatch.setattr(fwd, "LOCAL3", tmp_path)
    monkeypatch.setattr(fwd, "OUT", tmp_path)
    start = fwd.FIRST_DAY
    asof = midnight(start + timedelta(days=1))
    key = fwd.names(start, start)
    history = bars(start - timedelta(days=37), 38)
    data = fwd.panel(history, start, end=start, asof=asof)
    (tmp_path / "raw").mkdir()
    (tmp_path / "raw" / f"{key}.json").write_text(
        json.dumps([[c.time, c.low, c.high, c.open, c.close, c.volume] for c in history])
    )
    (tmp_path / f"{key}.json").write_text(json.dumps(manifest(data)))
    folder = tmp_path / key
    folder.mkdir()
    for by in ("A", "B"):
        (folder / f"{by}.tsv").write_text("id\tt\tnote\n1\tN\tFlat chart\n", encoding="utf8")
    fwd.score(start, start, asof)
    metrics = fwd.load_csv(tmp_path / "retest-forward-metrics.csv")[0]
    assert (metrics["n"], metrics["tn"], metrics["precision"], metrics["target"]) == (
        "1",
        "1",
        "",
        "0",
    )
    duplicate = tmp_path / "retest-forward-another-decisions.csv"
    duplicate.write_bytes((tmp_path / f"{key}-decisions.csv").read_bytes())
    with pytest.raises(ValueError, match="overlap"):
        fwd.score(start, start, asof)
