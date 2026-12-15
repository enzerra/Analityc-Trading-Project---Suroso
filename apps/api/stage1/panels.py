"""Sample using raw OHLC only. Selection must not call any of the compared methods."""

import json
from datetime import date, timedelta
from random import Random
from statistics import median

from recognition316.fit import load_csv
from recognition316.inputs import DAY, LOCAL, ROOT, RULES, archive, day
from recognition316.zone_check import check_packet
from recognition316.zone_review import packet
from scripts.blind316 import chart, digest

DIR = ROOT / "research/stage1"
PRIVATE = ROOT / ".local/stage1"
NAMES = RULES[4:9]
FOLDS = (("dev", "2021", "2023"), ("validation", "2023", "2025"), ("test", "2025", "2027"))


def item(rows, fold, stratum):
    if (
        len(rows) != 38
        or rows[-1].time - rows[0].time != 37 * DAY
        or not all(v.volume and v.volume > 0 for v in rows)
    ):
        raise ValueError("Incomplete window")
    return {
        "day": day(rows[-1].time),
        "fold": fold,
        "stratum": stratum,
        "bars": [[v.open, v.high, v.low, v.close] for v in rows],
    }


def shuffle(data, seed):
    Random(seed).shuffle(data)
    return [x | {"id": i} for i, x in enumerate(data, 1)]


def prior():
    rows = packet() + check_packet()
    return shuffle(
        [item(r["rows"], "audit", r["source"]) | {"number": r["origin"]} for r in rows], 510
    )


def rank(rows, kind):
    # Exploratory sampling only. Rank proximity to an earlier range extreme.
    unit = max(median(c.high - c.low for c in rows[:-1]), 1e-10)
    if kind == "return":
        top = max(c.high for c in rows[:-7])
        return (
            min(max(c.close for c in rows[-7:-1]) - top, unit)
            - abs(rows[-1].low - top)
            + min(rows[-1].close - rows[-1].low, unit) / 3
        ) / unit
    up = kind == "upper"
    values = [c.high if up else -c.low for c in rows[:-1]]
    last = rows[-1].close if up else -rows[-1].close
    peak = max(values)
    second = max(p for i, p in enumerate(values) if abs(i - values.index(peak)) >= 3)
    return (min(last - peak, unit) - abs(second - peak)) / unit


def sample():
    a = archive("coinbase_SOL_USD_1d")
    seen = {r["day"] for r in prior()}
    seen.update(r["date"] for r in load_csv(LOCAL / "baseline.csv") if r["asset"] == "SOL")
    seen.update(
        r["date"]
        for r in load_csv(ROOT / "research/recognition316/reversals.csv")
        if r["label"] in ("0", "1") and r["panel"] != "T41"
    )
    rng = Random(511)
    result = []
    for fold, lo, hi in FOLDS:
        eligible = [
            i
            for i, c in enumerate(a)
            if i >= 37
            and c.time - a[i - 37].time == 37 * DAY
            and lo <= day(a[i - 37].time)
            and day(c.time) < hi
            and day(c.time) not in seen
        ]
        for kind in ("random", "upper", "lower", "return"):
            selected = (
                rng.sample(eligible, 30)
                if kind == "random"
                else sorted(eligible, key=lambda i: rank(a[i - 37 : i + 1], kind), reverse=True)[
                    :10
                ]
            )
            for i in selected:
                eligible.remove(i)
                result.append(item(a[i - 37 : i + 1], fold, kind))
    return shuffle(result, 512)


def parse(code, index):
    status, _, marks = code.partition(":")
    points = [int(x) for x in marks.split(",")] if marks else []
    if (
        status not in ("Y", "N", "?")
        or any(not 1 <= p < 38 for p in points)
        or len(set(points)) != len(points)
    ):
        raise ValueError("Invalid vote")
    if status == "Y" and len(points) < (1, 1, 2, 2, 3)[index]:
        raise ValueError("Missing reference points")
    if status == "Y" and index == 4 and max(points) < 31:
        raise ValueError("Breakout older than seven candles")
    return {"Y": 1, "N": 0, "?": -1}[status], sorted(points)


def agree(x, y):
    return x if x == y and x in (0, 1) else -1


def manifest(rows):
    return {
        "sha256": digest(rows),
        "charts": [
            {k: v for k, v in row.items() if k != "bars"} | {"hash": digest(row["bars"])}
            for row in rows
        ],
    }


def checked(name):
    data = sample() if name == "new" else prior()
    if manifest(data) != json.loads((DIR / f"{name}.json").read_bytes()):
        raise ValueError("Changed packet")
    return data


def prepare(name, data):
    folder = PRIVATE / name
    folder.mkdir(exist_ok=True, parents=True)
    DIR.mkdir(exist_ok=True, parents=True)
    file = DIR / f"{name}.json"
    content = manifest(data)
    if file.exists() and json.loads(file.read_bytes()) != content:
        raise ValueError("Frozen sample changed")
    file.write_bytes((json.dumps(content, indent=1) + "\n").encode())
    for row in data:
        bars = row["bars"]
        n = row["id"]
        (folder / f"{n:03d}.png").write_bytes(chart(bars))
        (folder / f"{n:03d}.txt").write_text(
            "\n".join(
                str(i) + " " + " ".join(f"{p / bars[0][0] * 100:.4f}" for p in v)
                for i, v in enumerate(bars, 1)
            ),
            encoding="utf8",
        )
    print(name, content["sha256"], len(data))


def start(r):
    return date.fromisoformat(r["day"]) - timedelta(days=37)


if __name__ == "__main__":
    prepare("new", sample())
    prepare("audit", prior())
