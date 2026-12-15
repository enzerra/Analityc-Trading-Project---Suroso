"""Replay pasangan hari dan jenis yang sama. Keluaran tanpa data harga mentah."""

from collections import defaultdict
from dataclasses import asdict, replace
from statistics import median

from ..hs03.panels import base, chart, other, questions, v2
from ..hs07.compare import index, text_pivots
from ..hs07.panel import PANEL, development, read
from ..study import scores
from .calibrate import previous
from .detector import Result, prepare, prior, scan, select
from .detector import base as hs06

MODELS = ("HS-07", "Mix", "Rank", "HS-08", "Wide")
EMPTY = Result((), (), (), (), None)


def blocks():
    cohorts = v2()
    selected = {v["case"]: v for v in read(PANEL)}
    used = set()
    for name, items in (
        ("dev", development(cohorts)),
        ("v2-test", questions(cohorts, "test")),
        ("314", questions(other(), "test")),
    ):
        for k, c, y in items:
            x = chart(c.day, c.x)
            days = {(c.asset, b.date) for b in x}
            if len(days) != 38 or days & used or (x[-1].date - x[0].date).days != 37:
                raise ValueError("Gap atau overlap")
            if not (x[-1].date < base.CUT if name == "dev" else x[0].date >= base.CUT):
                raise ValueError("Periode bercampur")
            used.update(days)
            if name == "dev":
                panel = "dev"
            elif k in selected:
                expected = {
                    "panel": name,
                    "case": k,
                    "asset": c.asset,
                    "D": str(c.day),
                    "group": c.group,
                    **y,
                }
                if selected.pop(k) != {key: str(v) for key, v in expected.items()}:
                    raise ValueError("Metadata sampel berubah")
                panel = "small"
            else:
                panel = "extra"
            yield panel, k, c.asset, c.group, x, y
    if selected:
        raise ValueError("Kasus HS-07 hilang")


def methods(engine, clock, cfg):
    return {
        "HS-07": lambda x: prior.scan(x, engine, clock, asof=x[-1].close_at),
        "HS-08": lambda x: scan(x, engine, clock, cfg, asof=x[-1].close_at),
    }


def inspect(x, engine, clock, cfg, models):
    t = x[-1].close_at
    runs = {m: index(fn(x)) for m, fn in models.items()}
    old = list(prior.evidence(x, engine, asof=t))
    reference = prior.retimed(old, clock)
    runs["Mix"] = index([(r, d, v.anchors) for r, d, v in hs06.select(reference, engine[1])])
    normal = list(prepare(x, engine, clock, asof=t))
    wide = list(prepare(x, engine, clock, asof=t, wide=True))
    results = {}
    for name, seq, setting in (
        ("Rank", normal, replace(cfg, threshold=0)),
        ("HS-08", normal, cfg),
        ("Wide", wide, cfg),
    ):
        ledger = {(r, d): v for r, d, v in select(seq, setting)}
        chosen = index([(r, d, v.chosen.anchors) for (r, d), v in ledger.items() if v.chosen])
        if name == "HS-08" and chosen != runs[name]:
            raise ValueError("Jalur audit berbeda dari detector")
        runs[name] = chosen
        results[name] = ledger
    for r, d, f in prior.retimed(old, clock):
        trial = results["HS-08"].get((r, d), EMPTY)
        gate = engine[1].ordinary if r == hs06.HS else engine[1].inverse
        allowed = {v.anchors for v in (*f.legacy, *f.additions.values()) if v.passes(gate)}
        alternative = results["Wide"].get((r, d), EMPTY)
        if (
            f.anchors() != {v.anchors for v in trial.proposals}
            or allowed != {v.anchors for v in trial.passed}
            or not allowed <= {v.anchors for v in alternative.passed}
        ):
            raise ValueError("Perbedaan timing, filter atau cakupan")
    return runs, results, {(r, d): features for r, d, _, features in old}


def reason(out):
    if out.chosen:
        return "detected"
    if not out.proposals:
        return "timing_or_form"
    if not out.passed:
        return "filter"
    return "threshold" if not out.qualified else "head_lock"


