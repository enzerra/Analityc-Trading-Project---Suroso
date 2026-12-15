"""Reproduce shuffled charts, validate independent AI votes and compare zone detectors."""

import argparse
import csv
import json
from datetime import date
from hashlib import sha256
from random import Random

from scripts.blind316 import chart, digest, sample

from .additional import delta
from .fit import load_csv, load_profile
from .inputs import DAY, LOCAL, RULES, archive, day, original
from .metrics import save, score
from .stream import Scanner, replay
from .zones import DIR, SIDES, configured

PACKET = "1d42c568d727f309a77a98594990dec5bc9804f86e8527f5aa294dec233755ad"
TRIAL = "823d161e0a96e662f9e2c6295a00bf31ab347856fac19e9a00f064d4803a0bcd"
WORK = LOCAL / "zones"
NAMES = ("support", "resistance")
ENGINES = ("315", "316", "flip")


def packet():
    allrows = archive("coinbase_SOL_USD_1d")
    days = {day(c.time): i for i, c in enumerate(allrows)}
    pool = [d for d in days if "2026-02-07" <= d <= "2026-04-15" and d != "2026-03-05"]
    extra = sorted(Random(317).sample(pool, 60))
    original_rows = sample()
    picks = [(r["day"], "pilot", r["id"]) for r in original_rows] + [
        (d, "additional", i) for i, d in enumerate(extra, 1)
    ]
    Random(708).shuffle(picks)
    records = []
    for n, (d, source, origin) in enumerate(picks, 1):
        i = days[d]
        rows = allrows[i - 37 : i + 1]
        if (
            len(rows) != 38
            or rows[-1].time - rows[0].time != 37 * DAY
            or not all(c.volume and c.volume > 0 for c in rows)
        ):
            raise ValueError("Incomplete chart")
        bars = [[v.open, v.high, v.low, v.close] for v in rows]
        if source == "pilot" and original_rows[origin - 1]["bars"] != bars:
            raise ValueError("Pilot mismatch")
        records.append(
            {"day": d, "source": source, "origin": origin, "id": n, "sha256": digest(bars)}
        )
    if digest(records) != PACKET or json.loads((DIR / "manifest.json").read_bytes()) != records:
        raise ValueError("Changed manifest")
    return [r | {"rows": allrows[days[r["day"]] - 37 : days[r["day"]] + 1]} for r in records]


def prepare(items=None, folder=WORK):
    folder.mkdir(parents=True, exist_ok=True)
    for item in packet() if items is None else items:
        name = f"{item['id']:03d}"
        bars = [[v.open, v.high, v.low, v.close] for v in item["rows"]]
        (folder / (name + ".png")).write_bytes(chart(bars))
        nums = [
            " ".join([str(i), *(f"{p / bars[0][0] * 100:.4f}" for p in row)])
            for i, row in enumerate(bars, 1)
        ]
        (folder / (name + ".txt")).write_text("\n".join(nums), encoding="utf8")


def read_vote(value, pivots, reason):
    anchors = [] if pivots == "-" else [int(j) for j in pivots.split(",")]
    if value not in ("Y", "N", "?") or not reason.strip() or (value == "Y" and not anchors):
        raise ValueError("Incomplete vote")
    if any(not 1 <= j <= 37 for j in anchors) or len(set(anchors)) != len(anchors):
        raise ValueError("Invalid pivot")
    return value, sorted(anchors), reason


def votes(name, size=120):
    path = DIR / f"{name}.tsv"
    data = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        if reader.fieldnames != ["id", "support", "sp", "s_note", "resistance", "rp", "r_note"]:
            raise ValueError("Unexpected columns")
        for r in reader:
            n = int(r["id"])
            if n in data or None in r:
                raise ValueError("Repeated id or malformed review")
            data[n] = [read_vote(r[key], r[key[0] + "p"], r[key[0] + "_note"]) for key in NAMES]
    if set(data) != set(range(1, size + 1)):
        raise ValueError("Partial review")
    return data


def agreement(a, b):
    if a != b or "?" in (a, b):
        return -1
    return int(a == "Y")


def matched(pivot, ids):
    return int(any(abs(pivot - j) <= 1 for j in ids)) if pivot is not None and ids else None


def inspect_chart(bars, cfg):
    trace = {}

    def log(k, at, z):
        trace[k] = z

    s = Scanner("SOL-USD", DAY, cfg, SIDES, logger=log)
    for row in bars:
        s.push(row, asof=row.time + DAY)
    if replay(bars, DAY, config=cfg, indices=SIDES) != s.events:
        raise ValueError("Replay mismatch")
    return trace


