"""Panel geometri buatan. Tidak ada nilai pasar atau outcome di sini."""

import csv
import json
from itertools import product
from pathlib import Path
from time import perf_counter

import numpy as np

import geometry as g
from comparison import exhaustive, grid, scores, windows
from detector import ARMS, BASE, FORMS, Profile, setup
from market import PRIVATE

SEEDS = (314159, 271828, 161803)
POS = ("clean", "scale", "duration", "local", "noise_1", "noise_3", "noise_5")
NEG = ("inverted", "single", "missing", "hierarchy", "extra", "line")
REPORTS = Path(__file__).parent / "results"


def panel(form):
    for seed in SEEDS:
        rng = np.random.Generator(np.random.PCG64(seed))
        for kind in POS + NEG:
            for rep in range(30):
                n = [31, 41, 61][rep % 3] if kind == "duration" else 41
                knots = np.linspace(0, n - 1, 5)
                t = np.arange(n)
                pattern = np.array(BASE)
                if kind == "local":
                    knots = np.array([0, 5 if rep % 2 else 20, 25, 32, 40])
                    pattern[2] += 0.10 if rep % 3 else -0.10
                if kind == "inverted":
                    pattern = 1 - pattern
                elif kind == "single":
                    pattern = np.array([1.0, 0.5, 0, 0.5, 1.0])
                elif kind == "missing":
                    pattern = np.array([0.85, 0, 0.7, 0.8, 1.0])
                elif kind == "hierarchy":
                    pattern = np.array([0.85, 0.35, 0.7, 0.0, 1.0])
                elif kind == "line":
                    pattern = np.linspace(0.1, 0.9, 5)
                elif kind == "extra":
                    pattern = np.array([0.85, 0, 0.7, 0.2, 0.6, 0.05, 1.0])
                    knots = np.array([0, 9, 16, 20, 24, 31, 40])
                raw = np.interp(t, knots, pattern)
                if form == "M":
                    raw = 1 - raw
                if kind.startswith("noise"):
                    raw += rng.normal(0, int(kind[-1]) / 100, n)
                scale = [0.1, 1.0, 10.0][rep % 3] if kind == "scale" else 1.0
                yield seed, kind, rep, 100 + scale * raw


def metrics(y, pred):
    y = np.asarray(y, dtype=bool)
    pred = np.asarray(pred, dtype=bool)
    tp = int((pred & y).sum())
    fn = int((~pred & y).sum())
    tn = int((~pred & ~y).sum())
    fp = int((pred & ~y).sum())

    def div(x, n):
        return x / n if n else None

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": div(tp, tp + fp),
        "recall": div(tp, tp + fn),
        "f1": div(2 * tp, 2 * tp + fp + fn),
        "fpr": div(fp, fp + tn),
        "fnr": div(fn, fn + tp),
    }


