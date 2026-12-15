"""Diagnosis pasca-replay. Batas recall dari ketersediaan kandidat tepat di D."""

import csv
import json
from collections import Counter

from ..hs03.compare import observations
from ..hs03.panels import base
from ..replay import sol
from ..study import digest
from .calibrate import LOCK, OUT, locked, save
from .compare import PRIMARY
from .detector import HS, RULES, select, stream


def source():
    for panel, key, _, asset, x, labels in observations():
        if panel != "dev":
            yield panel, key, asset, x, [(r, x[-1].date) for r, y in labels.items() if y == 1]
    bars, labels = sol()
    for part in ([b for b in bars if b.date.year < 2025], [b for b in bars if b.date.year == 2025]):
        yield (
            "T35",
            "SOL",
            "SOL",
            part,
            [(r, b.date) for r in RULES for b in part if str(b.date) in labels[r]["positive"]],
        )


def main():
    eng, cfg = locked()
    assets = set(json.loads(LOCK.read_bytes())["assets"])
    file = OUT / "decisions.csv"
    if (
        digest(file)
        != json.loads((OUT / "proof.json").read_bytes())["outputs"][
            file.relative_to(base.ROOT).as_posix()
        ]
    ):
        raise ValueError("Keputusan berubah")
    with file.open(encoding="utf8") as f:
        reference = {
            (v["panel"], v["case"], v["rule"], v["D"]): v
            for v in csv.DictReader(f)
            if v["panel"] in (*PRIMARY, "315", "T35") and v["label"] == "1"
        }
    result = []
    for panel, key, a, x, positive in source():
        if not positive:
            continue
        events = list(stream(x, eng, asof=x[-1].close_at))
        active = {(r, d): v for r, d, v in select(events, cfg)}
        groups = {(r, d): opts for r, d, opts in events}
        for r, d in positive:
            ref = reference.pop((panel, key, r, str(d)))
            opts = groups.get((r, d), ())
            accepted = sum(v.passes(cfg.ordinary if r == HS else cfg.inverse) for v in opts)
            if int((r, d) in active) != int(ref["HS-05"]):
                raise ValueError("Sinyal berubah")
            state = (
                "detected"
                if (r, d) in active
                else "dedup"
                if accepted
                else "gate"
                if opts
                else "absent"
            )
            result.append(
                {
                    "panel": panel,
                    "case": key,
                    "asset": a,
                    "rule": r,
                    "D": str(d),
                    "cohort": ("seen" if a in assets else "outside") if panel in PRIMARY else panel,
                    "pre_gate": len(opts),
                    "accepted": accepted,
                    "stage": state,
                    "parent": ref["split"],
                    "parent_flags": ref["parent_flags"],
                }
            )
    if reference:
        raise ValueError("Ada kasus yang belum diperiksa")
    save("coverage", result)
    print(Counter((r["cohort"], r["rule"], r["stage"]) for r in result))


if __name__ == "__main__":
    main()
