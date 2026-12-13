"""SOL/USD replay in a standalone process. No app, API key, network or database writes."""

import json
import os
import runpy
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import UUID

from app.engine import matching
from app.engine.rules import Evidence
from app.market import parse
from app.schemas import DAY
from review.panel import RULES, freeze, verify
from review.report import predictions
from review.study import CHECKSUM, pilot

from study import confirm, save

API = Path(matching.__file__).resolve().parents[2]
FAMILIES = runpy.run_path(str(API / "alembic/versions/004_builtin.py"))["FAMILIES"]
METHODS = [(m, t) for m in ("LOCAL", "PIP", "DC") for t in (0.125, 0.25)]


def template(code):
    for i, (_, group) in enumerate(FAMILIES, 1):
        for j, (rule, values) in enumerate(group):
            if RULES[code] == rule:
                return SimpleNamespace(
                    rule_type=rule,
                    direction="bearish" if j else "bullish",
                    pattern_id=UUID(int=10 * i + j),
                    duration_days=len(values) - 1,
                    points=[SimpleNamespace(t=k, p=y) for k, y in enumerate(values)],
                )
    raise ValueError(code)


def scan(bars, code, method, tol):
    pattern = template(code)

    def rulecheck(rule, values, start, *, adaptive):
        assert rule == RULES[code] and adaptive
        return Evidence() if confirm(values, code, method, tol) else None

    def events():
        rows, _ = matching.scan(bars, pattern, 85, "dtw")
        return {r.confirmation_date: (r.start_date, r.score) for r in rows}

    with patch.object(matching, "confirm", rulecheck):
        selected = events()
    if (method, tol) == ("LOCAL", 0.125):
        assert selected == events(), "production mismatch"
    return set(selected)


def source(key, start, end, checksum):
    rows = [
        r
        for f in sorted(Path(os.environ[key]).glob("ohlc_*.json"))
        for r in json.loads(f.read_text())
    ]
    series = freeze(parse(rows, date.fromisoformat(start), date.fromisoformat(end)))
    verify(series, checksum)
    print(key, len(series.bars), series.dataset_hash, flush=True)
    return series.bars


def panels():
    reference = pilot()
    p = {
        (day, code): code in answer.split("+")
        for day, answer in reference.items()
        if answer != "?"
        for code in RULES
    }
    yield "T41", source("BS_T41", "2020-04-10", "2021-12-31", CHECKSUM), p
    for key, file, start, end, periods in [
        (
            "BS_T35",
            "labels.json",
            "2022-01-01",
            "2025-12-31",
            [(2022, 2024), (2025, 2025)],
        ),
        ("BS_T40", "labels_2026.json", "2026-01-01", "2026-11-30", [(2026, 2026)]),
    ]:
        labels = json.loads((API / "tests" / file).read_text())
        bars = source(key, start, end, labels["dataset_hash"])
        for left, right in periods:
            p = {
                (date.fromisoformat(d), code): answer == "positive"
                for code, rule in RULES.items()
                for answer in ["positive", "negative"]
                for d in labels[rule][answer]
                if left <= int(d[:4]) <= right
            }
            yield (
                f"{left}-{right}" if left != right else str(left),
                [b for b in bars if left <= b.date.year <= right],
                p,
            )


def stats(gold, hits):
    known = set(gold)
    pos = {key for key, v in gold.items() if v}
    tp, fp, fn, tn = (
        len(hits & pos),
        len(hits & (known - pos)),
        len(pos - hits),
        len(known - pos - hits),
    )
    ratio = lambda a, b: a / b if b else None
    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "unscored": len(hits - known),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
    }


def main():
    scores, events, by_rule = [], [], []
    for panel, bars, gold in panels():
        prices = {b.date: b.close for b in bars}
        for method, tol in METHODS:
            config = {"panel": panel, "selector": method, "tolerance": tol}
            hits = set()
            for code in RULES:
                dates = scan(bars, code, method, tol)
                if panel == "T41" and (method, tol) == ("LOCAL", 0.125):
                    assert dates == predictions()["2.0.0"][RULES[code]]
                found = {(d, code) for d in dates}
                by_rule.append(
                    config
                    | {"code": code}
                    | stats({k: v for k, v in gold.items() if k[1] == code}, found)
                )
                hits.update(found)
            correct = up = down = available = 0
            for d, c in sorted(set(gold) | hits):
                k = (d, c)
                move = ""
                if k in hits and d + 14 * DAY in prices:
                    diff = prices[d + 14 * DAY] - prices[d]
                    move = "up" if diff > 0 else "down" if diff < 0 else "flat"
                    up += diff > 0
                    down += diff < 0
                    correct += diff > 0 if c in ("DB", "IH") else diff < 0
                    available += 1
                events.append(
                    config
                    | {
                        "date": d,
                        "code": c,
                        "label": int(gold[k]) if k in gold else "",
                        "hit": int(k in hits),
                        "move14": move,
                    }
                )
            result = (
                config
                | stats(gold, hits)
                | {
                    "hits": len(hits),
                    "correct14": correct,
                    "available14": available,
                    "always_up14": up,
                    "always_down14": down,
                }
            )
            scores.append(result)
            print(*result.values(), flush=True)
    save("sol.csv", scores)
    save("events.csv", events)
    save("by_rule.csv", by_rule)


if __name__ == "__main__":
    main()
