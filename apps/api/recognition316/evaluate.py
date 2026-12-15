"""Exact paired evaluation. Writes per-rule scores, raw decisions and diagnostic evidence."""

import json
from datetime import date
from hashlib import sha256

from dataset.build import label_matrix, reference_bars
from dataset.sources import midnight
from review.panel import RULES as CODES
from review.study import pilot
from scripts.t41_forensics import PERIODS

from .diagnose import panels
from .fit import load_csv, load_profile
from .inputs import DAY, LOCAL, OUT, RULES, Candle, archive, day, original
from .metrics import save, score
from .stream import Scanner

PILOT_HASH = "131822f2b15b7c6a707ea86b4fd9db792dfc6dff71fd289645fd83410932fcf2"


def compare(name, rows, continuous=False):
    summary = []
    pairs = []
    for rule in (*RULES, "all"):
        subset = [r for r in rows if r["rule"] == rule or rule == "all"]
        if not subset:
            continue
        keys = [(r["asset"], r["date"], r["rule"]) for r in subset]
        if len(set(keys)) != len(keys):
            raise ValueError("Repeated audit cell")
        multiple = len({v[0] for v in keys}) > 1
        clusters = {
            k: k[0] if multiple else date.fromisoformat(k[1]).toordinal() // 7 for k in keys
        }
        truth = dict(zip(keys, [r["label"] for r in subset], strict=True))
        pair = {"panel": name, "rule": rule}
        for engine, prefix in (("baseline", "old"), ("candidate", "new")):
            hits = [k for k, r in zip(keys, subset, strict=True) if r[engine]]
            result = score(truth, hits, continuous=continuous and rule != "all", clusters=clusters)
            summary.append(
                {
                    "panel": name,
                    "rule": rule,
                    "engine": engine,
                    "unknown": len(subset) - result["n"],
                }
                | result
            )
            for col in ("n", "positive", "detected", "tp", "fp", "fn", "precision", "recall", "f1"):
                pair[col if col in ("n", "positive") else prefix + "_" + col] = result[col]
        pairs.append(pair)
    return summary, pairs


def scan(rows, config, ask, days):
    logged = {}

    def note(k, at, z):
        if at - DAY in days:
            logged[k, at - DAY] = z

    sc = Scanner("panel", DAY, config, ask, logger=note)
    found = {}
    for c in rows:
        for e in sc.push(c, asof=c.time + DAY):
            if e.state == "CONFIRMED":
                found[e.k, e.at - DAY] = e
    for key, z in logged.items():
        event = found.get(key)
        yield (
            key,
            {
                "candidate": int(bool(event)),
                "reason": z.reason if z.state != "CONFIRMED" or event else "duplicate anchors",
                "state": z.state if z.state != "CONFIRMED" or event else "SUPPRESSED",
                "anchors": " ".join(map(day, z.anchors)),
                "waiting_bars": (event.at - event.first_seen) // DAY if event else None,
                "scale": z.scale,
                "line": z.line,
                "width": z.width,
            },
        )


def legacy_panels(config):
    old = {
        (r["panel"], r["asset"], r["date"], r["rule"]): int(r["baseline"])
        for r in load_csv(LOCAL / "baseline.csv")
    }
    for ref, asset, end, group, bars, y in panels():
        ask = [k for k in range(18) if y[k] != -2]
        for (k, t), details in scan(bars, config, ask, {bars[-1].time}):
            yield {
                "panel": ref,
                "asset": asset,
                "date": end,
                "group": group,
                "rule": RULES[k],
                "label": int(y[k]),
                "baseline": old.pop((ref, asset, end, RULES[k])),
            } | details
    if old:
        raise ValueError("Omitted panel cells")


def historical_sol(config):
    data, chosen = reference_bars()
    labels = label_matrix([b.date for b in data], pilot(), chosen)
    for ref, periods in PERIODS.items():
        for lo, hi in periods:
            take = [i for i, b in enumerate(data) if lo <= b.date.year <= hi]
            series = [
                Candle(
                    midnight(data[i].date),
                    *[float(getattr(data[i], a)) for a in ("open", "high", "low", "close")],
                    None,
                )
                for i in take
            ]
            gold = {
                (RULES.index(name), midnight(data[i].date)): int(labels[i, j])
                for i in take
                for j, name in enumerate(CODES.values())
            }
            old = original(series, DAY, range(4))
            for (k, t), details in scan(series, config, range(4), {v.time for v in series}):
                truth = gold[k, t]
                if truth >= 0 or (k, t) in old or details["candidate"]:
                    yield {
                        "panel": ref,
                        "asset": "SOL",
                        "date": day(t),
                        "group": "historical",
                        "rule": RULES[k],
                        "label": truth,
                        "baseline": int((k, t) in old),
                    } | details


