"""Panel 0.2. Label diserahkan hanya ke evaluator setelah seluruh keputusan tersedia."""

import hashlib
from collections import defaultdict

import numpy as np

from detector import BASE, FORMS, Profile, iou, scan, setup
from streaming import match_intervals
from synthetic import POS, SEEDS, panel
from v02.selection import CHOICES, METHODS, select

SEEDS02 = {"validation": (90210,), "fresh": (90211, 90212)}
FAMILIES = (
    "clean",
    "noise",
    "warped",
    "jitter",
    "inverted",
    "hierarchy",
    "missing",
    "extra",
)


def fixtures(name):
    for form in FORMS:
        if name == "legacy":
            for seed, kind, rep, y in panel(form):
                if seed == SEEDS[0] and rep < 10:
                    yield form, seed, kind, rep, y, 0, len(y) - 1, kind in POS
            continue
        for seed in SEEDS02[name]:
            rng = np.random.default_rng(
                np.random.SeedSequence([seed, FORMS.index(form)])
            )
            for idx, kind in enumerate(FAMILIES):
                for rep in range(20):
                    n = int(rng.integers(25, 66))
                    a, b = map(int, rng.integers(6, 17, size=2))
                    shape = np.array(BASE)
                    if kind == "inverted":
                        shape = 1 - shape
                    elif kind == "hierarchy":
                        shape = np.array([0.85, 0.36, 0.7, 0.0, 1])
                    elif kind == "missing":
                        shape = np.array([0.85, 0, 0.70, 0.81, 1])
                    elif kind == "extra":
                        shape = np.array([0.85, 0, 0.71, 0.24, 0.66, 0.05, 1])
                    if kind == "jitter":
                        shape += rng.uniform(-0.07, 0.07, len(shape))
                    knots = np.linspace(0, n - 1, len(shape))
                    if kind == "warped":
                        knots[1:-1] += rng.uniform(-0.105, 0.105, len(shape) - 2) * (
                            n - 1
                        )
                    z = np.interp(np.arange(n), np.rint(knots), shape)
                    noise = {
                        "clean": 0,
                        "noise": 0.045,
                        "jitter": 0.018,
                        "warped": 0.01,
                    }.get(kind, 0.012)
                    z += rng.normal(0, noise, n)
                    before = z[0] - np.cumsum(rng.normal(0.035, 0.04, a))[::-1]
                    after = z[-1] + np.cumsum(rng.normal(-0.035, 0.04, b))
                    y = np.r_[before, z, after]
                    if form == "M":
                        y = 1 - y
                    yield (
                        form,
                        seed,
                        kind,
                        rep,
                        100 + y * rng.uniform(0.1, 5),
                        a,
                        a + n - 1,
                        idx < 4,
                    )


def grade(interval, positive, signals, log):
    start, end = interval
    preds = [(r["start"], r["d"], r["d"], r["id"]) for r in signals]
    pairs = match_intervals(preds, [(start, end, end, "label")] if positive else [])
    tp = len(pairs)
    match = next((r for r in signals if tp and r["id"] == pairs[0][0]), None)
    close = [
        r
        for r in log
        if abs(r["d"] - end) <= 2 and iou((r["start"], r["d"]), interval) >= 0.5
    ]
    cause = "matched" if tp else "negative"
    if positive and not tp:
        states = {r["status"] for r in close}
        cause = next(
            (
                x
                for x in (
                    "SUPPRESSED",
                    "WAIT_SUPPORT",
                    "WAIT_REPEAT",
                    "BELOW_THRESHOLD",
                )
                if x in states
            ),
            "NO_CANDIDATE",
        )
    too_early = any(
        r["d"] < end - 2 and iou((r["start"], r["d"]), interval) >= 0.5 for r in signals
    )
    return {
        "tp": tp,
        "fp": len(signals) - tp,
        "fn": int(positive) - tp,
        "negative": int(not positive),
        "negative_hit": int(not positive and len(signals) > 0),
        "early": int(positive and too_early),
        "cause": cause,
        "error": match["d"] - end if tp else None,
        "signal_days": "|".join(str(r["d"]) for r in signals),
    }