def record(meta, r, y, x, data, cfg, trace):
    runs, results, old = data
    panel, k, asset, group = meta
    d = x[-1].date
    ids = {
        "panel": panel,
        "case": k,
        "asset": asset,
        "group": group,
        "rule": r,
        "D": str(d),
        "label": y,
    }
    row = ids.copy()
    for m in MODELS:
        p = runs[m].get((r, d))
        row[m] = int(bool(p))
        row[m + "_pivots"] = text_pivots(p or ())
        if p:
            s = results[m][r, d].chosen.shape if m in results else old[r, d][p]
            row[m + "_lag"] = s.swing.lag
        else:
            row[m + "_lag"] = None
    for name, tag in (("HS-08", "main"), ("Wide", "wide")):
        out = results[name].get((r, d), EMPTY)
        row[tag + "_stage"] = reason(out)
        row[tag + "_peak"] = max((v.components.score(cfg) for v in out.passed), default=None)
        row[tag + "_score"] = out.chosen.components.score(cfg) if out.chosen else None
        for stage in ("proposals", "passed", "qualified", "available"):
            row[tag + "_" + stage] = len(getattr(out, stage))
        for v in out.proposals:
            trace.append(
                ids
                | {
                    "model": name,
                    "pivots": text_pivots(v.anchors),
                    "lag": v.shape.swing.lag,
                    "timing": v.timing,
                    "branches": " ".join(v.branches),
                    "accepted": " ".join(v.accepted),
                    **asdict(v.components),
                    "score": v.components.score(cfg),
                    "qualified": int(v in out.qualified),
                    "available": int(v in out.available),
                    "chosen": int(v == out.chosen),
                }
            )
    return row


def verify(rows):
    archive = {(v["case"], v["rule"]): v for v in read(previous.OUT / "decisions.csv")}
    seen = set()
    for v in rows:
        if v["panel"] == "extra":
            continue
        key = v["case"], v["rule"]
        if key in seen:
            raise ValueError("Keputusan ganda")
        seen.add(key)
        a = archive[key]
        if any(
            str(v[k]) != a[k]
            for k in ("panel", "asset", "group", "D", "label", "HS-07", "HS-07_pivots")
        ) or (int(v["Mix"]) != int(a["timing"]) or int(v["main_proposals"]) != int(a["n07"])):
            raise ValueError(f"Baseline berbeda {key}")
    if seen != archive.keys():
        raise ValueError("Jumlah kasus berubah")
    return len(seen)


def subsets(rows):
    groups = defaultdict(list)
    for v in rows:
        groups[v["panel"], v["rule"]].append(v)
        if v["panel"] in ("small", "extra"):
            groups["full", v["rule"]].append(v)
    for (panel, r), block in groups.items():
        yield panel, r, block, [v for v in block if int(v["label"]) >= 0]


def aggregate(rows):
    for panel, r, block, known in subsets(rows):
        for m in MODELS:
            metrics = scores([(v["label"], v[m]) for v in known])
            first = sum(v["label"] == v[m] == 1 and v[m + "_lag"] == 0 for v in known)
            yield {
                "panel": panel,
                "rule": r,
                "model": m,
                "assets": len({v["asset"] for v in block if v["asset"]}),
                "n": len(known),
                "unknown": len(block) - len(known),
                "unknown_hits": sum(v[m] for v in block if v["label"] < 0),
                "tp_first": first,
                "tp_late": metrics["tp"] - first,
                **metrics,
            }


def diagnostic(rows):
    for panel, r, _, known in subsets(rows):
        for tag, name in (("main", "HS-08"), ("wide", "Wide")):
            for stage in ("proposals", "passed", "qualified", "available"):
                values = [v for v in known if v[tag + "_" + stage]]
                pos = sum(v["label"] for v in known)
                tp = sum(v["label"] for v in values)
                yield {
                    "panel": panel,
                    "rule": r,
                    "model": name,
                    "stage": stage,
                    "positive": pos,
                    "negative": len(known) - pos,
                    "tp": tp,
                    "fp": len(values) - tp,
                    "recall": tp / pos if pos else None,
                    "unique": sum(v[tag + "_" + stage] for v in values),
                }


def discrimination(rows):
    """Perbandingan skor puncak pada grafik yang memiliki kandidat setelah filter."""
    for panel, r, _, known in subsets(rows):
        pos, neg = (
            [v["main_peak"] for v in known if v["label"] == y and v["main_peak"] is not None]
            for y in (1, 0)
        )
        pairs = len(pos) * len(neg)
        wins = sum(1 if a > b else 0.5 if a == b else 0 for a in pos for b in neg)
        yield {
            "panel": panel,
            "rule": r,
            "positive": len(pos),
            "negative": len(neg),
            "pairs": pairs,
            "wins": wins,
            "concordance": wins / pairs if pairs else None,
            "median_positive": median(pos) if pos else None,
            "median_negative": median(neg) if neg else None,
        }
