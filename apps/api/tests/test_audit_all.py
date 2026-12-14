from copy import deepcopy

import pytest
from test_methods_api import catalog, seed

from scripts.methods_demo import collect


def test_every_event_including_middle_dates_is_matched_across_horizons(client):
    from scripts.validate_all import compare_all

    seed(client)
    args = ("2025-01-01", "2025-02-19", [7, 14], ["bullish"], ["retest", "pin-bar"], 0)
    catalog(client, "3.1.1")
    before = collect(client, *args)
    catalog(client, "3.1.2")
    after = collect(client, *args)
    rows = compare_all(before, after)
    assert len(rows) == 4 and all(s["keep"] for s in rows)
    assert all(s["bars"][-1]["date"] == s["date"] and s["note"] for s in rows)
    assert all("outcome" not in s and "evaluation_price" not in s for s in rows)

    bad = deepcopy(after)
    bad["reports"][1]["items"][1]["matches"].pop(1)
    with pytest.raises(ValueError):
        compare_all(before, bad)

    bad = deepcopy(after)
    bad["reports"][0]["items"][0]["matches"][0]["evidence"]["zone"]["upper"] += 1
    with pytest.raises(ValueError):
        compare_all(before, bad)

    bad = deepcopy(after)
    bad["bars"][1]["close"] += 1
    with pytest.raises(ValueError):
        compare_all(before, bad)

    # Audit decisions never use the price outcome.
    before["reports"][0]["items"][0]["matches"][0]["outcome"] = "wrong"
    assert compare_all(before, after) == rows


def test_decimal_engulfing_boundary_and_replacement_are_reported(client, tmp_path):
    import csv

    from conftest import ohlc
    from test_presets import START

    from app.schemas import DAY
    from scripts.validate_all import write_reports

    bars = [(p, p + 1, p - 1, p) for p in (25, 24, 23, 22, 21)]
    bars.extend([(19.61, 19.91, 19.41, 19.56), (19.54, 20.17, 19.46, 20.05)])
    client.app.state.fetch = lambda *_: [
        [ohlc(START + j * DAY, 10)[0], *bar] for j, bar in enumerate(bars)
    ]
    args = ("2025-01-01", "2025-01-07", [7], ["bullish"], ["engulfing"], 0)
    catalog(client, "3.1.1")
    before = collect(client, *args)
    catalog(client, "3.1.2")
    after = collect(client, *args)
    write_reports(before, after, tmp_path)
    with (tmp_path / "Validasi-1.csv").open(encoding="utf-8-sig") as f:
        (row,) = csv.DictReader(f)
    assert row["Status"] == "Tersaring" and "10,00%" in row["Pemeriksaan awal"]
    assert "evaluation_price" not in (tmp_path / "Validasi-1.html").read_text(encoding="utf8")