def blind(config):
    raw = (OUT / "blind/ai.json").read_bytes()
    if sha256(raw).hexdigest() != PILOT_HASH:
        raise ValueError("Pilot label file changed")
    pilot_rows = json.loads(raw)["labels"]
    rows = archive("coinbase_SOL_USD_1d")
    indexes = {day(c.time): i for i, c in enumerate(rows)}
    dates = {r["day"] for r in pilot_rows}
    tset = {rows[indexes[d]].time for d in dates}
    if len(tset) != 60 or len(pilot_rows) != 1080:
        raise ValueError("Incomplete pilot")
    for span in ("38", "continuous"):
        if span == "continuous":
            new = dict(scan(rows, config, range(18), tset))
            old = original(rows, DAY)
        else:
            new = {}
            old = {}
            for d in sorted(dates):
                i = indexes[d]
                bars = rows[i - 37 : i + 1]
                if len(bars) != 38 or bars[-1].time - bars[0].time != 37 * DAY:
                    raise ValueError("Incomplete pilot window")
                old.update(
                    {key: s for key, s in original(bars, DAY).items() if key[1] == bars[-1].time}
                )
                new.update(scan(bars, config, range(18), {bars[-1].time}))
        for r in pilot_rows:
            k = RULES.index(r["pattern"])
            timestamp = rows[indexes[r["day"]]].time
            truth = {"valid": 1, "invalid": 0, "uncertain": -1}[r["status"]]
            yield {
                "panel": "SOL-" + span,
                "asset": "SOL",
                "date": r["day"],
                "group": r["cohort"],
                "rule": RULES[k],
                "label": truth,
                "baseline": int((k, timestamp) in old),
            } | new[k, timestamp]


def main():
    config = load_profile()
    metrics = []
    paired = []

    def report(name, rows, continuous=False):
        m, p = compare(name, rows, continuous)
        metrics.extend(m)
        paired.extend(p)
        print(
            name,
            *[(r["tp"], r["fp"], r["fn"], round(r["f1"] or 0, 4)) for r in m if r["rule"] == "all"],
            flush=True,
        )

    past = list(legacy_panels(config))
    save(LOCAL / "legacy-decisions.csv", past)
    for name in ("v2", "holdout314", "holdout315", "all", "2026"):
        subset = [
            r
            for r in past
            if r["panel"] == name or name == "all" or (name == "2026" and r["date"] >= "2026-02-07")
        ]
        report(name, subset)
        for group in ("challenge", "random"):
            report(name + "-" + group, [r for r in subset if r["group"] == group])
    refs = list(historical_sol(config))
    save(
        OUT / "reversals.csv",
        [r for r in refs if r["label"] == 1 or r["baseline"] or r["candidate"]],
    )
    for name in PERIODS:
        report(name, [r for r in refs if r["panel"] == name])
        old = next(r for r in paired if r["panel"] == name and r["rule"] == "all")
        expected = next(
            r
            for r in load_csv(OUT / "t41-scores.csv")
            if r["panel"] == name and r["version"] == "3.1.5" and r["code"] == "all"
        )
        if any(old["old_" + x] != int(expected[x.upper()]) for x in ("tp", "fp", "fn")):
            raise ValueError("Baseline mismatch")
    pilot_data = list(blind(config))
    for span in ("38", "continuous"):
        label = "SOL-" + span
        subset = [r for r in pilot_data if r["panel"] == label]
        report(label, subset)
        for group in ("random", "chronological"):
            report(
                label + "-" + group,
                [r for r in subset if r["group"] == group],
                group == "chronological",
            )
    data = past + refs + pilot_data
    save(LOCAL / "decisions.csv", data)
    save(
        OUT / "errors.csv",
        [
            r
            for r in data
            if r["label"] >= 0 and (r["baseline"] != r["label"] or r["candidate"] != r["label"])
        ],
    )
    save(OUT / "metrics.csv", metrics)
    save(OUT / "comparison.csv", paired)


if __name__ == "__main__":
    main()
