from datetime import date, timedelta

import pytest
from conftest import ohlc

from app.market import parse

START = date(2020, 7, 1)
DAY = timedelta(days=1)


def example(missing=None, extra=0):
    return parse(
        [
            ohlc(START + i * DAY, 40 + i if i < 19 else 9999)
            for i in range(19 + extra)
            if i != missing
        ],
        START,
        START + 60 * DAY,
    )


def test_t41_complete_windows_ignore_future_and_keep_flat_days():
    from review.panel import windows

    complete = windows(example())
    assert len(complete) == 3
    assert complete[START + 16 * DAY] == tuple(i / 16 for i in range(17))
    assert not windows(example(missing=5))
    assert windows(example(extra=1))[START + 18 * DAY] == complete[START + 18 * DAY]
    flat = example()
    for bar in flat:
        bar.close = 20
    assert set(windows(flat)[START + 16 * DAY]) == {0.5}


def test_t41_reviewer_sees_opaque_codes_and_a_different_order():
    from review.panel import blind

    data = {START + i * DAY: (i,) for i in range(20)}
    first = blind(data, "a" * 64, "A")
    other = blind(data, "a" * 64, "B")
    assert first == blind(data, "a" * 64, "A")
    assert len(first) == len(data)
    assert set(first.values()) == set(data)
    assert set(first).isdisjoint(other)
    assert list(first.values()) != list(other.values())
    assert all(len(code) == 12 and "-" not in code for code in first)


def test_t41_frozen_series_refuses_changed_price():
    from review.panel import freeze, verify

    series = freeze(example())
    verify(series, series.dataset_hash)
    series.bars[-1].close += 1
    with pytest.raises(ValueError, match="hash"):
        verify(series, series.dataset_hash)


def test_t41_disagreement_and_uncertainty_are_not_negative():
    from review.panel import consensus

    left = {1: "DB", 2: "NONE", 3: "?", 4: "DT", 5: "DB+IH"}
    right = {1: "DB", 2: "IH", 3: "?", 4: "?", 5: "DB+IH"}
    assert consensus(left, right) == {1: "DB", 2: "?", 3: "?", 4: "?", 5: "DB+IH"}
    with pytest.raises(ValueError):
        consensus(left, {1: "DB"})


def test_t41_score_excludes_warmup_uncertain_and_unlabelled_days():
    from review.panel import evaluate

    labels = {1: "DB", 2: "NONE", 3: "?", 4: "IH", 5: "DB+IH"}
    # DB TP 1, FP 2, FN 5. IH TP 5, FN 4. Two omitted hits.
    metrics = evaluate(labels, {"double_bottom": {0, 1, 2, 3}, "inverse_head_shoulders": {5}})
    assert (metrics.tp, metrics.fp, metrics.fn, metrics.tn, metrics.excluded) == (2, 1, 2, 11, 2)
    assert metrics.f1 == pytest.approx(4 / 7)
    assert evaluate({1: "NONE"}, {}).f1 is None


def test_t41_workbook_hides_dates_prices_predictions_and_detects_bad_votes(tmp_path):
    import zipfile

    from openpyxl import load_workbook

    from review.panel import blind, windows
    from review.workbook import export, read

    data = windows(example())
    key = blind(data, "f" * 64, "A")
    path = tmp_path / "panel.xlsx"
    export(path, data, key, "A")
    with zipfile.ZipFile(path) as z:
        xml = b"".join(z.read(n) for n in z.namelist() if n.endswith(".xml"))
        assert b"2020-07-" not in xml and b"engine_version" not in xml
        assert len([n for n in z.namelist() if n.startswith("xl/media/")]) == 3
    with pytest.raises(ValueError, match="answer"):
        read(path, key, "A")
    with pytest.raises(ValueError, match="reviewer"):
        read(path, key, "B")
    wb = load_workbook(path)
    sheet = wb["Penilaian"]
    for i, choice in enumerate(("DB", "NONE", "?"), 5):
        sheet[f"C{i}"] = choice
    wb.save(path)
    assert read(path, key, "A") == dict(zip(key.values(), ["DB", "NONE", "?"], strict=True))
    wb = load_workbook(path)
    sheet = wb["Penilaian"]
    sheet["C5"] = "=1+1"
    wb.save(path)
    with pytest.raises(ValueError, match="answer"):
        read(path, key, "A")
    wb = load_workbook(path)
    sheet = wb["Penilaian"]
    sheet["C5"] = "DB"
    sheet["A6"] = sheet["A5"].value
    wb.save(path)
    with pytest.raises(ValueError, match="case"):
        read(path, key, "A")


