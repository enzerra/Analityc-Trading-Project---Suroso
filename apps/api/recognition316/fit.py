"""Pre-2026 isolated model selection. No test-set reads in the selection logic."""

import csv
import json
from dataclasses import asdict
from datetime import date, timedelta
from hashlib import sha256

from .core import WINDOWS, Trial, frame
from .diagnose import panels
from .inputs import LOCAL, OUT, RULES
from .metrics import save, score


def period(end):
    d = date.fromisoformat(end)
    if d.year >= 2026 or (d - timedelta(days=37)).year != d.year:
        return None
    return d.year


def choose(scores):
    return max(
        range(len(scores)),
        key=lambda j: (scores[j]["f1"] if scores[j]["f1"] is not None else -1, -scores[j]["fp"]),
    )


def variants(k):
    base = [Trial(), Trial(mode="pivot")]
    if k < 14:
        base.extend(Trial(window=w) for w in WINDOWS[:-1])
        base.extend(Trial(volatility=v) for v in ("atr", "median", "percent"))
    if k < 4:
        base.extend(
            Trial(mode=m, threshold=t) for m in ("free", "band", "bank") for t in (75, 80, 85, 90)
        )
    return base


def load_csv(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def ident(opt):
    return f"{opt.mode}/{opt.window}/{opt.volatility}/" + (
        str(opt.threshold) if opt.mode in ("free", "band", "bank") else "-"
    )


def load_profile():
    data = (OUT / "profile.json").read_bytes()
    if sha256(data).hexdigest() != (OUT / "profile.sha256").read_text().strip():
        raise ValueError("Unsealed configuration")
    raw = json.loads(data)
    return {k: Trial(**raw[name]) for k, name in enumerate(RULES)}


def fit():
    old = {
        (r["panel"], r["asset"], r["date"], RULES.index(r["rule"])): int(r["baseline"])
        for r in load_csv(LOCAL / "baseline.csv")
        if period(r["date"])
    }
    sweeps = {
        (r["panel"], r["asset"], r["date"], int(r["k"]), int(r["threshold"])): int(r["hit"])
        for r in load_csv(LOCAL / "thresholds.csv")
    }
    data = [[] for _ in RULES]
    for ref, asset, end, group, bars, y in panels():
        year = period(end)
        if year is None:
            continue
        indices = [k for k in range(18) if y[k] >= 0]
        opts = {k: variants(k) for k in indices}
        # Shared endpoint calculations. Check the event ledger separately after freezing.
        hits = {
            opt: frame(bars, opt, [k for k in indices if opt in opts[k]])
            for opt in dict.fromkeys(q for k in indices for q in opts[k])
        }
        for k in indices:
            key = (ref, asset, end, k)
            result = {ident(q): hits[q][k].state == "CONFIRMED" for q in opts[k]}
            result["315/85"] = old[key]
            if k < 4:
                for t in (75, 80, 90):
                    result["315/" + str(t)] = sweeps[(*key, t)]
            data[k].append((year, group, int(y[k]), result))
    grid = []
    walk = []
    selected = {}
    for k, name in enumerate(RULES):
        opts = variants(k)
        cases = data[k]

        def evaluate(items, method):
            return score(
                {j: v[2] for j, v in enumerate(items)},
                [j for j, v in enumerate(items) if v[3][method]],
            )

        def select(train, opts=opts):
            if not any(v[2] for v in train):
                return opts[0]
            return opts[choose([evaluate(train, ident(q)) for q in opts])]

        for year in (2023, 2024, 2025):
            train = [v for v in cases if v[0] < year]
            test = [v for v in cases if v[0] == year]
            pick = select(train)
            for method in ("315/85", ident(pick)):
                walk.append(
                    {"rule": name, "year": year, "train_n": len(train), "method": method}
                    | evaluate(test, method)
                )
        validation = [v for v in cases if v[0] >= 2023]
        pick = select(validation)
        for group in ("all", "random", "challenge"):
            subset = [v for v in validation if group == "all" or v[1] == group]
            for method in cases[0][3]:
                grid.append(
                    {
                        "rule": name,
                        "group": group,
                        "method": method,
                        "selected": int(ident(pick) == method),
                    }
                    | evaluate(subset, method)
                )
        selected[name] = asdict(pick)
    save(OUT / "ablation.csv", grid)
    save(OUT / "walk.csv", walk)
    data = (json.dumps(selected, indent=2) + "\n").encode()
    path = OUT / "profile.json"
    if path.exists() and json.loads(path.read_bytes()) != selected:
        raise ValueError("Would overwrite previous experiment")
    path.write_bytes(data)
    digest = sha256(data).hexdigest()
    (OUT / "profile.sha256").write_bytes((digest + "\n").encode())
    print(digest)
    for k, opt in load_profile().items():
        print(RULES[k], ident(opt))


if __name__ == "__main__":
    fit()