def measure(name, archive):
    rows = []
    hasher = hashlib.sha256()
    profiles = {f: Profile(setup(f)) for f in FORMS}
    for form, seed, kind, rep, y, a, b, positive in fixtures(name):
        identity = f"{name}-{form}-{seed}-{kind}-{rep}"
        hasher.update(f"{identity}/{a}/{b}/{positive}".encode())
        hasher.update(y.astype("<f8").tobytes())
        runs = list(range(1, len(y) + 1))
        options = scan(y, runs, profiles[form])
        evidence = {}
        for code in METHODS:
            signals, log = select(options, runs, code)
            evidence[code] = log
            rows.append(
                {
                    "panel": name,
                    "method": code,
                    "case": identity,
                    "form": form,
                    "kind": kind,
                    "rep": rep,
                    "days": len(y) - 4,
                    "start": a,
                    "end": b,
                    **grade((a, b), positive, signals, log),
                }
            )
        archive({"case": identity, "decisions": evidence})
    return rows, hasher.hexdigest()


def ratio(x, n):
    return x / n if n else None


def aggregate(rows):
    sums = {
        k: sum(r[k] for r in rows)
        for k in ("tp", "fp", "fn", "negative", "negative_hit", "early", "days")
    }
    t, p, n = sums["tp"], sums["fp"], sums["fn"]
    errors = [r["error"] for r in rows if r["tp"]]
    return {
        "cases": len(rows),
        **sums,
        "precision": ratio(t, t + p),
        "recall": ratio(t, t + n),
        "f1": ratio(2 * t, 2 * t + p + n),
        "fp_per_1000": ratio(1000 * p, sums["days"]),
        "exact": errors.count(0),
        "mae_matched": ratio(sum(map(abs, errors)), t),
        "suppressed": sum(r["cause"] == "SUPPRESSED" for r in rows),
    }


def tables(data):
    records = []
    families = []
    for method in METHODS:
        part = [r for r in data if r["method"] == method]
        desc = {"panel": part[0]["panel"], "method": method}
        forms = [aggregate([r for r in part if r["form"] == f]) for f in FORMS]
        macro = sum(x["f1"] for x in forms) / len(FORMS)
        for f, values in zip((*FORMS, "all"), [*forms, aggregate(part)]):
            records.append(
                {**desc, "form": f, **values, "macro_f1": macro if f == "all" else None}
            )
        for kind in sorted({r["kind"] for r in part}):
            families.append(
                {
                    **desc,
                    "kind": kind,
                    **aggregate([r for r in part if r["kind"] == kind]),
                }
            )
    return records, families


def choose(table):
    if not table or any(r["panel"] != "validation" for r in table):
        raise ValueError("only synthetic validation can select")
    eligible = [r for r in table if r["form"] == "all" and r["method"] in CHOICES]
    assert sorted(r["method"] for r in eligible) == sorted(CHOICES)
    return min(
        eligible,
        key=lambda r: (
            -r["macro_f1"],
            -r["recall"],
            r["fp_per_1000"],
            CHOICES.index(r["method"]),
        ),
    )["method"]


def paired(data, code):
    base = {r["case"]: r for r in data if r["method"] == "E07"}
    groups = defaultdict(list)
    for r in data:
        if r["method"] == code:
            old = base[r["case"]]
            groups[r["form"], r["kind"]].append(
                [x[k] for x in (old, r) for k in ("tp", "fp", "fn")]
            )
    gen = np.random.default_rng(314159)
    totals = np.zeros((2000, 6), dtype=int)
    for key in sorted(groups):
        batch = np.array(groups[key])
        totals += batch[gen.integers(len(batch), size=(2000, len(batch)))].sum(axis=1)

    def f1(t, p, n):
        return 2 * t / (2 * t + p + n)

    delta = 100 * (f1(*totals[:, 3:].T) - f1(*totals[:, :3].T))
    return np.percentile(delta, [2.5, 97.5]).tolist()
