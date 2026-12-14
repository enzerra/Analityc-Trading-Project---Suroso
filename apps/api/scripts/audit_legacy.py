"""Check both reversal engines against the three existing, differently sampled label sets."""

import csv
import json
from datetime import UTC, date, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import create_engine, select

from app.config import Settings
from app.engine.matching import scan
from app.engine.presets import METHOD_PROFILES
from app.engine.rules import V3_DOUBLE
from app.market import MarketSeries, coverage, parse
from app.strategy import PatternSnapshot
from app.tables import run_patterns
from scripts.methods_demo import require
from scripts.omission_reference import FAMILIES, explain_reversal

API = Path(__file__).resolve().parents[1]
RULES = [r for family in FAMILIES[:2] for r in family[:2]]


def labels(code):
    if code != "T41":
        return json.loads(
            (API / "tests" / ("labels_2026.json" if code == "T40" else "labels.json")).read_bytes()
        )
    with (API / "review" / "pilot.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return {
        rule: {
            "positive": [r["confirmation_date"] for r in rows if r["label"] == tag],
            "negative": [r["confirmation_date"] for r in rows if r["label"] not in (tag, "?")],
        }
        for rule, tag in zip(RULES, ["DB", "DT", "IH", "HS"], strict=True)
    }


def templates(folder, rules=RULES):
    old = json.loads((folder / "audit.json").read_bytes())
    ids = [
        UUID(i["run_id"])
        for i in old["reports"][0]["items"]
        if set(i["rules"].values()) & set(rules)
    ]
    db = create_engine(
        Settings().db_url, connect_args={"options": "-csearch_path=backsketch_methods"}
    )
    try:
        with db.connect() as conn:
            rows = conn.scalars(
                select(run_patterns.c.pattern_snapshot).where(run_patterns.c.backtest_id.in_(ids))
            )
            result = {r["rule_type"]: PatternSnapshot.model_validate(r) for r in rows}
            require(set(result) == set(rules), "Snapshot pola lama tidak lengkap")
            return result
    finally:
        db.dispose()


def compare_labels(history, folder, checksum):
    patterns = templates(folder)
    totals = []
    missed = []
    sets = [
        (
            "T40",
            "2026-01-01",
            "2026-11-30",
            "bdc02e7483a96a383e8b8026e1b8e120cec2d1f285135eb78260685b1e230c93",
        ),
        (
            "T41",
            "2020-04-10",
            "2021-12-31",
            "4e2ef8a4810da1b9e72f13d6fd49f2c38160a75e6971a208ee84c068d47dc1ca",
        ),
        ("T35", "2022-01-01", "2025-12-31", checksum),
    ]
    for code, start, end, expected in sets:
        left, right = map(date.fromisoformat, (start, end))
        rows = parse(
            [
                r
                for f in sorted((history / code).glob("ohlc_*.json"))
                for r in json.loads(f.read_bytes())
            ],
            left,
            right,
        )
        dataset = MarketSeries(
            coverage=coverage(left, right, [r.date for r in rows]),
            bars=rows,
            dataset_hash="",
            warnings=[],
            fetched_at=datetime.now(UTC),
        )
        require(dataset.checksum() == expected, f"Checksum berbeda untuk {code}")
        dates = {str(row.date): i for i, row in enumerate(rows)}
        reference = labels(code)
        for version in ("3.1.2", "3.1.3"):
            for rule in RULES:
                hits, _ = scan(
                    rows,
                    patterns[rule],
                    85,
                    "dtw",
                    double_rules=V3_DOUBLE,
                    preset=METHOD_PROFILES[version],
                )
                found = {str(h.confirmation_date) for h in hits}
                pos, neg = (set(reference[rule][kind]) for kind in ("positive", "negative"))
                require(
                    not pos & neg and pos | neg <= dates.keys(), f"Label tidak sesuai {rule} {code}"
                )
                totals.append(
                    [
                        code,
                        version,
                        rule,
                        len(pos & found),
                        len(neg & found),
                        len(pos - found),
                        len(neg - found),
                    ]
                )
                if version == "3.1.3":
                    for day in sorted(pos - found):
                        i = dates[day]
                        window = rows[max(0, i - 20) : i + 1]
                        reason, detail = explain_reversal(window, rule)
                        missed.append(
                            {
                                "dataset": code,
                                "stage": reason,
                                "rule": rule,
                                "date": day,
                                "status": "legacy",
                                "keep": False,
                                "note": f"{code} · Pemeriksaan pembanding hingga D. {detail}",
                                "bars": [r.model_dump(mode="json") for r in window],
                                "evidence": {"pivots": [], "neckline": [], "showClose": True},
                            }
                        )
    with (folder / "fn-labels.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["dataset", "engine", "rule", "TP", "FP", "FN", "TN"])
        writer.writerows(totals)
    with (folder / "fn-legacy-cases.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["dataset", "rule", "date", "stage", "note"],
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(missed)
    return totals, missed