def write(name, rows):
    REPORTS.mkdir(exist_ok=True)
    with (REPORTS / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def batch_synthetic(form):
    tpl = setup(form)
    profile = Profile(tpl)
    configs = {
        f"{m}-{k}{'-adaptive' if eta else ''}": Profile(tpl, m, k, eta)
        for m, k, eta in product(("ED", "PD", "VD"), (5, 7, 9), (None, 0.05))
        if eta is None or k == 9
    }
    meta = []
    values = []
    offset = 0
    end_indices = []
    lengths = []
    details = []
    components = []
    eligible_starts = []
    for seed, kind, rep, raw in panel(form):
        y = kind in POS
        meta.append(
            {"form": form, "seed": seed, "kind": kind, "rep": rep, "positive": int(y)}
        )
        n = len(raw)
        values.extend(raw)
        lengths.extend([0] * (n - 1) + [n])
        end_indices.append(offset + n - 1)
        options = [r for r in g.shortlist(tpl, raw) if (n - r["start"]) / n >= 0.5]
        eligible_starts.append({offset + r["start"] for r in options})
        row = {
            a: -1.0
            for a in ARMS[3:]
            + ["E07_raw", "E07_segment", "E07_DB5", "A1_hard", "A1_soft"]
            + list(configs)
        }
        for r in options:
            e = profile.enrich(raw, r)
            for arm, s in e["scores"].items():
                row[arm] = max(row[arm], s)
            if e["alpha"] == 1:
                row["E07_raw"] = max(row["E07_raw"], e["scores"]["E07"])
            row["E07_segment"] = max(row["E07_segment"], e["segment_score"])
            if e["s"] >= 0.85:
                row["A1_soft"] = max(row["A1_soft"], e["q"])
            checks = g.double_checks(
                g.curve(raw[r["start"] :])[:, 1], e["pip"]["indices"], form == "M"
            )
            if all(checks.values()):
                row["E07_DB5"] = max(row["E07_DB5"], e["scores"]["E07"])
                row["A1_hard"] = max(row["A1_hard"], e["q"])
            components.append([e["q"], e["p"], e["s"]])
            for name, cfg in configs.items():
                variant = cfg.enrich(raw, r)
                row[name] = max(row[name], variant["scores"]["E07"])
        row["shortlist"] = int(bool(options))
        details.append(row)
        offset += n
    raw = np.array(values)
    starts, ends, all_scores = exhaustive(raw, lengths, [tpl[0]])
    full = np.array(end_indices) - np.array(lengths)[end_indices] + 1
    bounded, _ = windows(raw, full, np.array(end_indices))
    base = scores(grid(tpl[0]), bounded)
    for i, (meta_row, last, allow, row) in enumerate(
        zip(meta, end_indices, eligible_starts, details)
    ):
        lo, hi = np.searchsorted(ends, [last, last + 1])
        candidates = all_scores[0, lo:hi]
        for j, a in enumerate(ARMS[:3]):
            row[a] = base[i, j]
            row[a + "_search"] = max(
                val
                for start, val in zip(starts[lo:hi], candidates[:, j])
                if (last - start + 1) / (last - full[i] + 1) >= 0.5
            )
            row[a + "_common"] = max(
                (
                    val
                    for start, val in zip(starts[lo:hi], candidates[:, j])
                    if start in allow
                ),
                default=-1,
            )
        meta_row.update(row)
    return meta, components


def run():
    begin = perf_counter()
    records = []
    features = []
    for form in FORMS:
        rows, components = batch_synthetic(form)
        records.extend(rows)
        features.extend(components)
    results = []
    breakdown = []
    arms = list(records[0])[5:]
    for group in (*FORMS, "all"):
        selected = [r for r in records if group == "all" or r["form"] == group]
        for a in arms:
            results.append(
                dict(
                    form=group,
                    method=a,
                    **metrics(
                        [r["positive"] for r in selected],
                        [r[a] >= 0.85 for r in selected],
                    ),
                )
            )
    for kind in POS + NEG:
        subset = [r for r in records if r["kind"] == kind]
        breakdown.append(
            dict(
                group=kind,
                positive=int(kind in POS),
                n=len(subset),
                **{a: sum(int(r[a] >= 0.85) for r in subset) for a in arms},
            )
        )
    write("synthetic.csv", results)
    write("perturbations.csv", breakdown)

    def rank(x):
        _v, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
        return (np.cumsum(cnt) - (cnt + 1) / 2)[inv]

    rho = np.corrcoef([rank(col) for col in np.array(features).T])
    PRIVATE.mkdir(parents=True, exist_ok=True)
    (PRIVATE / "synthetic.json").write_text(
        json.dumps(records, allow_nan=False), encoding="utf-8"
    )
    return {
        "seconds": perf_counter() - begin,
        "instances": len(records),
        "angles": len(features),
        "spearman_qps": rho.tolist(),
        "unique_controls": "deterministic conditions repeated",
        "seeds": SEEDS,
    }


if __name__ == "__main__":
    print(run())
