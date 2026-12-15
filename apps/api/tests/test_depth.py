from datetime import UTC, datetime, timedelta

import httpx
from pydantic import SecretStr

from app.depth import DepthFeed


def test_depth_feed(client, monkeypatch):
    now = datetime.now(UTC)
    calls = []
    row = {
        "coin_id": "solana",
        "base": "SOL",
        "target": "USD",
        "is_stale": False,
        "is_anomaly": False,
        "market": {"identifier": "spot", "name": "Spot"},
        "last": 120,
        "cost_to_move_up_usd": 230,
        "cost_to_move_down_usd": 310,
        "timestamp": now.isoformat(),
    }

    def fake():
        calls.append(1)
        return [
            row,
            row,
            dict(row, target="USDT"),
            dict(row, is_stale=True),
            dict(
                row,
                market={"identifier": "old", "name": "Old"},
                timestamp=(now - timedelta(hours=1)).isoformat(),
            ),
        ]

    url = "/workspace/depth.json"
    assert client.get(url).status_code == 401
    client.get("/api/v1/coins")
    assert client.get(url).status_code == 503
    feed = DepthFeed(SecretStr("test-only"))
    client.app.state.depth = feed
    monkeypatch.setattr(feed, "fetch", fake)
    data = client.get(url).json()
    assert len(data["markets"]) == 1 and data["markets"][0]["down"] == 310
    assert not data["stale"] and client.get(url).json() == data and len(calls) == 1

    def failed():
        raise httpx.TimeoutException("test-only")

    monkeypatch.setattr(feed, "fetch", failed)
    feed.expires = 0
    assert client.get(url).json()["stale"]
    feed.latest["fetched_at"] -= timedelta(hours=1)
    assert client.get(url).status_code == 503