def test_t41_export_rejects_overwriting_existing_reviews(tmp_path):
    from review.workbook import export

    path = tmp_path / "existing.xlsx"
    path.write_text("preserve")
    with pytest.raises(FileExistsError):
        export(path, {}, {}, "A")
    assert path.read_text() == "preserve"


def test_t41_pilot_panel_is_complete_frozen_and_precedes_t35_and_t40(tmp_path):
    from collections import Counter

    from review.study import PILOT, codes, pilot

    labels = pilot()
    assert len(labels) == 615
    assert (min(labels), max(labels)) == (date(2020, 4, 26), date(2021, 12, 31))
    assert Counter(labels.values()) == {"NONE": 547, "?": 40, "DB": 13, "DT": 12, "HS": 1, "IH": 2}
    assert set(labels) == set(codes("A").values()) == set(codes("B").values())
    corrupted = tmp_path / "changed.csv"
    corrupted.write_text(PILOT.read_text().replace("NONE", "DB", 1))
    with pytest.raises(ValueError, match="checksum"):
        pilot(corrupted)


def test_t41_different_reviewer_orders_merge_by_day(tmp_path):
    import csv

    from openpyxl import Workbook, load_workbook

    from review.report import combine
    from review.study import codes, merge

    files = []
    dates = sorted(codes("A").values())
    for reviewer, first in [("A", ["DT", "DB", "IH", "?"]), ("B", ["DT", "DT", "?", "?"])]:
        wb = Workbook()
        sheet = wb.active
        sheet.title = "Penilaian"
        sheet["D1"] = reviewer
        by_day = dict(zip(dates[:4], first, strict=True))
        for row, (case, day) in enumerate(codes(reviewer).items(), 5):
            sheet.cell(row, 1, case)
            sheet.cell(row, 3, by_day.get(day, "NONE"))
        path = tmp_path / f"{reviewer}.xlsx"
        wb.save(path)
        files.append(path)
    left, right, agreed = merge(*files)
    assert [agreed[d] for d in dates[:5]] == ["DT", "?", "?", "?", "NONE"]
    assert left[dates[1]] == "DB" and right[dates[1]] == "DT"
    with pytest.raises(ValueError, match="reviewer"):
        merge(*reversed(files))
    target = tmp_path / "BackSketch-Consensus.csv"
    combine(*files, target)
    data = list(csv.DictReader(target.read_text().splitlines()))
    assert len(data) == 615
    assert data[1] == {
        "confirmation_date": dates[1].isoformat(),
        "A": "DB",
        "B": "DT",
        "consensus": "?",
    }
    with pytest.raises(FileExistsError):
        combine(*files, target)

    wb = load_workbook(files[0])
    sheet = wb["Penilaian"]
    sheet["A5"], sheet["A6"] = sheet["A6"].value, sheet["A5"].value
    wb.save(files[0])
    with pytest.raises(ValueError, match="case"):
        merge(*files)


def test_t41_offline_result_matches_full_calendar_and_rejects_changes(tmp_path):
    from review.panel import evaluate
    from review.report import REPORT, predictions, v3_reference
    from review.study import pilot

    engines = predictions()
    assert set(engines) == {"1.0.0", "2.0.0", "3.0.0"}
    for version, counts in [
        ("1.0.0", (2, 1, 26, 2271, 2)),
        ("2.0.0", (3, 4, 25, 2268, 2)),
        ("3.0.0", (12, 7, 16, 2265, 3)),
    ]:
        score = evaluate(pilot(), engines[version])
        assert (score.tp, score.fp, score.fn, score.tn, score.excluded) == counts
    corrupt = tmp_path / "bad.csv"
    corrupt.write_text(REPORT.read_text().replace("2020-04-11", "2020-04-10"))
    with pytest.raises(ValueError, match="checksum"):
        predictions(corrupt)
    with pytest.raises(ValueError, match="checksum"):
        v3_reference(corrupt)


def test_t41_reports_uncertainty_and_coverage_for_scored_days(capsys):
    from review.report import summarize

    labels = {START: "DB", START + DAY: "NONE", START + 2 * DAY: "?"}
    summarize(labels, {"3.0.0": {"double_bottom": set(labels)}})
    out = capsys.readouterr().out
    assert "precision 50.00%" in out and "recall 100.00%" in out
    assert "coverage 66.67%" in out and "FP/100d 50.00" in out
    summarize({START: "?"}, {"3.0.0": {}})
    assert "FP/100d n/a" in capsys.readouterr().out


def test_t41_cache_does_not_fall_back_to_network(monkeypatch, tmp_path):
    from review.study import cached_rows

    monkeypatch.setenv("BACKSKETCH_REVIEW_DIR", str(tmp_path))
    with pytest.raises(FileNotFoundError):
        cached_rows()
