"""Demo lokal metode 3.1.5 dan sketsa. Tidak mengubah API atau menyimpan sketsa."""

import argparse
import json
import sys
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.config import ROOT
from app.engine.evaluate import aggregate, evaluate
from app.engine.matching import Signal
from app.market import MarketSeries, coverage
from app.schemas import DAY
from scripts.methods_demo import TEMPLATE, audit, daily_outcomes, history_rows, require

HYBRID = ROOT / "research" / "hybrid"
# Modul riset lama menggunakan import relatif terhadap direktori hybrid.
# Hanya proses demo ini yang perlu memasukkan direktori tersebut.
sys.path.insert(0, str(HYBRID))
try:
    from draw import search
    from market import parse_bars
finally:
    sys.path.pop(0)

Coordinate = Annotated[float, Field(strict=True, ge=0, le=1, allow_inf_nan=False)]


class Sketch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    points: list[tuple[Coordinate, Coordinate]] = Field(min_length=5, max_length=512)


def validate(data):
    now = datetime.now(UTC)
    prices = parse_bars(data["bars"], now)
    days = list(prices)
    start, end = (date.fromisoformat(data[k]) for k in ("start", "end"))
    series = MarketSeries(
        coverage=coverage(start, end, days),
        bars=data["bars"],
        fetched_at=now,
        dataset_hash=data["hash"],
        warnings=[],
    )
    require(
        days
        and [b.date for b in series.bars] == days
        and start <= days[0] <= days[-1] <= end
        and series.coverage.model_dump(mode="json") == data["coverage"]
        and series.checksum() == data["hash"],
        "Snapshot tidak sesuai dengan audit metode.",
    )
    require(
        data["engine_version"] == "3.1.5"
        and data["reports"]
        and set(data["directions"]) <= {"bullish", "bearish"}
        and data["directions"],
        "Gunakan audit demo metode 3.1.5.",
    )
    for r in data["reports"]:
        require(
            r["dataset_hash"] == data["hash"]
            and r["engine_version"] == "3.1.5"
            and r["horizon"] in (7, 14, 30),
            "Versi, horizon, atau dataset berbeda.",
        )
    return {**data, "history": audit(data)}


def backtest(data, points):
    bars = data["bars"]
    days = [date.fromisoformat(b["date"]) for b in bars]
    prices = {d: b["close"] for d, b in zip(days, bars, strict=True)}
    spans = {}
    for d in days:
        spans[d] = 1 + spans.get(d - DAY, 0)
    result = search(points, list(prices.values()), list(spans.values()))
    hits = result.pop("hits")
    required = max(5, result["boundaries"])
    eligible = {d for d, span in spans.items() if span >= required}
    decimals = {d: Decimal(str(p)) for d, p in prices.items()}
    minimum = Decimal(str(data["min_move_pct"]))
    end = date.fromisoformat(data["end"])
    pattern = uuid4()
    reports, history = {}, []
    for report in data["reports"]:
        h = report["horizon"]
        outcomes = daily_outcomes(decimals, h * DAY, minimum)
        calendars = {"full": eligible.intersection(outcomes)}
        if report["common_dates"] is not None:
            shared = {date.fromisoformat(s) for s in report["common_dates"]}
            if shared <= calendars["full"]:
                calendars["common"] = shared
        entries = {}
        for direction in data["directions"]:
            matches = []
            for hit in hits:
                d = days[hit["end"]]
                signal = Signal(
                    pattern_id=pattern,
                    direction=direction,
                    start_date=days[hit["start"]],
                    confirmation_date=d,
                    confirmation_price=prices[d],
                    score=100 * hit["score"],
                )
                matches.append(evaluate(signal, prices, end, h, minimum))
            item = {
                "slug": "draw",
                "name": "Sketsa saya",
                "run_id": str(pattern),
                "eligible_days": len(eligible),
                "config": {"algorithm": "Hybrid " + result["profile"]},
                "rules": {direction: "sketsa_" + ("naik" if direction == "bullish" else "turun")},
            }
            for scope, calendar in calendars.items():
                selected = (
                    matches
                    if scope == "full"
                    else [m for m in matches if m.confirmation_date in calendar]
                )
                summary, _ = aggregate(selected, [direction])
                item[scope] = summary.model_dump(mode="json")
                records = [(direction, m.outcome == "correct", m.return_pct) for m in selected]
                history.extend(
                    history_rows(
                        {
                            "directions": [direction],
                            "min_move_pct": data["min_move_pct"],
                            "start": data["start"],
                            "end": data["end"],
                        },
                        {"horizon": h, "engine_version": result["profile"]},
                        item,
                        scope,
                        records,
                        outcomes,
                        calendar,
                    )
                )
            item["matches"] = [
                {**m.model_dump(mode="json"), "components": hit}
                for m, hit in zip(matches, hits, strict=True)
            ]
            entries[direction] = item
        reports[h] = entries
    return {**result, "reports": reports, "history": history, "signals": len(hits)}


def page(data):
    template = TEMPLATE.read_text(encoding="utf8")
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    logic = TEMPLATE.with_name("BackSketch.js").read_text(encoding="utf8")
    draw = TEMPLATE.with_name("Draw.js").read_text(encoding="utf8")
    return (
        template.replace("default-src 'none';", "default-src 'none'; connect-src 'self';")
        .replace("// PAGE_LOGIC", logic + "\n" + draw)
        .replace("<!--PAYLOAD-->", payload)
    )


def create(data, port):
    snapshot = validate(data)
    html = page(snapshot)
    app = FastAPI(openapi_url=None)
    host = f"127.0.0.1:{port}"

    @app.middleware("http")
    async def local(request: Request, call_next):
        headers = request.headers
        if headers.get("host") != host:
            return JSONResponse({}, 403)
        if request.method == "POST":
            if (
                headers.get("origin") != f"http://{host}"
                or headers.get("content-type") != "application/json"
            ):
                return JSONResponse({}, 403)
            n = headers.get("content-length", "")
            if len(n) > 6 or not n.isascii() or not n.isdigit() or int(n) > 32768:
                return JSONResponse({}, 413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/", response_class=HTMLResponse)
    def home():
        return html

    @app.post("/draw")
    def compare(sketch: Sketch):
        try:
            return backtest(snapshot, sketch.points)
        except ValueError:
            return JSONResponse(
                {"message": "Periksa bentuk. Gunakan titik yang berbeda dari kiri ke kanan."}, 422
            )

    return app


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--audit", type=Path)
    cli.add_argument("--port", type=int, default=8102)
    args = cli.parse_args()
    paths = [ROOT / ".local" / name / "audit.json" for name in ("methods-315", "tes-asli-315")]
    path = args.audit or next((p for p in paths if p.is_file()), None)
    if not path or not path.is_file():
        cli.error("Buat audit dahulu dengan .\\backsketch.ps1 demo-methods -Horizons 14,7,30")
    demo = create(json.loads(path.read_bytes()), args.port)
    print(f"Buka http://127.0.0.1:{args.port}  |  Sumber lokal {path.parent.name}", flush=True)
    uvicorn.run(demo, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
