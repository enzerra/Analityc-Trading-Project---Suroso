from datetime import timedelta

import pytest


def test_weeks_have_four_dates_and_sampling_does_not_depend_on_end():
    from focus3.resistance_forward import FIRST_DAY, selected_dates

    short = selected_dates(FIRST_DAY + timedelta(days=9))
    longer = selected_dates(FIRST_DAY + timedelta(days=20))
    assert len(longer) == len(set(longer)) == 12
    assert short == [d for d in longer if d <= FIRST_DAY + timedelta(days=9)]
    assert not selected_dates(FIRST_DAY - timedelta(days=1))


def test_consistency_needs_two_completed_blocks_and_thresholds():
    from focus3.resistance_forward import FIRST_DAY, assessment

    records = [
        {
            "day": (FIRST_DAY + timedelta(days=i)).isoformat(),
            "label": int(i % 28 < 5),
            "new": int(i % 28 < 5),
        }
        for i in range(84)
    ]
    assert not assessment(records[:28])["consistent"]
    assert assessment(records[:56])["consistent"]
    records[28]["new"] = records[29]["new"] = 0
    assert not assessment(records[:56])["consistent"]
    assert not assessment(records)["consistent"]
    assert not assessment([])["consistent"]
    with pytest.raises(ValueError, match="Duplicate"):
        assessment([records[0], records[0]])


def test_prepare_score_and_retry_require_two_ballots(tmp_path, monkeypatch):
    from dataset.sources import DAY, midnight
    from focus3 import resistance_forward as fwd
    from scripts.blind316 import freeze

    monkeypatch.setattr(fwd, "PRIVATE", tmp_path)
    d = fwd.selected_dates(fwd.FIRST_DAY + timedelta(days=6))[0]
    t = midnight(d)
    folder = tmp_path / d.isoformat()
    folder.mkdir()
    freeze(folder / "source.json", [[t + i * DAY, 9, 12, 10, 11, 1] for i in range(-37, 1)])
    path = fwd.prepare(d, t + DAY)
    assert path.name == "001.png" and path.is_file()
    note = "id\tr\tnote\n1\tN\tNo test of a high\n"
    (folder / "A.tsv").write_text(note, encoding="utf8")
    with pytest.raises(FileNotFoundError):
        fwd.score_day(d, t + DAY)
    assert fwd.records_and_pending(d) == ([], [d])
    (folder / "B.tsv").write_text(note, encoding="utf8")
    result = fwd.score_day(d, t + DAY)
    assert result["cumulative"]["tn"] == 1
    assert result["cumulative"]["precision"] is None
    assert result == fwd.score_day(d, t + DAY)
    assert not fwd.records_and_pending(d)[1]
