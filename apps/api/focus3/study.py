"""Freeze votes, screen on development and choose the final profile on validation."""

import csv
import json
from dataclasses import asdict, replace
from pathlib import Path

from recognition316.inputs import RULES
from recognition316.metrics import save, score
from scripts.blind316 import freeze
from stage1.ballots import candles, sha
from stage1.fit import load_profile
from stage1.panels import agree, parse

from .engine import KEYS, Response, Retest, baseline, pullback, respond
from .extra import extra
from .packet import OUT, checked, manifest

LOCK = OUT / "profile.json"
TARGET = {"precision": 0.85, "recall": 0.80, "f1": 0.82}


def reviewers(i, supplement=False):
    if supplement:
        if not 1 <= i <= 180:
            raise ValueError("Unknown extra chart")
        return "VW"
    if not 1 <= i <= 360:
        raise ValueError("Unknown chart")
    return ("XY", "XZ", "YZ")[(i - 1) // 120]


def consensus(left, right, k):
    x, y = [parse(code, k - 4) for code in (left, right)]
    return agree(x[0], y[0]), x, y


def read(name, keep):
    supplement = name in "VW"
    path = OUT / f"{name}.tsv"
    if sha(path) != json.loads((OUT / "sealed.json").read_bytes())[name]:
        raise ValueError("Changed ballot")
    seen = set()
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        data = csv.DictReader(f, delimiter="\t")
        if data.fieldnames != ["id", "s", "r", "t", "note"]:
            raise ValueError("Unexpected columns")
        for r in data:
            i = int(r["id"])
            if (
                i in seen
                or name not in reviewers(i, supplement)
                or None in r
                or not (r["note"] or "").strip()
            ):
                raise ValueError(f"Invalid row {name} {i}")
            seen.add(i)
            if i in keep:
                out[i] = r
    if len(seen) != (180 if supplement else 240):
        raise ValueError(f"Incomplete ballot {name}")
    return out


def panel(folds, supplement=False):
    data = extra() if supplement else checked()
    if supplement and manifest(data) != json.loads((OUT / "extra.json").read_bytes()):
        raise ValueError("Changed supplement")
    rows = [r for r in data if r["fold"] in folds]
    keep = {r["id"] for r in rows}
    ballots = {name: read(name, keep) for name in ("VW" if supplement else "XYZ")}
    ctrl = load_profile()
    for r in rows:
        i = r["id"]
        r["reviewers"] = reviewers(i, supplement)
        x, y = [ballots[name][i] for name in r["reviewers"]]
        r["rows"] = candles(r)
        r["old"] = baseline(r["rows"], ctrl)
        r["notes"] = (x["note"], y["note"])
        r["votes"] = {k: consensus(x[c], y[c], k) for k, c in zip(KEYS, "srt", strict=True)}
    return rows


def options(k):
    yield None
    if k == 8:
        for pad in (0.06, 0.14, 0.23):
            for margin in (0.25, 0.15, 0.35):
                for distance, depth, wick in (
                    (0.45, 0.24, 0.1),
                    (0.58, 0.25, 0.15),
                    (0.32, 0.12, 0.2),
                ):
                    yield Retest(distance, margin, pad, depth, wick)
        for ceiling in (14, 22, 30):
            for pad in (0.06, 0.15):
                for margin in (0.10, 0.25):
                    for wick in (0.05, 0.15):
                        yield Retest(0.45, margin, pad, 0.32, wick, ceiling)
    else:
        for reach in (0.28, 0.18, 0.36):
            for recovery, clearance in ((0.25, 0.10), (0.15, 0.06), (0.4, 0.16)):
                for breach, prominence in ((0.24, 0.45), (0.42, 0.55), (0.18, 0.70)):
                    base = Response(reach, recovery, clearance, breach, prominence)
                    yield base
                    yield replace(base, body=0.35)


def passed(s):
    return all((s[key] or 0) >= v for key, v in TARGET.items())


def utility(s):
    gap = sum(max(0, v - (s[key] or 0)) for key, v in TARGET.items())
    return (s["f1"] or 0) - 0.15 * gap


def predict(r, k, p):
    if p is None:
        return r["old"][k]
    if k == 8:
        return pullback(r["rows"], p)
    return respond(r["rows"], k, p)


def select(data, supplement):
    if {r["fold"] for r in data} != {"dev", "validation"}:
        raise ValueError("Expected development and validation only")
    if {r["fold"] for r in supplement} != {"retune"}:
        raise ValueError("Expected retune only")
    selected = {}
    report = []
    for k in KEYS:
        grid = list(options(k))

        def measure(items, indices, rule=k, choices=grid):
            truth = {r["id"]: r["votes"][rule][0] for r in items}
            out = {}
            for i in indices:
                hits = tuple(
                    r["id"]
                    for r in items
                    if predict(r, rule, choices[i]).state == "CONFIRMED" and truth[r["id"]] != -1
                )
                out[i] = (score(truth, hits), hits)
            return out

        dev = measure(data if k == 8 else [r for r in data if r["fold"] == "dev"], range(len(grid)))
        order = sorted(dev, key=lambda i: (-utility(dev[i][0]), dev[i][0]["fp"], i))
        seen = set()
        finalists = {0, 1}
        for i in order:
            if dev[i][1] not in seen:
                finalists.add(i)
                seen.add(dev[i][1])
            if len(seen) >= 6:
                break
        val = measure(
            supplement if k == 8 else [r for r in data if r["fold"] == "validation"],
            sorted(finalists),
        )

        def rank(i, validation=val, development=dev):
            v = validation[i][0]
            d = development[i][0]
            if not v["positive"]:
                v = d
            return passed(v), 0.65 * utility(v) + 0.35 * utility(d), -v["fp"], -i

        best = max(val, key=rank)
        selected[RULES[k]] = None if best == 0 else asdict(grid[best])
        for fold, results in (
            ("screen" if k == 8 else "dev", dev),
            ("retune" if k == 8 else "validation", val),
        ):
            for i, (s, _) in results.items():
                report.append(
                    {
                        "rule": RULES[k],
                        "fold": fold,
                        "option": i,
                        "profile": str(grid[i] or "stage1"),
                        "shortlist": int(i in finalists),
                        "chosen": int(i == best),
                        "target": int(passed(s)),
                        **s,
                    }
                )
    return selected, report


def fingerprints():
    files = [OUT / x for x in ("PROTOCOL.md", "packet.json", "extra.json", "sealed.json")]
    files.extend(
        Path(__file__).with_name(n) for n in ("engine.py", "study.py", "packet.py", "extra.py")
    )
    return {p.name: sha(p) for p in files}


def locked():
    signature = LOCK.with_suffix(".sha256")
    if not signature.exists() or signature.read_text(encoding="ascii").strip() != sha(LOCK):
        raise ValueError("Modified profile")
    data = json.loads(LOCK.read_bytes())
    if data["inputs"] != fingerprints():
        raise ValueError("Locked inputs changed")
    opts = data["rules"]
    return {
        k: None if opts[RULES[k]] is None else (Retest if k == 8 else Response)(**opts[RULES[k]])
        for k in KEYS
    }


if __name__ == "__main__":
    config, report = select(panel({"dev", "validation"}), panel({"retune"}, True))
    checksum = freeze(LOCK, {"inputs": fingerprints(), "rules": config})
    signature = LOCK.with_suffix(".sha256")
    if not signature.exists():
        with signature.open("x", encoding="ascii") as file:
            file.write(checksum + "\n")
    locked()
    print(checksum)
    save(OUT / "profiles.csv", report)
