"""Run real BackSketch comparisons, audit the numbers and write portable local reports."""

import argparse
import csv
import json
import math
from datetime import date, timedelta
from decimal import Decimal, localcontext
from pathlib import Path
from statistics import mean, median
from uuid import uuid4

import httpx

from app.config import ROOT

# CLI slug, bullish rule, completed bars needed BEFORE the signal.
METHODS = {
    "double": ("double_bottom", 4),
    "shoulders": ("inverse_head_shoulders", 6),
    "support": ("support_bounce", 30),
    "breakout": ("resistance_breakout", 30),
    "retest": ("bullish_retest", 37),
    "triangle": ("ascending_triangle", 30),
    "triple": ("triple_bottom", 30),
    "engulfing": ("bullish_engulfing", 1),
    "pin-bar": ("bullish_pin_bar", 0),
}
API = "/api/v1"
TEMPLATE = Path(__file__).with_name("methods.html")


def history_days(slug, version):
    if version in ("3.1.1", "3.1.2", "3.1.3", "3.1.4", "3.1.5"):
        return {"double": 8, "shoulders": 10, "engulfing": 6}.get(slug, METHODS[slug][1])
    return METHODS[slug][1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def get(client, path, **params):
    return client.get(API + path, params=params).raise_for_status().json()


def all_matches(client, run):
    rows = []
    page = 1
    while True:
        data = get(client, f"/backtests/{run['id']}/matches", page=page, page_size=100)
        rows.extend(data["items"])
        if len(rows) >= data["total_items"]:
            require(len(rows) == data["total_items"], "Hit count changed")
            return rows
        require(data["items"], "Empty page")
        page += 1


def collect(client, start, end, horizons, directions, methods, minimum):
    require(
        methods and len(set(methods)) == len(methods) and set(methods) <= METHODS.keys(),
        "Unknown or duplicate method. Choose " + ", ".join(METHODS),
    )
    get(client, "/coins")
    catalog = {
        s["patterns"]["bullish"]["rule_type"]: s
        for s in get(client, "/strategies", page_size=100)["items"]
        if s["type"] == "builtin"
    }
    require(
        all(METHODS[m][0] in catalog for m in methods),
        "Aktifkan MATCHING_ENGINE_VERSION=3.1.5 dan jalankan ulang API.",
    )
    series = get(client, "/market/solana", start=start, end=end)
    dataset = series["dataset_hash"]
    data = {
        "bars": series["bars"],
        "coverage": series["coverage"],
        "hash": dataset,
        "start": start,
        "end": end,
        "directions": directions,
        "min_move_pct": minimum,
        "reports": [],
    }
    for horizon in horizons:
        runs = []
        for method in methods:
            strategy = catalog[METHODS[method][0]]
            payload = {
                "start_date": start,
                "end_date": end,
                "coin_id": "solana",
                "directions": directions,
                "min_move_pct": minimum,
                "horizon_days": horizon,
                "strategy_id": strategy["id"],
                "expected_dataset_hash": dataset,
            }
            run = (
                client.post(
                    API + "/backtests", json=payload, headers={"Idempotency-Key": str(uuid4())}
                )
                .raise_for_status()
                .json()
            )
            require(
                run["engine_version"] in ("3.1.0", "3.1.1", "3.1.2", "3.1.3", "3.1.4", "3.1.5")
                and run["engine_version"]
                == data.setdefault("engine_version", run["engine_version"])
                and run["dataset_hash"] == dataset,
                "Engine or dataset changed",
            )
            runs.append(run)
            print(
                f"{horizon:2}d  {method:12}  {sum(c['accepted'] for c in run['counts'].values())} sinyal",
                flush=True,
            )
        if len(runs) > 1:
            report = get(client, "/comparisons", run_id=[r["id"] for r in runs])
        else:
            run = runs[0]
            report = {
                "engine_version": run["engine_version"],
                "dataset_hash": dataset,
                "common_dates": None,
                "items": [
                    {
                        "run_id": run["id"],
                        "name": strategy["name"],
                        "strategy_id": strategy["id"],
                        "eligible_days": run["counts"][directions[0]]["eligible_days"],
                        "full": run["summary"],
                        "full_warnings": run["warnings"],
                    }
                ],
            }
        report["horizon"] = horizon
        for method, entry, run in zip(methods, report["items"], runs, strict=True):
            require(
                entry["run_id"] == run["id"] and entry["full"] == run["summary"],
                "Different run summary",
            )
            strat = catalog[METHODS[method][0]]
            entry.update(
                slug=method,
                config=run["config"],
                description=strat["description"],
                rules={d: strat["patterns"][d]["rule_type"] for d in directions},
                matches=all_matches(client, run),
            )
        data["reports"].append(report)
    return data


def check_summary(summary, records, directions):
    for direction in [*directions, *(["overall"] if len(directions) == 2 else [])]:
        values = [(ok, move) for d, ok, move in records if d == direction or direction == "overall"]
        moves = [move for _, move in values if move is not None]
        n = len(moves)
        correct = sum(ok is True for ok, _ in values)
        stats = summary[direction]
        for field, expected in {
            "found": len(values),
            "evaluated": n,
            "correct": correct,
            "incorrect": n - correct,
            "unresolved": len(values) - n,
            "accuracy_pct": round(100 * correct / n, 2) if n else None,
        }.items():
            require(stats[field] == expected, f"Rekap {direction} tidak cocok pada {field}")
        if direction != "overall":
            for field, fn in [("mean_return_pct", mean), ("median_return_pct", median)]:
                require(
                    math.isclose(stats[field], fn(moves), abs_tol=1e-10)
                    if n
                    else stats[field] is None,
                    field,
                )


def daily_outcomes(closes, days, limit):
    """Score every available calendar pair using the same strict move threshold."""
    outcomes = {}
    with localcontext() as ctx:
        ctx.prec = 50
        for d, price in closes.items():
            if d + days not in closes:
                continue
            delta = 100 * (closes[d + days] - price)
            threshold = price * limit
            outcomes[d] = (
                "bullish" if delta > threshold else "bearish" if delta < -threshold else None
            )
    return outcomes


def history_rows(data, report, item, scope, records, outcomes, calendar):
    """One row per named pattern, keeping flat moves distinct from missing targets."""
    count = len(calendar)
    for direction in data["directions"]:
        stats = item[scope][direction]
        moves = [move for d, _, move in records if d == direction and move is not None]
        hits = sum(outcomes[d] == direction for d in calendar)
        n = stats["evaluated"]
        yield {
            "engine_version": report["engine_version"],
            "start": data["start"],
            "end": data["end"],
            "horizon_days": report["horizon"],
            "min_move_pct": data["min_move_pct"],
            "scope": scope,
            "pattern": item["rules"][direction],
            "direction": direction,
            "found": stats["found"],
            "evaluated": n,
            "unresolved": stats["unresolved"],
            "up": sum(move > 0 for move in moves),
            "down": sum(move < 0 for move in moves),
            "flat": moves.count(0),
            "correct": stats["correct"],
            "incorrect": stats["incorrect"],
            "success_pct": stats["accuracy_pct"],
            "baseline_hits": hits,
            "baseline_days": count,
            "baseline_pct": round(100 * hits / count, 2) if count else None,
            "difference_pp": round(100 * (stats["correct"] * count - hits * n) / (count * n), 2)
            if n and count
            else None,
        }


def audit(data):
    """Reconstruct independent calendars and scores from OHLC, without engine imports."""
    closes = {date.fromisoformat(b["date"]): Decimal(str(b["close"])) for b in data["bars"]}
    spans = {}
    for day in sorted(closes):
        spans[day] = 1 + spans.get(day - timedelta(days=1), 0)
    limit = Decimal(str(data["min_move_pct"]))
    rows = []
    for report in data["reports"]:
        days = timedelta(days=report["horizon"])
        outcomes = daily_outcomes(closes, days, limit)
        version = report["engine_version"]
        prior = max(history_days(item["slug"], version) for item in report["items"])
        common = {d for d, n in spans.items() if n > prior and d + days in closes}
        if report["common_dates"] is not None:
            require(sorted(map(str, common)) == report["common_dates"], "Kalender bersama berbeda")
        for item in report["items"]:
            history = history_days(item["slug"], version)
            require(
                item["eligible_days"] == sum(n > history for n in spans.values()),
                "Jumlah hari berbeda",
            )
            full, shared = [], []
            seen = set()
            for m in item["matches"]:
                d = date.fromisoformat(m["confirmation_date"])
                target = d + days
                direction = m["direction"]
                require(
                    direction in data["directions"] and (direction, d) not in seen,
                    "Duplikasi sinyal",
                )
                seen.add((direction, d))
                require(
                    spans[d] > history and str(target) == m["evaluation_date"],
                    "Tanggal sinyal keliru",
                )
                require(Decimal(str(m["confirmation_price"])) == closes[d], "Harga awal berbeda")
                move = ok = None
                if target in closes:
                    require(
                        m["evaluation_price"] == float(closes[target]), "Harga evaluasi berbeda"
                    )
                    with localcontext() as ctx:
                        ctx.prec = 50
                        delta = 100 * (closes[target] - closes[d])
                        move = float(delta / closes[d])
                        ok = (delta if direction == "bullish" else -delta) > limit * closes[d]
                    require(
                        math.isclose(m["return_pct"], move, abs_tol=1e-10),
                        "Perubahan harga berbeda",
                    )
                else:
                    reason = "OUTSIDE_PERIOD" if str(target) > data["end"] else "MISSING_TARGET"
                    require(
                        m["reason"] == reason
                        and m["evaluation_price"] is None
                        and m["return_pct"] is None,
                        "Target kosong tidak ditandai",
                    )
                require(
                    m["outcome"] == {True: "correct", False: "incorrect", None: "unresolved"}[ok],
                    "Hasil arah berbeda",
                )
                full.append((direction, ok, move))
                if d in common:
                    shared.append(full[-1])
            check_summary(item["full"], full, data["directions"])
            eligible = {d for d in outcomes if spans[d] > history}
            rows.extend(history_rows(data, report, item, "full", full, outcomes, eligible))
            if report["common_dates"] is not None:
                check_summary(item["common"], shared, data["directions"])
                rows.extend(history_rows(data, report, item, "common", shared, outcomes, common))
    return rows


def review_samples(data):
    """Take the earliest and latest hit per rule without consulting the outcome."""
    bars = data["bars"]
    index = {b["date"]: i for i, b in enumerate(bars)}
    samples = []
    for item in data["reports"][0]["items"]:
        for direction in data["directions"]:
            dates = sorted(
                {m["confirmation_date"] for m in item["matches"] if m["direction"] == direction}
            )
            for day in dict.fromkeys(dates[:1] + dates[-1:]):
                i = index[day]
                samples.append(
                    {
                        "rule": item["rules"][direction],
                        "date": day,
                        "bars": bars[max(0, i - 39) : i + 1],
                    }
                )
    return samples


def write_reports(data, folder):
    history = audit(data)
    folder.mkdir(exist_ok=True, parents=True)
    with (folder / "historis.csv").open("w", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=history[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(history)
    template = TEMPLATE.read_text(encoding="utf8")
    for name, body in [
        ("BackSketch", {**data, "history": history}),
        ("Penilaian", {"samples": review_samples(data), "hash": data["hash"]}),
    ]:
        payload = json.dumps(body, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
        logic = TEMPLATE.with_name(name + ".js").read_text(encoding="utf8")
        (folder / f"{name}.html").write_text(
            template.replace("// PAGE_LOGIC", logic).replace("<!--PAYLOAD-->", payload),
            encoding="utf8",
        )
    (folder / "audit.json").write_text(json.dumps(data, allow_nan=False), encoding="utf8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--start", default="2022-01-01")
    cli.add_argument("--end", default="2025-12-31")
    cli.add_argument("--horizons", nargs="+", type=int, choices=[7, 14, 30], default=[14])
    cli.add_argument("--direction", choices=["bullish", "bearish", "both"], default="both")
    cli.add_argument("--methods", nargs="+", choices=list(METHODS), default=list(METHODS))
    cli.add_argument("--minimum", type=float, default=0)
    cli.add_argument("--out", type=Path, default=ROOT / ".local/methods-315")
    args = cli.parse_args()
    directions = ["bullish", "bearish"] if args.direction == "both" else [args.direction]
    if not math.isfinite(args.minimum) or args.minimum < 0:
        cli.error("The minimum must be nonnegative.")
    with httpx.Client(base_url="http://127.0.0.1:8101", timeout=65, trust_env=False) as client:
        try:
            from getpass import getpass

            if client.get("/api/v1/auth/session").raise_for_status().json()["required"]:
                client.post(
                    "/api/v1/auth/judge", json={"code": getpass("Local judge code: ")}
                ).raise_for_status()
            data = collect(
                client,
                args.start,
                args.end,
                list(dict.fromkeys(args.horizons)),
                directions,
                args.methods,
                args.minimum,
            )
            write_reports(data, args.out)
        except httpx.HTTPStatusError as exc:
            raise SystemExit(exc.response.json()["error"]["message"]) from None
        except ValueError as exc:
            raise SystemExit(str(exc)) from None
    print("Audit OK", args.out.resolve() / "BackSketch.html")


if __name__ == "__main__":
    main()