def predictions(items):
    if sha256((DIR / "trial.json").read_bytes()).hexdigest() != TRIAL:
        raise ValueError("Unsealed")
    cfg = load_profile()
    trial = configured()
    past = {
        (r["date"], r["rule"]): r
        for r in load_csv(LOCAL / "decisions.csv")
        if r["panel"] == "SOL-38"
    }
    for item in items:
        bars = item["rows"]
        old = original(bars, DAY, SIDES)
        ref = inspect_chart(bars, cfg)
        new = inspect_chart(bars, trial)
        for k in SIDES:
            d = item["day"]
            key = (k, bars[-1].time)
            p = old.get(key)
            old_anchor = (
                (p.evidence.pivots[0].date - date.fromisoformat(day(bars[0].time))).days + 1
                if p
                else None
            )
            r = {
                "source": item["source"],
                "chart": item["origin"],
                "id": item["id"],
                "date": d,
                "rule": RULES[k],
                "315": int(bool(p)),
                "315_pivot": old_anchor,
            }
            for engine, z in (("316", ref[k]), ("flip", new[k])):
                r[engine] = int(z.state == "CONFIRMED")
                r[engine + "_pivot"] = (
                    1 + (z.anchors[0] - bars[0].time) // DAY if z.anchors else None
                )
                r[engine + "_reason"] = z.reason
            r["prior"] = None
            if item["source"] == "pilot":
                saved = past[d, RULES[k]]
                if int(saved["baseline"]) != r["315"] or int(saved["candidate"]) != r["316"]:
                    raise ValueError("Pilot replay changed")
                r["prior"] = int(saved["label"])
            yield r


def reviewed(items, names=("M", "N"), recovery=None):
    readers = {name: votes(name, len(items)) for name in names}
    extra = {}
    if recovery is not None:
        extra = {item["id"]: inspect_chart(item["rows"], recovery) for item in items}
    for r in predictions(items):
        k = RULES.index(r["rule"]) - 4
        if recovery is not None:
            z = extra[r["id"]][k + 4]
            r["recovery"] = int(z.state == "CONFIRMED")
            r["recovery_pivot"] = (
                38 - (date.fromisoformat(r["date"]) - date.fromisoformat(day(z.anchors[0]))).days
                if z.anchors
                else None
            )
            r["recovery_reason"] = z.reason
            if (z.reason == "3.1.5") != bool(r["315"]):
                raise ValueError("Lost baseline parity")
        for name, forms in readers.items():
            vote, points, note = forms[r["id"]][k]
            r[name] = vote
            r[name + "_pivots"] = ",".join(map(str, points))
            r[name + "_note"] = note
            for engine in (*ENGINES, "recovery") if recovery is not None else ENGINES:
                r[engine + "_" + name] = (
                    matched(r[engine + "_pivot"], points) if vote == "Y" else None
                )
        r["label"] = agreement(r[names[0]], r[names[1]])
        yield r


def agreement_stats(rows, names):
    agreed = [r for r in rows if r["label"] >= 0]
    certain = [r for r in rows if "?" not in (r[names[0]], r[names[1]])]
    count = len(certain)
    m = sum(r[names[0]] == "Y" for r in certain)
    n = sum(r[names[1]] == "Y" for r in certain)
    expected = m * n + (count - m) * (count - n)
    return {
        "total": len(rows),
        "yes": sum(r["label"] == 1 for r in rows),
        "no": sum(r["label"] == 0 for r in rows),
        "opposite": count - len(agreed),
        "unsure": len(rows) - count,
        "coverage": len(agreed) / len(rows),
        "kappa_certain": (len(agreed) * count - expected) / (count * count - expected)
        if count * count != expected
        else None,
        "prior_reversed": sum(r["prior"] in (0, 1) and r["prior"] != r["label"] for r in agreed)
        if rows[0]["source"] == "pilot"
        else None,
    }


def report(rows, names=("M", "N"), engines=ENGINES, prefix=""):
    totals = []
    pairs = []
    change = []
    for source in dict.fromkeys(r["source"] for r in rows):
        for rule in [RULES[4], RULES[5], "both"]:
            subset = [r for r in rows if r["source"] == source and rule in ("both", r["rule"])]
            meta = {"source": source, "rule": rule}
            pairs.append(meta | agreement_stats(subset, names))
            for evaluator in (*names, "consensus"):
                truth = {
                    i: r["label"]
                    if evaluator == "consensus"
                    else agreement(r[evaluator], r[evaluator])
                    for i, r in enumerate(subset)
                }
                clusters = {
                    i: date.fromisoformat(r["date"]).toordinal() // 7 for i, r in enumerate(subset)
                }
                for engine in engines:
                    hits = [i for i, r in enumerate(subset) if r[engine]]
                    stats = score(truth, hits, clusters=clusters)
                    aligned = sum(
                        subset[i][engine + "_" + names[0]]
                        == subset[i][engine + "_" + names[1]]
                        == 1
                        for i in hits
                        if truth[i] == 1
                    )
                    totals.append(
                        meta
                        | {
                            "review": evaluator,
                            "engine": engine,
                            "pivot_both": aligned if evaluator == "consensus" else None,
                        }
                        | stats
                    )
            for ref in ("315", "316"):
                data = [
                    {
                        "date": r["date"],
                        "asset": "SOL",
                        "label": r["label"],
                        "baseline": r[ref],
                        "candidate": r[engines[-1]],
                    }
                    for r in subset
                ]
                change.append(meta | {"ref": ref} | delta(data))
    save(DIR / (prefix + "agreement.csv"), pairs)
    save(DIR / (prefix + "metrics.csv"), totals)
    save(DIR / (prefix + "change.csv"), change)
    save(DIR / (prefix + "charts.csv"), rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "evaluate"))
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
        return
    expected = json.loads((DIR / "sealed.json").read_bytes())
    for name in ("M", "N"):
        if sha256((DIR / f"{name}.tsv").read_bytes()).hexdigest() != expected[name]:
            raise ValueError("Changed vote file")
    rows = sorted(reviewed(packet()), key=lambda r: (r["source"] != "pilot", r["chart"], r["rule"]))
    report(rows)


if __name__ == "__main__":
    main()
