"""Disjoint chronological windows for testing the second frozen zone hypothesis."""

import argparse
import json
from datetime import date
from hashlib import sha256
from pathlib import Path
from random import Random

from scripts.blind316 import digest

from .fit import load_csv
from .inputs import DAY, LOCAL, archive, day
from .reclaim import recovery_profile
from .zone_review import DIR, ENGINES, packet, prepare, report, reviewed

MANIFEST = "ab755126121d9b4aa321217c0d72b30add5c05af2043920777ee99b2e4735d83"
IMPLEMENTATION = "c577b476c23c21a28c89b9c7e709c3cf3276abbfd75206b5e45d19a2a0866222"


def check_packet():
    a = archive("coinbase_SOL_USD_1d")
    used = {
        date.fromisoformat(r["date"])
        for r in load_csv(LOCAL / "baseline.csv")
        if r["asset"] == "SOL"
    }
    used.update(date.fromisoformat(r["day"]) for r in packet())
    pool = [
        i
        for i, c in enumerate(a)
        if i >= 37
        and c.time - a[i - 37].time == 37 * DAY
        and day(c.time) < "2025-10-25"
        and all(abs((date.fromisoformat(day(c.time)) - d).days) >= 38 for d in used)
    ]
    pick = Random(318).sample(pool, 60)
    manifest = []
    for n, i in enumerate(pick, 1):
        bars = [[v.open, v.high, v.low, v.close] for v in a[i - 37 : i + 1]]
        manifest.append(
            {
                "day": day(a[i].time),
                "source": "check",
                "origin": sorted(pick).index(i) + 1,
                "id": n,
                "sha256": digest(bars),
            }
        )
    if (
        len(pool) != 177
        or digest(manifest) != MANIFEST
        or json.loads((DIR / "check.json").read_bytes()) != manifest
    ):
        raise ValueError("Changed check panel")
    return [r | {"rows": a[i - 37 : i + 1]} for r, i in zip(manifest, pick, strict=True)]


def evaluate(check):
    source = Path(__file__).with_name("reclaim.py").read_bytes().replace(b"\r\n", b"\n")
    if sha256(source).hexdigest() != IMPLEMENTATION:
        raise ValueError("Changed hypothesis")
    names = ("P", "Q") if check else ("M", "N")
    expected = json.loads((DIR / ("sealed-check.json" if check else "sealed.json")).read_bytes())
    for name in names:
        if sha256((DIR / f"{name}.tsv").read_bytes()).hexdigest() != expected[name]:
            raise ValueError("Changed votes")
    items = check_packet() if check else packet()
    rows = sorted(
        reviewed(items, names, recovery_profile()),
        key=lambda r: (r["source"] != "pilot", r["chart"], r["rule"]),
    )
    report(rows, names, (*ENGINES, "recovery"), "check-" if check else "retro-")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "retro", "evaluate"))
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(check_packet(), LOCAL / "reclaim")
    else:
        evaluate(args.action == "evaluate")
