"""Monitor SOL/USD without changing the application's engine or placing orders."""

import argparse
import hashlib
import json
from datetime import UTC, date, datetime
from math import isfinite
from pathlib import Path
from time import monotonic, sleep

import httpx

from app.config import ROOT, Settings
from app.errors import ApiError
from app.market import CoinGecko, parse
from app.schemas import DAY
from focus3 import retest_direction
from focus3.retest_direction import CONTROL, STRICT, WIDE
from focus3.retest_report import FREEZE, START, events, period, report
from recognition316.metrics import save

LOCAL = ROOT / ".local" / "retest-sol"
QUOTE = "https://api.coingecko.com/api/v3/simple/price"
MODELS = (CONTROL, STRICT, WIDE)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def candles(folder, today, fetch=None):
    """Accept only validated, closed chunks. A missing latest close is never a negative."""
    folder.mkdir(exist_ok=True, parents=True)
    start = START
    bars = []
    for file in sorted(folder.glob("????-??-??_????-??-??.json")):
        lo, hi = map(date.fromisoformat, file.stem.split("_"))
        if lo != start or hi >= today or not 0 <= (hi - lo).days < 180:
            raise ValueError(f"Rentang cache tidak berurutan: {file.name}")
        block = parse(json.loads(file.read_bytes()), lo, hi)
        if not block or block[-1].date != hi:
            raise ValueError(f"Cache tidak lengkap: {file.name}")
        bars.extend(block)
        start = hi + DAY
    while fetch and start < today:
        end = min(start + 179 * DAY, today - DAY)
        # On a daily refresh include the previous close to avoid an empty from=to range.
        raw = fetch(min(start, end - DAY), end, monotonic() + 30)
        block = parse(raw, start, end)
        if not block or block[-1].date != end:
            raise ValueError(f"Penutupan {end} UTC belum tersedia. Coba lagi nanti.")
        content = json.dumps(raw, separators=(",", ":"), allow_nan=False)
        with (folder / f"{start}_{end}.json").open("x", encoding="utf-8") as f:
            f.write(content)
        bars.extend(block)
        start = end + DAY
    if not bars:
        raise ValueError("Cache kosong. Jalankan retest-live untuk mengunduh data.")
    return bars


def quote(get=httpx.get):
    response = get(
        QUOTE,
        params={"ids": "solana", "vs_currencies": "usd", "include_last_updated_at": "true"},
        timeout=10,
    )
    row = response.raise_for_status().json()["solana"]
    stamp = row["last_updated_at"]
    price = row["usd"]
    if (
        type(stamp) is not int
        or type(price) not in (float, int)
        or not isfinite(price)
        or price <= 0
    ):
        raise ValueError("Harga spot tidak valid")
    when = datetime.fromtimestamp(stamp, UTC)
    if not 0 <= (datetime.now(UTC) - when).total_seconds() <= 300:
        raise ValueError("Harga spot kedaluwarsa")
    return f"Spot SOL/USD {price:.4f} | {when:%Y-%m-%d %H:%M:%S} UTC"


def track(folder, bars, days, signals, now, version, *, record):
    """Score only actual observations recorded before the NEXT daily candle closes."""
    dest = folder / "forward"
    d = bars[-1].date
    file = dest / f"{d}.json"
    if record and d > FREEZE and now.date() == d + DAY and not file.exists():
        dest.mkdir(parents=True, exist_ok=True)
        state = {
            "date": str(d),
            "observed_at": now.isoformat(),
            "detector": version,
            "close": bars[-1].close,
            "eligible": d in days,
            "models": {k: d in signals[k] for k in MODELS},
        }
        with file.open("x", encoding="utf-8") as f:
            json.dump(state, f)
    observed = set()
    hits = {k: set() for k in MODELS}
    prices = {b.date: b.close for b in bars}
    for path in sorted(dest.glob("????-??-??.json")):
        entry = json.loads(path.read_bytes())
        day = date.fromisoformat(path.stem)
        at = datetime.fromisoformat(entry["observed_at"])
        if (
            day <= FREEZE
            or str(day) != entry["date"]
            or at.tzinfo is None
            or at.astimezone(UTC).date() != day + DAY
            or at > now
            or prices.get(day) != entry["close"]
            or entry["detector"] != version
        ):
            raise ValueError(f"Rekaman prospektif tidak cocok: {path.name}")
        if not entry["eligible"]:
            continue
        observed.add(day)
        for k in MODELS:
            if entry["models"][k]:
                hits[k].add(day)
    return list(period("observed", FREEZE + DAY, d, prices, observed, hits)) if observed else []


