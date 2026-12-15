"""Public SOL/USD order-book estimates. Separate from historical backtest snapshots."""

from datetime import UTC, datetime, timedelta
from math import isfinite
from threading import Lock
from time import monotonic

import httpx
from fastapi import Request

from app.errors import ApiError
from app.session import Owner

TTL = 120
URL = "https://pro-api.coingecko.com/api/v3/coins/solana/tickers"


def collect(tickers, now):
    markets = {}
    for row in tickers:
        if not isinstance(row, dict) or (
            row.get("coin_id") != "solana"
            or row.get("base") != "SOL"
            or row.get("target") != "USD"
            or row.get("is_stale") is not False
            or row.get("is_anomaly") is not False
        ):
            continue
        try:
            venue = row["market"]
            key, name = venue["identifier"], venue["name"]
            stamp = datetime.fromisoformat(row["timestamp"])
            up, down = row["cost_to_move_up_usd"], row["cost_to_move_down_usd"]
            price = row["last"]
            if not all(isinstance(s, str) and s.strip() for s in (key, name)):
                continue
            if not all(
                type(n) in (int, float) and isfinite(n) and 0 < n < 1e16 for n in (price, up, down)
            ):
                continue
            if not now - timedelta(minutes=15) <= stamp <= now + timedelta(minutes=1):
                continue
            if key in markets and markets[key]["timestamp"] >= stamp:
                continue
            markets[key] = {
                "id": key,
                "exchange": name,
                "last": price,
                "up": up,
                "down": down,
                "timestamp": stamp,
            }
        except (TypeError, KeyError, ValueError, OverflowError):
            continue
    return sorted(markets.values(), key=lambda m: m["down"] + m["up"], reverse=True)


class DepthFeed:
    """One request per interval per process, including when CoinGecko is unavailable."""

    def __init__(self, key):
        self.key = key
        self.lock = Lock()
        self.expires = 0
        self.latest = None
        self.failed = False

    def fetch(self):
        response = httpx.get(
            URL,
            params={"depth": "true", "order": "trust_score_desc"},
            headers={"x-cg-pro-api-key": self.key.get_secret_value()},
            timeout=8,
            follow_redirects=False,
        )
        response.raise_for_status()
        return response.json()["tickers"]

    def read(self):
        if not self.key:
            raise ApiError(503, "DEPTH_UNAVAILABLE", "Market depth is unavailable.")
        with self.lock:
            if monotonic() >= self.expires:
                try:
                    raw = self.fetch()
                    now = datetime.now(UTC)
                    items = collect(raw, now)
                    if not items:
                        raise ValueError("No recent SOL/USD depth")
                    self.latest = {
                        "markets": items,
                        "fetched_at": now,
                        "source": "coingecko",
                        "pair": "SOL/USD",
                    }
                    self.failed = False
                except (httpx.HTTPError, ValueError, TypeError, KeyError):
                    self.failed = True
                self.expires = monotonic() + TTL
            if not self.latest or datetime.now(UTC) - self.latest["fetched_at"] > timedelta(
                minutes=15
            ):
                raise ApiError(503, "DEPTH_UNAVAILABLE", "Market depth is unavailable.")
            return {**self.latest, "stale": self.failed, "refresh_seconds": TTL}


def workspace_depth(request: Request, owner: Owner):
    return request.app.state.depth.read()
