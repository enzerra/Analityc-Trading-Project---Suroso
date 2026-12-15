"""Regresi integrasi sketsa pada data sintetis, tanpa berkas atau kredit pasar."""

from copy import deepcopy
from datetime import date

import pytest
from fastapi.testclient import TestClient
from test_methods_api import catalog, seed

from app.schemas import DAY
from scripts.draw_demo import backtest, create, search, validate
from scripts.methods_demo import METHODS, collect

W = [[0, 0.15], [0.25, 0.85], [0.5, 0.25], [0.75, 0.85], [1, 0.05]]
WAVE = [[i / 8, y] for i, y in enumerate([1, 0.68, 0.82, 0.37, 0.59, 0, 0.65, 0.49, 0.76])]
HOST = "http://127.0.0.1:8102"


def sample():
    dates = [date(2025, 1, 1) + i * DAY for i in range(42)]
    prices = [100 + 10 * (1 - y) for _, y in WAVE] + [110] * 33
    return {
        "bars": [{"date": str(d), "close": p} for d, p in zip(dates, prices, strict=True)],
        "start": str(dates[0]),
        "end": str(dates[-1]),
        "min_move_pct": 0,
        "directions": ["bullish", "bearish"],
        "reports": [{"horizon": h, "common_dates": [str(dates[9])]} for h in [7, 14, 30]],
    }


def test_hybrid_signal_precedes_evaluation_and_directions_stay_separate():
    data = sample()
    before = deepcopy(data)
    result = backtest(data, WAVE)
    assert data == before
    assert result["profile"] == "0.4c" and result["signals"] == 1
    for h in (7, 14, 30):
        up, down = (result["reports"][h][d] for d in data["directions"])
        assert up["full"]["bullish"]["correct"] == down["full"]["bearish"]["incorrect"] == 1
        assert up["common"]["bullish"]["found"] == 0
        (match,) = up["matches"]
        assert match["confirmation_date"] == "2025-01-09" and match["score"] == pytest.approx(100)
        assert match["components"] == down["matches"][0]["components"]
        assert match["evaluation_date"] == str(date(2025, 1, 9) + h * DAY)
    for b in data["bars"][9:]:
        b["close"] = 85
    changed = backtest(data, WAVE)["reports"][7]["bullish"]["matches"][0]
    assert changed["components"] == match["components"]
    assert changed["outcome"] == "incorrect"


def test_gap_missing_target_and_no_future_bar():
    data = sample()
    data["bars"].pop(15)
    data["bars"] = data["bars"][:20]
    data["end"] = data["bars"][-1]["date"]
    result = backtest(data, WAVE)
    for h, reason in [(7, "MISSING_TARGET"), (30, "OUTSIDE_PERIOD")]:
        entry = result["reports"][h]["bullish"]
        assert entry["matches"][0]["reason"] == reason
        assert entry["full"]["bullish"]["accuracy_pct"] is None
    data["bars"].pop(4)
    assert not backtest(data, WAVE)["signals"]


def test_profile_and_zero_matches():
    result = search(W, [100] * 40, list(range(1, 41)))
    assert result["profile"] == "0.4" and not result["hits"]
    with pytest.raises(ValueError):
        search(W[::-1], [], [])


def test_nine_methods_local_demo(client):
    seed(client)
    catalog(client, "3.1.5")
    data = collect(
        client, "2025-01-01", "2025-02-19", [7, 14, 30], ["bullish", "bearish"], list(METHODS), 0
    )
    original = deepcopy(data)
    with TestClient(create(data, 8102), base_url=HOST) as demo:
        page = demo.get("/")
        assert "Uji sketsa sendiri" in page.text
        assert page.headers["cache-control"] == "no-store"
        assert demo.get("/", headers={"host": "other.invalid"}).status_code == 403
        assert demo.post("/draw", json={"points": W}).status_code == 403
        demo.headers["Origin"] = HOST
        for bad in [W[:4], W[::-1], [[0, 2]] * 5, W * 103]:
            assert demo.post("/draw", json={"points": bad}).status_code == 422
        result = demo.post("/draw", json={"points": WAVE}).json()
        assert result["profile"] == "0.4c"
        assert set(result["reports"]) == {"7", "14", "30"}
        assert len(result["history"]) == 12
        assert demo.get("/").content == page.content
    assert data == original
    for item in data["reports"]:
        assert len(item["items"]) == 9
    data["bars"][0]["high"] += 1
    with pytest.raises(ValueError, match="Snapshot"):
        validate(data)
