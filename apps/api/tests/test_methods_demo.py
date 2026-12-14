import csv
import json
from copy import deepcopy

import pytest
from test_methods_api import seed

from scripts.methods_demo import audit, collect, review_samples, write_reports


def test_demo_accepts_current_profile_and_verifies_eligible_days(client):
    from test_methods_api import catalog

    seed(client)
    catalog(client, "3.1.4")
    data = collect(
        client,
        "2025-01-01",
        "2025-02-19",
        [14],
        ["bullish", "bearish"],
        ["double", "shoulders", "engulfing", "triple"],
        0,
    )
    audit(data)
    assert data["engine_version"] == "3.1.4"


def test_frozen_source_does_not_fabricate_missing_days(tmp_path):
    from datetime import date

    from scripts.methods_server import frozen_source

    live = lambda *_: "live"
    assert frozen_source(tmp_path, live) is live
    (tmp_path / "ohlc_2022-01-01.json").write_text("[]")
    with pytest.raises(ValueError, match="T35"):
        frozen_source(tmp_path, live)
    from app.config import ROOT

    folder = ROOT / ".local/history/T35"
    if folder.exists():
        fetch = frozen_source(folder, live)
        assert fetch(date(2022, 1, 1), date(2025, 12, 31), 0) != "live"
        assert fetch(date(2026, 1, 1), date(2026, 1, 2), 0) == "live"


def test_demo_recalculates_raw_outcomes_and_renders_offline(client, tmp_path):
    seed(client)
    data = collect(
        client,
        "2025-01-01",
        "2025-02-19",
        [7, 14, 30],
        ["bullish", "bearish"],
        ["retest", "pin-bar"],
        0,
    )
    assert len(data["reports"]) == 3
    assert len(data["reports"][0]["items"]) == 2
    audit(data)
    examples = review_samples(data)
    assert examples and all(r["bars"][-1]["date"] == r["date"] for r in examples)
    assert all("outcome" not in r and "return_pct" not in r for r in examples)
    write_reports(data, tmp_path)
    html = (tmp_path / "BackSketch.html").read_text(encoding="utf8")
    assert "2025-02-19" in html and "Pin Bar" in html and "bs_session" not in html
    assert "evaluation_price" not in (tmp_path / "Penilaian.html").read_text(encoding="utf8")
    for field, value in [("outcome", "incorrect"), ("evaluation_price", 77), ("return_pct", 999)]:
        edited = deepcopy(data)
        row = edited["reports"][0]["items"][0]["matches"][0]
        row[field] = value if row[field] != value else "correct"
        with pytest.raises(ValueError):
            audit(edited)
    edited = deepcopy(data)
    edited["reports"][0]["items"][1]["common"]["bullish"]["correct"] = 1000
    with pytest.raises(ValueError):
        audit(edited)


def test_single_method_without_evaluable_matches(client, tmp_path):
    seed(client)
    data = collect(client, "2025-01-01", "2025-02-19", [30], ["bullish"], ["retest"], 0)
    audit(data)
    assert data["reports"][0]["items"][0]["full"]["bullish"]["accuracy_pct"] is None
    write_reports(data, tmp_path)
    with (tmp_path / "historis.csv").open(encoding="utf8") as file:
        (one,) = csv.DictReader(file)
    assert one["pattern"] == "bullish_retest" and one["scope"] == "full"
    assert one["evaluated"] == "0" and one["baseline_days"] == "0"
    assert one["success_pct"] == one["baseline_pct"] == one["difference_pp"] == ""
    with pytest.raises(ValueError):
        collect(client, "2025-01-01", "2025-02-19", [30], ["bullish"], ["missing"], 0)


def test_history_counts_actual_moves_separately_from_strict_direction_success(client, tmp_path):
    from conftest import ohlc
    from test_methods_api import catalog
    from test_presets import START

    from app.schemas import DAY

    prices = {7: 102, 8: 101, 9: 99, 11: 98, 12: 99, 48: 102}
    bars = {i: ohlc(START + i * DAY, prices.get(i, 100)) for i in range(50) if i != 10}
    for i in [0, 1, 2, 3, 6, 41, 49]:
        bars[i][1:] = [98, 101, 85, 100]
    for i in [4, 5]:
        bars[i][1:] = [102, 115, 99, 100]
    client.app.state.fetch = lambda *_: list(bars.values())
    catalog(client, "3.1.5")
    data = collect(
        client,
        "2025-01-01",
        "2025-02-19",
        [7, 14],
        ["bullish", "bearish"],
        ["pin-bar", "support"],
        1,
    )
    write_reports(data, tmp_path)
    with (tmp_path / "historis.csv").open(encoding="utf8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 16
    result = {(r["pattern"], r["scope"], int(r["horizon_days"])): r for r in rows}
    up = result["bullish_pin_bar", "full", 7]
    assert (up["found"], up["evaluated"], up["unresolved"]) == ("7", "5", "2")
    assert (up["up"], up["down"], up["flat"]) == ("3", "1", "1")
    assert (up["correct"], up["incorrect"], float(up["success_pct"])) == ("2", "3", 40)
    # D=0..42 except D=3 (target missing) and D=10 (no close).
    # Above +1% on days 0, 9, 11, 12, 41 only. Day 1 is exactly +1%.
    assert (up["baseline_hits"], up["baseline_days"]) == ("5", "41")
    assert float(up["baseline_pct"]) == 12.2
    assert float(up["difference_pp"]) == 27.8
    down = result["bearish_pin_bar", "full", 7]
    assert (down["down"], down["correct"], down["baseline_hits"]) == ("2", "1", "2")
    assert float(down["success_pct"]) == 50
    # After the gap only days 41 and 42 have 30 preceding days and a 7-day close.
    common = result["bullish_pin_bar", "common", 7]
    assert (common["found"], common["baseline_days"], common["baseline_hits"]) == ("1", "2", "1")
    assert float(common["difference_pp"]) == 50
    assert result["bearish_pin_bar", "common", 7]["success_pct"] == ""
    assert result["bullish_pin_bar", "common", 14]["baseline_pct"] == ""
    html = (tmp_path / "BackSketch.html").read_text(encoding="utf8")
    payload = json.loads(html.split('id="raw" type="application/json">')[1].split("</script>")[0])
    assert len(payload["history"]) == 16
    assert all(
        {k: "" if v is None else str(v) for k, v in row.items()} == r
        for row, r in zip(payload["history"], rows, strict=True)
    )
