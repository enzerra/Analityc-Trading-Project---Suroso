"""Bentuk panel berdasarkan metadata dan label saja. Profil tidak memilih contoh."""

import csv
import json
from collections import defaultdict
from pathlib import Path

from ..hs03.panels import base, chart, other, questions, v2
from ..hs06 import calibrate as parent
from ..hs06.detector import HS, IH, RULES
from ..study import digest, fingerprint

OUT = base.ROOT / "research/shoulders/hs07"
HERE = Path(__file__).parent
SEED = 707
PANEL = OUT / "panel.csv"
SOURCE = parent.OUT / "decisions.csv"
PRIOR = parent.OUT / "proof.json"


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def save(name, records):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def sample(records):
    grouped = defaultdict(dict)
    for v in records:
        if v["panel"] not in ("v2-test", "314"):
            continue
        key = v["panel"], v["case"], v["asset"], v["group"], v["D"]
        if v["rule"] in grouped[key]:
            raise ValueError("Label ganda")
        grouped[key][v["rule"]] = int(v["label"])
    labels = [
        dict(zip(("panel", "case", "asset", "group", "D"), k, strict=True))
        | {r: y[r] for r in RULES}
        for k, y in grouped.items()
        if all(y[r] >= 0 for r in RULES)
    ]
    keep = [v for v in labels if v[HS] + v[IH] > 0]
    for group, n in (("challenge", 20), ("random", 10)):
        pool = [v for v in labels if v["group"] == group and v[HS] == v[IH] == 0]
        keep.extend(sorted(pool, key=lambda v: fingerprint([SEED, v["case"]]))[:n])
    if (len(keep), sum(v[HS] for v in keep), sum(v[IH] for v in keep)) != (59, 13, 16):
        raise ValueError("Ukuran panel tidak sesuai")
    return sorted(keep, key=lambda v: v["case"])


def manifest():
    if (
        digest(SOURCE)
        != json.loads(PRIOR.read_bytes())["outputs"][SOURCE.relative_to(base.ROOT).as_posix()]
    ):
        raise ValueError("Sumber label berubah")
    result = sample(read(SOURCE))
    if PANEL.exists():
        if [{k: str(x) for k, x in v.items()} for v in result] != read(PANEL):
            raise ValueError("Panel sudah dikunci")
    else:
        save("panel", result)
    return {v["case"]: v for v in result}


def development(cohorts):
    dev = list(questions(cohorts, "dev"))
    if (
        fingerprint([(k, y) for k, _, y in dev])
        != json.loads(parent.LOCK.read_bytes())["development"]
    ):
        raise ValueError("Dev berubah")
    return dev


def blocks():
    selected = manifest()
    cohorts = v2()
    used = set()
    for section, entries in (
        ("dev", development(cohorts)),
        ("v2-test", questions(cohorts, "test")),
        ("314", questions(other(), "test")),
    ):
        for k, c, y in entries:
            if section != "dev":
                if k not in selected:
                    continue
                v = selected.pop(k)
                if v != {
                    "panel": section,
                    "case": k,
                    "asset": c.asset,
                    "D": str(c.day),
                    "group": c.group,
                    **y,
                }:
                    raise ValueError("Label atau metadata berubah")
            x = chart(c.day, c.x)
            days = {(c.asset, b.date) for b in x}
            if len(days) != 38 or days & used or (x[-1].date - x[0].date).days != 37:
                raise ValueError("Gap atau overlap")
            if not (x[-1].date < base.CUT if section == "dev" else x[0].date >= base.CUT):
                raise ValueError("Periode bercampur")
            used.update(days)
            yield ("dev" if section == "dev" else "small"), k, c.asset, c.group, x, y
    if selected:
        raise ValueError("Panel kurang lengkap")


if __name__ == "__main__":
    print(len(manifest()), digest(PANEL))