def fetch_prices(start, end, deadline):
    secret = Settings().coingecko_api_key
    if not secret:
        raise ValueError("Masukkan COINGECKO_API_KEY di .env untuk candle baru.")
    return CoinGecko(secret.get_secret_value())(start, end, deadline)


def label(row):
    rate = row["accuracy_pct"]
    return "-" if rate is None else f"{row['correct']}/{row['evaluated']} ({rate:.2f}%)"


def show_shape(bars, now):
    """Shadow signal only. Never include it in direction summaries or trading decisions."""
    from focus3 import retest_shape, retest_tight
    from focus3.shape_review import to_rows
    from focus3.tight_review import verify_lock

    try:
        verify_lock()
        v1, v2 = retest_tight.classify(to_rows(bars[-38:]), asof=int(now.timestamp()))
    except (OSError, ValueError) as exc:
        print("Deteksi bentuk belum tersedia:", exc)
        return
    status = {"CONFIRMED": "terdeteksi", "FORMING": "menunggu", "REJECTED": "tidak terdeteksi"}
    for version, result in ((retest_shape.NAME, v1), (retest_tight.NAME, v2)):
        print(f"Bentuk Bullish Retest (eksperimen {version}): {status[result.state]}")


def update(folder, live):
    today = datetime.now(UTC).date()
    bars = candles(folder, today, fetch_prices if live else None)
    rows, days, signals = report(bars)
    last = bars[-1]
    version = digest(Path(retest_direction.__file__).read_text(encoding="utf-8").encode())
    now = datetime.now(UTC)
    if live and now.date() != last.date + DAY:
        raise ValueError("Hari UTC berganti. Perbarui candle lagi.")
    rows.extend(track(folder, bars, days, signals, now, version, record=live))
    save(folder / "summary.csv", rows)
    details = list(events(bars, signals))
    if details:
        save(folder / "events.csv", details)
    fingerprint = digest(
        json.dumps([b.model_dump(mode="json") for b in bars], sort_keys=True).encode()
    )
    status = {
        k: (
            "insufficient"
            if last.date not in days
            else "confirmed"
            if last.date in signals[k]
            else "none"
        )
        for k in MODELS
    }
    info = {
        "source": "CoinGecko",
        "symbol": "SOL/USD",
        "resolution": "1d",
        "as_of": now.isoformat(),
        "last_closed": str(last.date),
        "close": last.close,
        "candles": len(bars),
        "dataset_sha256": fingerprint,
        "detector_sha256": version,
        "status": status,
    }
    (folder / "status.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(
        f"{'LIVE' if live else 'CACHE'} | SOL/USD | Candle {last.date} UTC | Close {last.close:.4f}"
    )
    names = {
        "insufficient": "riwayat kurang",
        "confirmed": "TERKONFIRMASI",
        "none": "tidak ada sinyal",
    }
    for k in MODELS:
        last_event = max(signals[k], default="-")
        print(f"{k}: {names[status[k]]} | terakhir {last_event}")
    show_shape(bars, now)
    for sample in ("evaluation", "observed"):
        selected = [r for r in rows if r["period"] == sample]
        if not selected:
            continue
        print(f"{sample} {selected[0]['start']} s.d. {selected[0]['end']} | 7 / 14 / 30 hari")
        for k in MODELS:
            print(k, " | ".join(label(r) for r in selected if r["model"] == k))
        print(
            "Semua hari",
            " | ".join(
                str(r["baseline_pct"]) + "%" if r["baseline_pct"] is not None else "-"
                for r in selected
                if r["model"] == CONTROL
            ),
        )
    print(
        "Kandidat eksperimental. Harga spot tidak mengonfirmasi pola. Laporan:", folder, flush=True
    )
    return last.date


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--live", action="store_true", help="Refresh closed candles and current quote once."
    )
    mode.add_argument(
        "--watch", action="store_true", help="Refresh the public quote every minute until Ctrl+C."
    )
    args = parser.parse_args()
    last = None
    while True:
        try:
            if last != datetime.now(UTC).date() - DAY:
                last = update(LOCAL, args.live or args.watch)
            if args.live or args.watch:
                try:
                    print(quote(), flush=True)
                except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError, OverflowError):
                    print("Harga spot tidak tersedia atau kedaluwarsa.", flush=True)
        except (ApiError, ValueError, httpx.HTTPError) as exc:
            print(f"Pemantauan belum siap: {exc}", flush=True)
            if not args.watch:
                raise SystemExit(1) from None
            # Retry delayed daily publication slowly, without polling the paid endpoint per quote.
            sleep(900)
            continue
        if not args.watch:
            break
        sleep(60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
