"""Snapshot pribadi. Hanya perintah fetch eksplisit yang mengakses layanan lokal."""

import json
import sys
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / ".local" / "hybrid-01"
SNAPSHOT = PRIVATE / "sol-2022-25.json"
DAY = timedelta(days=1)
START, END = date(2022, 1, 1), date(2025, 12, 31)
SPLITS = [
    (START, date(2023, 12, 31)),
    (date(2024, 1, 1), date(2024, 12, 31)),
    (date(2025, 1, 1), END),
]


def parse_bars(rows, asof):
    seen = {}
    for row in rows:
        d = date.fromisoformat(row["date"])
        close_at = datetime.fromisoformat(row["close_at"])
        if close_at != datetime.combine(d + DAY, time(), UTC) or close_at > asof:
            raise ValueError("invalid or unfinished UTC candle")
        prices = tuple(Decimal(str(row[k])) for k in ("open", "high", "low", "close"))
        o, h, l, c = prices
        if (
            not all(p.is_finite() for p in prices)
            or not 0 < l <= min(o, c) <= max(o, c) <= h
        ):
            raise ValueError("invalid OHLC")
        if d in seen and seen[d] != prices:
            raise ValueError("conflicting duplicates")
        seen[d] = prices
    return {d: seen[d][-1] for d in sorted(seen)}


def read_data(data):
    if (data["coin_id"], data["currency"], data["resolution"], data["source"]) != (
        "solana",
        "usd",
        "1d",
        "coingecko",
    ):
        raise ValueError("wrong market")
    bars = parse_bars(data["bars"], datetime.fromisoformat(data["fetched_at"]))
    if not bars or min(bars) != START or max(bars) != END:
        raise ValueError("incomplete bounds")
    gaps = [
        (START + i * DAY).isoformat()
        for i in range((END - START).days + 1)
        if START + i * DAY not in bars
    ]
    if gaps != data["coverage"]["gaps"]:
        raise ValueError("inconsistent coverage")
    return bars


def fetch():
    if SNAPSHOT.exists():
        return json.loads(SNAPSHOT.read_bytes())
    import httpx

    PRIVATE.mkdir(parents=True, exist_ok=True)
    with httpx.Client(
        base_url="http://127.0.0.1:8101/api/v1/", trust_env=False, timeout=70
    ) as c:
        c.get("coins").raise_for_status()
        result = c.get(
            "market/solana", params={"start": START.isoformat(), "end": END.isoformat()}
        )
        if result.status_code != 200:
            raise RuntimeError(f"market request HTTP {result.status_code}")
        data = result.json()
        read_data(data)
        with SNAPSHOT.open("xb") as f:
            f.write(result.content)
        return data


if __name__ == "__main__":
    snapshot = (
        fetch() if sys.argv[1:] == ["fetch"] else json.loads(SNAPSHOT.read_bytes())
    )
    print(len(read_data(snapshot)), snapshot["coverage"], snapshot["dataset_hash"])
