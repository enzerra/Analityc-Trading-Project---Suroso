"""Eksperimen L. Hitung ulang seleksi harian dari bukti TS, abaikan pemenang TS."""

import hashlib
import json
from itertools import groupby

import numpy as np

from detector import BASE, FORMS, Profile, scan, setup
from v02.freeze import OUT, PRIVATE, as_json, digest, read, write
from v02.panels import aggregate, grade, paired
from v02.selection import key, overlap, select

CUTOFF = 21
LENGTHS = (5, 7, 9, 11, 14, 16, 19, 20, 21, 22, 24, 28, 35, 42, 52, 63)
COMPARE = ("E07", "S", "TS", "L")


def by_length(ts_journal):
    """Satu blok per pemanggilan. Gap memutus kandidat dan interval di kedua sisi terpisah."""
    decisions, kept = [], []
    last = -1
    for d, group in groupby(ts_journal, key=lambda r: r["d"]):
        if d <= last:
            raise ValueError("unordered evidence")
        last = d
        entries = []
        for r in group:
            row = dict(r, suppressed_by=None, overlap=None)
            decisions.append(row)
            if r["status"] in (
                "WAIT_SUPPORT",
                "BELOW_THRESHOLD",
                "HARD_REJECT",
                "MISSING_REQUIRED_FEATURE",
            ):
                continue
            if r["status"] not in ("WAIT_REPEAT", "UNIQUE", "SUPPRESSED"):
                raise ValueError("unknown status")
            if d - r["start"] + 1 >= CUTOFF and r["previous_id"] is None:
                row["status"] = "WAIT_REPEAT"
                continue
            entries.append(row)
        for row in sorted(entries, key=lambda x: key(x, "S")):
            for prior in kept:
                iou = overlap(row, prior)
                if prior["d"] == d or iou >= 0.5:
                    row.update(
                        status="SUPPRESSED", suppressed_by=prior["id"], overlap=iou
                    )
                    break
            else:
                row["status"] = "UNIQUE"
                kept.append(row)
    return kept, decisions


def mixed():
    rng = np.random.default_rng(64018)
    for n in LENGTHS:
        for form in FORMS:
            for kind in ("height", "phase", "hierarchy", "missing"):
                for rep in range(10):
                    p = np.array(BASE)
                    if kind == "hierarchy":
                        p = np.array([0.85, 0.32, 0.7, 0.0, 1.0])
                    if kind == "missing":
                        p = np.array([0.85, 0, 0.7, 0.82, 1])
                    p += rng.uniform(-0.07, 0.07, 5)
                    knots = np.linspace(0, n - 1, 5)
                    if kind == "phase":
                        knots[1:-1] += rng.uniform(-0.09, 0.09, 3) * (n - 1)
                    knots = np.rint(knots).astype(int)
                    for j in (1, 2, 3):
                        knots[j] = max(knots[j - 1] + 1, min(n - 5 + j, knots[j]))
                    assert (np.diff(knots) > 0).all()
                    z = np.interp(np.arange(n), knots, p) + rng.normal(
                        0, rng.uniform(0.005, 0.045), n
                    )
                    a, b = map(int, rng.integers(6, 17, 2))
                    before = z[0] - np.cumsum(rng.normal(0.035, 0.04, a))[::-1]
                    after = z[-1] + np.cumsum(rng.normal(-0.035, 0.04, b))
                    y = np.r_[before, z, after]
                    if form == "M":
                        y = 1 - y
                    yield n, form, kind, rep, 100 + y, a, kind in ("height", "phase")


def reuse(name, archive):
    lookup = {
        r["case"]: r for r in read(OUT / (name + "_cases.csv")) if r["method"] == "TS"
    }
    rows = []
    with (PRIVATE / (name + ".jsonl")).open(encoding="ascii") as f:
        for text in f:
            entry = json.loads(text)
            r = lookup.pop(entry["case"])
            signals, log = by_length(entry["decisions"]["TS"])
            archive({"case": entry["case"], "L": log})
            a, b = int(r["start"]), int(r["end"])
            rows.append(
                {
                    "panel": name,
                    "method": "L",
                    "case": entry["case"],
                    "form": r["form"],
                    "kind": r["kind"],
                    "rep": int(r["rep"]),
                    "days": int(r["days"]),
                    "start": a,
                    "end": b,
                    **grade((a, b), r["negative"] == "0", signals, log),
                }
            )
    assert not lookup
    return rows


def run_adaptive():
    hasher = hashlib.sha256()
    path = PRIVATE / "adaptive.jsonl"
    profiles = {f: Profile(setup(f)) for f in FORMS}
    mixed_rows = []
    with path.open("w", encoding="ascii", newline="\n") as file:

        def archive(x):
            file.write(as_json(x) + "\n")

        past = reuse("legacy", archive) + reuse("fresh", archive)
        for n, form, kind, rep, y, a, positive in mixed():
            identity = f"mixed-{n}-{form}-{kind}-{rep}"
            hasher.update(f"{identity}/{a}/{positive}".encode())
            hasher.update(y.astype("<f8").tobytes())
            runs = list(range(1, len(y) + 1))
            candidates = scan(y, runs, profiles[form])
            evidence = {}
            for m in COMPARE:
                signals, journal = (
                    by_length(evidence["TS"])
                    if m == "L"
                    else select(candidates, runs, m)
                )
                evidence[m] = journal
                mixed_rows.append(
                    {
                        "panel": "mixed",
                        "method": m,
                        "case": identity,
                        "form": form,
                        "kind": kind,
                        "rep": rep,
                        "days": len(y) - 4,
                        "start": a,
                        "end": a + n - 1,
                        **grade((a, a + n - 1), positive, signals, journal),
                    }
                )
            archive({"case": identity, "decisions": evidence})
    summary = []
    for name in ("legacy", "fresh", "mixed"):
        for m in COMPARE if name == "mixed" else ("L",):
            data = mixed_rows if name == "mixed" else past
            part = [r for r in data if r["panel"] == name and r["method"] == m]
            for form in (*FORMS, "all"):
                summary.append(
                    {
                        "panel": name,
                        "method": m,
                        "form": form,
                        **aggregate([r for r in part if form in ("all", r["form"])]),
                    }
                )
    by_size = []
    for n in LENGTHS:
        for m in COMPARE:
            subset = [
                r
                for r in mixed_rows
                if r["method"] == m and r["end"] - r["start"] + 1 == n
            ]
            by_size.append({"length": n, "method": m, **aggregate(subset)})
    write("adaptive.csv", summary)
    write("adaptive_cases.csv", past + mixed_rows)
    write("mixed_lengths.csv", by_size)
    return {
        "labels_and_data": hasher.hexdigest(),
        "decisions": digest(path),
        "delta_L_mixed_pp": paired(mixed_rows, "L"),
    }


if __name__ == "__main__":
    from v02.freeze import frozen

    frozen()
    result = run_adaptive()
    (PRIVATE / "first-adaptive.json").write_text(as_json(result))
    print(result)
