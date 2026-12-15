"""Immutable archive readers and exact adapter to the installed 3.1.5 engine."""

import argparse
import hashlib
import json
from datetime import UTC, date, datetime, timedelta
from math import isfinite
from types import SimpleNamespace
from uuid import UUID

import httpx
import numpy as np

from app.config import ROOT, Settings
from app.engine.matching import scan
from app.engine.presets import METHOD_PROFILES
from app.engine.rules import V3_DOUBLE
from app.market import Bar, CoinGecko, parse
from dataset.sample18 import RULES
from dataset.sources import DAY, GECKO, Candle, coinbase, download, midnight, volume_index

OUT = ROOT / "research/recognition316"
LOCAL = ROOT / ".local/recognition316"
V4 = ROOT / ".local/datasets/v4"
UNTIL = date(2026, 12, 15)
NOW = midnight(UNTIL)
CLOSE = "2026-12-15"
BASE = (
    (105, 96, 90, 95, 100, 95, 90, 97, 102),
    (95, 104, 110, 105, 100, 105, 110, 103, 98),
    (105, 95, 100, 85, 100, 95, 102),
    (95, 105, 100, 115, 100, 105, 98),
)


def iso(t):
    return datetime.fromtimestamp(int(t), UTC).isoformat().replace("+00:00", "Z")


def day(t):
    return iso(t)[:10]


def validate(rows, seconds, asof):
    if seconds <= 0:
        raise ValueError("Invalid resolution")
    done = []
    last = None
    for v in rows:
        if not isinstance(v.time, int) or v.time % seconds or (last is not None and v.time <= last):
            raise ValueError("Unordered/duplicate/off-grid UTC")
        last = v.time
        if not all(isfinite(p) for p in (v.open, v.high, v.low, v.close)) or not (
            0 < v.low <= min(v.open, v.close) <= max(v.open, v.close) <= v.high
        ):
            raise ValueError("Invalid OHLC")
        if v.volume is not None and (not isfinite(v.volume) or v.volume < 0):
            raise ValueError("Invalid volume")
        if v.time + seconds <= asof:
            done.append(v)
    return done


def archive(name):
    fn = name + "/candles.npz"
    path = V4 / fn
    ref = json.loads((ROOT / "research/v4/manifest.json").read_bytes())["sha256"][fn]
    if hashlib.sha256(path.read_bytes()).hexdigest() != ref:
        raise ValueError("Input hash changed")
    seconds = {"1h": 3600, "4h": 14400, "1d": DAY}[name.split("_")[-1]]
    # Files carry close instants rather than bucket starts. Refuse pickle data.
    # https://numpy.org/doc/2.5/reference/generated/numpy.load.html
    with np.load(path, allow_pickle=False) as data:
        rows = [
            Candle(int(datetime.fromisoformat(str(t)).timestamp()) - seconds, *map(float, values))
            for t, *values in zip(
                *(data[k] for k in ("close_at", "open", "high", "low", "close", "volume")),
                strict=True,
            )
        ]
    return validate(rows, seconds, NOW)


def extend():
    """Explicit opt-in. Two separate CoinGecko series. No credentials in URLs/logs/files."""
    LOCAL.mkdir(exist_ok=True, parents=True)
    token = Settings().coingecko_api_key
    if not token:
        raise ValueError("Missing COINGECKO_API_KEY")
    # https://docs.coingecko.com/reference/coins-id-ohlc-range (timestamps denote close)
    for key, url in [("daily", CoinGecko.url), ("volume", GECKO)]:
        path = LOCAL / (key + "-" + CLOSE + ".json")
        if path.exists():
            continue
        response = httpx.get(
            url,
            params={"from": "2026-12-02", "to": CLOSE, "interval": "daily", "vs_currency": "usd"},
            headers={"x-cg-pro-api-key": token.get_secret_value()},
            timeout=25,
        )
        response.raise_for_status()
        payload = response.json()
        if key == "daily":
            if not parse(payload, date(2026, 12, 1), UNTIL):
                raise ValueError("no new candles")
        else:
            volume_index(payload["total_volumes"])
        with path.open("xb") as fp:
            fp.write(response.content)


def gecko():
    src = archive("coingecko_SOL_USD_1d")
    daily, volume = [LOCAL / (s + "-" + CLOSE + ".json") for s in ("daily", "volume")]
    fingerprints = {
        daily: "7c5726f3931da51ce2ad730750bbe0018af0513fdde0a19e74dd29a3e4ae7dcb",
        volume: "244a452a0a5070d81c7e585a02ae985b593b33bd5858ffe9e2a89577e6719c67",
    }
    for file, digest in fingerprints.items():
        if not file.exists():
            raise FileNotFoundError("Missing snapshot. Run python -m recognition316.inputs daily")
        if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError("Revised provider response. Version the research snapshot separately.")
    raw = json.loads(daily.read_bytes())
    if len({r[0] for r in raw}) != len(raw):
        raise ValueError("Duplicate daily close")
    v = volume_index(json.loads(volume.read_bytes())["total_volumes"])
    for b in parse(raw, date(2026, 12, 1), UNTIL - timedelta(days=1)):
        t = midnight(b.date)
        src.append(Candle(t, b.open, b.high, b.low, b.close, v.get((t + DAY) * 1000)))
    return validate(src, DAY, NOW)


def quarter(client=None):
    # Coinbase Exchange has native 900s bars. Never infer intrahour candles.
    raw = download(client, LOCAL / "raw", "SOL", 900, date(2025, 12, 1), UNTIL)
    return validate(coinbase(raw, 900), 900, NOW)


def template(k):
    values = BASE[k] if k < 4 else ()
    return SimpleNamespace(
        rule_type=RULES[k],
        direction="bearish" if k % 2 else "bullish",
        duration_days=len(values) - 1,
        pattern_id=UUID(int=10 * (1 + k // 2) + k % 2),
        points=[SimpleNamespace(t=i, p=v) for i, v in enumerate(values)],
    )


def transport(rows, seconds):
    # Purely positional daily clock for intraday research. Preserve missing buckets.
    if not rows:
        return []
    if seconds == DAY:
        first = datetime.fromtimestamp(rows[0].time, UTC).date()
    else:
        first = date(2000, 1, 1)
    bars = []
    for v in rows:
        d = first + timedelta(days=(v.time - rows[0].time) // seconds)
        bars.append(
            Bar(
                date=d,
                close_at=datetime.fromtimestamp(v.time + seconds, UTC),
                open=v.open,
                high=v.high,
                low=v.low,
                close=v.close,
                price=v.close,
            )
        )
    return bars


def original(rows, seconds, indices=range(18), threshold=85):
    bars = transport(rows, seconds)
    by_day = {b.date: v.time for b, v in zip(bars, rows, strict=True)}
    output = {}
    for k in indices:
        signals, _ = scan(
            bars,
            template(k),
            threshold,
            "dtw",
            double_rules=V3_DOUBLE,
            preset=METHOD_PROFILES["3.1.5"],
        )
        for s in signals:
            key = (k, by_day[s.confirmation_date])
            if key in output:
                raise ValueError("Duplicate 315 event")
            output[key] = s
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["daily", "15m"])
    args = parser.parse_args()
    if args.action == "daily":
        extend()
        rows = gecko()
    else:
        with httpx.Client(timeout=15) as client:
            rows = quarter(client)
    print(len(rows), iso(rows[0].time), iso(rows[-1].time), sum(c.volume is None for c in rows))
