from conftest import ohlc
from fastapi.testclient import TestClient
from test_engine import DAY, START, signal
from test_runs import RUN, run
from test_strategy import create, put

from app.engine import matching


def test_diversity_is_score_first_with_inclusive_iou_and_stable_ties():
    first = signal(4, 15, score=98)
    half = signal(0, 11, score=97)  # 8 shared days of 16, despite D being 4 days earlier
    nested = signal(6, 11, score=96)  # 6 shared days of 12
    separate = signal(11, 19, score=92)
    later = signal(21, 25, score=92)
    for rows in ([first, half, nested, separate, later], [later, separate, nested, half, first]):
        assert matching.top_five(rows) == [first, separate, later]


def test_ranked_matches_are_paginated_after_selection_without_changing_results(client):
    sid = create(client)["id"]
    for direction in ("bullish", "bearish"):
        assert put(
            client, sid, direction, source_start="2025-01-01", source_end="2025-01-05"
        ).is_success
    raw = [100, 90, 80, 90] * 9 + [100]
    raw[9] = 91  # the first out-of-sample match has a slightly lower score
    client.app.state.fetch = lambda *_: [ohlc(START + i * DAY, p) for i, p in enumerate(raw)]
    saved = (
        run(
            client,
            sid,
            directions=["bullish", "bearish"],
            similarity_threshold=95,
            end_date=str(START + 36 * DAY),
        )
        .raise_for_status()
        .json()
    )
    path = f"{RUN}/{saved['id']}/matches"
    normal = client.get(path).raise_for_status().json()
    assert normal["total_items"] == 18
    assert client.get(path, params={"view": "top5"}).status_code == 422
    params = {"view": "top5", "direction": "bullish", "page_size": 3}
    page = client.get(path, params=params)
    assert page.status_code == 200, page.text
    one = page.json()
    two = client.get(path, params=params | {"page": 2}).raise_for_status().json()
    assert one["total_items"] == two["total_items"] == 5
    assert len(one["items"]) == 3 and len(two["items"]) == 2
    ranked = one["items"] + two["items"]
    assert [m["start_date"] for m in ranked] == [
        "2025-01-13",
        "2025-01-17",
        "2025-01-21",
        "2025-01-25",
        "2025-01-29",
    ]
    for m in ranked:
        assert m["direction"] == "bullish" and not m["in_sample"]
        assert m in normal["items"]
    assert client.get(path).json() == normal
    assert client.get(f"{RUN}/{saved['id']}").json() == saved
    with TestClient(client.app, base_url="https://api.test") as other:
        other.get("/api/v1/coins")
        assert other.get(path, params=params).status_code == 403


def test_demo_shows_v3_pivots_and_both_ranked_sketches(client, capsys):
    from datetime import date

    from scripts.demo import demo

    start = date(2022, 1, 1)
    cycle = [105, 90, 100, 92, 102, 108, 99, 108, 95]
    rows = [ohlc(start + i * DAY, cycle[i % len(cycle)]) for i in range(1461)]
    client.app.state.settings.matching_engine_version = "3.0.0"
    client.app.state.fetch = lambda *_: rows
    with TestClient(client.app, base_url="https://api.test/api/v1/") as local:
        demo(local)
    output = capsys.readouterr().out
    assert "DC step" in output
    assert "Top 5 bullish" in output and "Top 5 bearish" in output
