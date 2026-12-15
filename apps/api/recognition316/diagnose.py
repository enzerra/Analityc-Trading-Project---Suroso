"""Opt-in, per-day branch trace, without changing a line in the baseline."""

import ast
import csv
import hashlib
import inspect
import json
import sys
from collections import Counter
from datetime import date
from functools import lru_cache

import numpy as np

from app.engine import matching, presets, rules, swings
from dataset.sources import midnight

from .inputs import DAY, LOCAL, OUT, ROOT, RULES, Candle, original
from .metrics import save

PANELS = {"labels18-v2": "v2", "holdout314": "holdout314", "holdout315": "holdout315"}


@lru_cache
def branches():
    mapping = {}
    for module in (presets, swings, rules, matching):
        for fn in vars(module).values():
            if not inspect.isfunction(fn) or fn.__module__ != module.__name__:
                continue
            lines, n = inspect.getsourcelines(fn)
            tree = ast.parse("".join(lines))
            by_line = {}
            for node in ast.walk(tree):
                if not isinstance(node, ast.If):
                    continue
                for stmt in node.body:
                    if isinstance(stmt, (ast.Continue, ast.Return, ast.Break)):
                        by_line[stmt.lineno + n - 1] = ast.unparse(node.test)
            mapping[fn.__code__] = by_line
    return mapping


def explain(rows, k):
    last = date.fromordinal(date(1970, 1, 1).toordinal() + rows[-1].time // DAY)
    evidence = Counter()
    mapping = branches()
    old = sys.gettrace()

    def trace(frame, event, arg):
        code = frame.f_code
        if code not in mapping:
            return None
        cond = mapping[code].get(frame.f_lineno)
        if (event == "line" and cond) or (
            event == "return"
            and code.co_name
            in (
                "candle",
                "structural",
                "breakout",
                "triangle_edges",
                "three_tests",
                "aligned_swings",
                "retest_contact",
                "clear_reversal",
                "prior_trend",
                "distinct_turns",
                "confirm_double",
                "confirm",
            )
        ):
            ctx = frame.f_locals
            if (
                "b" in ctx
                and hasattr(ctx["b"], "date")
                and ctx["b"].date != last
                and not RULES[k].endswith("retest")
            ):
                return trace
            if event == "line":
                evidence[f"{code.co_name}@{frame.f_lineno} {cond}"] += 1
            elif code.co_name == "retest_contact":
                evidence["contact " + str(arg)] += 1
            else:
                evidence[code.co_name + (" pass" if arg else " fail")] += 1
        return trace

    try:
        sys.settrace(trace)
        found = original(rows, DAY, [k])
    finally:
        sys.settrace(old)
    hit = found.get((k, rows[-1].time))
    path = " | ".join(f"{a} ×{n}" for a, n in evidence.items())
    if hit:
        p = hit.evidence
        path = (
            "accepted "
            + str(p.reason or "DTW")
            + " pivots="
            + ",".join(str(v.date) for v in p.pivots)
            + " | "
            + path
        )
    elif not path:
        path = "no eligible pivot/score candidate"
    return {"accepted": bool(hit), "path": path}


def panels():
    for name, ref in PANELS.items():
        folder = ROOT / ".local/datasets" / name
        meta = json.loads((ROOT / "research/labels18" / ref / "manifest.json").read_bytes())
        file = folder / "pilot/labels.npz"
        if hashlib.sha256(file.read_bytes()).hexdigest() != meta["sha256"][file.name]:
            raise ValueError("Panel hash differs")
        with np.load(file, allow_pickle=False) as bundle:
            data = dict(bundle)
            if list(data["rules"]) != list(RULES):
                raise ValueError("Rule order")
            for j in range(len(data["day"])):
                end = str(data["day"][j])
                t = midnight(date.fromisoformat(end))
                x = data["ohlc"][j]
                candles = [
                    Candle(t + (i - 37) * DAY, *map(float, v), None) for i, v in enumerate(x)
                ]
                yield ref, str(data["asset"][j]), end, str(data["group"][j]), candles, data["y"][j]


def collect():
    errors = []
    allrows = []
    archives = {}
    for name, ref in PANELS.items():
        file = ROOT / ".local/datasets" / name / "benchmark-315/details.csv"
        with file.open(encoding="utf8") as f:
            for r in csv.DictReader(f):
                archives[ref, r["asset"], r["date"], r["rule"]] = r
    for ref, asset, end, group, candles, y in panels():
        ask = [k for k, v in enumerate(y) if v != -2]
        found = original(candles, DAY, ask)
        for k in ask:
            truth = int(y[k])
            old = archives.pop((ref, asset, end, RULES[k]))
            hit = (k, candles[-1].time) in found
            if int(old["pilot"]) != truth or int(old["detected"]) != hit:
                raise ValueError("Replay changed")
            r = {
                "panel": ref,
                "asset": asset,
                "date": end,
                "group": group,
                "rule": RULES[k],
                "label": truth,
                "baseline": int(hit),
            }
            allrows.append(r)
            if truth in (0, 1) and truth != hit:
                why = explain(candles, k)
                if why["accepted"] != hit:
                    raise ValueError("Trace mismatch")
                errors.append(r | {"status": "FP" if hit else "FN", "trace": why["path"]})
    if archives:
        raise ValueError("Partial replay")
    save(LOCAL / "baseline.csv", allrows)
    save(OUT / "errors315.csv", errors)
    print(len(allrows), len(errors), Counter(e["status"] for e in errors))


if __name__ == "__main__":
    collect()
