"""Run the sealed HS-08 profile on the project's closed CoinGecko SOL/USD candles."""

import csv
from collections import Counter
from datetime import UTC, datetime

from app.config import ROOT
from shoulders.detector import RULES
from shoulders.hs08.calibrate import locked
from shoulders.hs08.detector import scan

from .retest_live import LOCAL, candles

OUTPUT = ROOT / ".local/shoulders/hs08-sol.csv"


def report(bars, asof, path):
    events = scan(bars, *locked(), asof=asof)
    confirmed = {b.date: b.close_at for b in bars}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("pattern", "date_utc", "available_at", "p1", "p2", "p3", "p4", "p5"))
        for rule, day, pivots in events:
            writer.writerow((rule, day, confirmed[day].isoformat(), *pivots))
    return Counter(rule for rule, _, _ in events)


def main():
    now = datetime.now(UTC)
    bars = candles(LOCAL, now.date())
    counts = report(bars, now, OUTPUT)
    print(f"HS-08 SOL/USD · {len(bars)} candle harian · {bars[0].date} hingga {bars[-1].date} UTC")
    for rule in RULES:
        print(rule, counts[rule])
    print("Hasil deteksi bentuk", OUTPUT)


if __name__ == "__main__":
    main()
