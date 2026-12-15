"""Replay offline pada input yang telah dilihat. Tidak membuka test pasar final."""

import json
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from time import perf_counter
from uuid import UUID

import numpy as np

from app.config import ROOT
from app.engine.evaluate import evaluate
from app.engine.matching import Signal
from app.market import MarketSeries
from dataset.sources import DAY, Candle, midnight
from recognition316.fit import load_profile
from recognition316.inputs import RULES as CATALOG
from recognition316.inputs import original, transport
from recognition316.stream import Scanner

from .detector import RULES, detect
from .study import LOCK, OUT, digest, fingerprint, ratio, read_lock, save, scores, wilson
from .synthetic import STRESS, bars, cases

MODELS = ("3.1.5", "recognition316", "HS-01")
IDS = [CATALOG.index(r) for r in RULES]
STEP = timedelta(days=1)
T35 = ROOT / "apps/api/tests/labels.json"
SNAPSHOT = ROOT / ".local/tes-asli-315/audit.json"
ARCHIVE = ROOT / ".local/datasets/holdout315/pilot/labels.npz"
MANIFEST = ROOT / "research/labels18/holdout315/manifest.json"


def run_models(x, p, other):
    candles = [Candle(midnight(b.date), b.open, b.high, b.low, b.close, None) for b in x]
    out = {m: {} for m in MODELS}
    for (k, t), signal in original(candles, DAY, IDS).items():
        out["3.1.5"][CATALOG[k], signal.confirmation_date] = tuple(
            v.date for v in signal.evidence.pivots
        )
    scanner = Scanner("hs", DAY, other, IDS)
    for v in candles:
        for e in scanner.push(v, asof=v.time + DAY):
            if e.state == "CONFIRMED":
                key = CATALOG[e.k], datetime.fromtimestamp(e.at - DAY, UTC).date()
                out["recognition316"][key] = tuple(
                    datetime.fromtimestamp(a, UTC).date() for a in e.anchors
                )
    for rule, d, anchors in detect(x, p, asof=x[-1].close_at):
        out["HS-01"][rule, d] = anchors
    return out


def row(panel, case, group, rule, day, label, runs):
    return {
        "panel": panel,
        "case": case,
        "group": group,
        "rule": rule,
        "D": str(day),
        "label": label,
        **{m: int((rule, day) in r) for m, r in runs.items()},
    }


def stress(p, other):
    for rule, kind, i, truth, y in cases(STRESS):
        x = bars(y)
        yield row(
            "stress", f"{rule}-{kind}-{i}", kind, rule, x[-1].date, truth, run_models(x, p, other)
        )


def legacy(p, other):
    if digest(ARCHIVE) != json.loads(MANIFEST.read_bytes())["sha256"]["labels.npz"]:
        raise ValueError("Panel 315 berubah")
    with np.load(ARCHIVE, allow_pickle=False) as f:
        raw = dict(f)
    if list(raw["rules"]) != list(CATALOG) or list(raw["fields"]) != [
        "open",
        "high",
        "low",
        "close",
    ]:
        raise ValueError("Urutan kolom berubah")
    for j, labels in enumerate(raw["y"]):
        if all(labels[k] == -2 for k in IDS):
            continue
        d = date.fromisoformat(str(raw["day"][j]))
        candles = [
            Candle(midnight(d) + (i - 37) * DAY, *map(float, c), None)
            for i, c in enumerate(raw["ohlc"][j])
        ]
        runs = run_models(transport(candles, DAY), p, other)
        for k in IDS:
            if labels[k] != -2:
                yield row("315", j, str(raw["group"][j]), CATALOG[k], d, int(labels[k]), runs)


def sol():
    raw = json.loads(SNAPSHOT.read_bytes())
    labels = json.loads(T35.read_bytes())
    now = datetime.now(UTC)
    series = MarketSeries(
        coverage=raw["coverage"],
        bars=raw["bars"],
        fetched_at=now,
        dataset_hash=raw["hash"],
        warnings=[],
    )
    if (
        not series.checksum() == raw["hash"] == labels["dataset_hash"]
        or series.bars[-1].close_at > now
    ):
        raise ValueError("Hash atau cutoff T35 salah")
    return series.bars, labels


def panel_sol(x, labels, p, other):
    runs = {m: {} for m in MODELS}
    for part in ([b for b in x if b.date.year < 2025], [b for b in x if b.date.year == 2025]):
        for m, r in run_models(part, p, other).items():
            runs[m].update(r)
    for rule in RULES:
        pos = set(labels[rule]["positive"])
        neg = set(labels[rule]["negative"])
        if pos & neg or not (pos | neg) <= {str(b.date) for b in x}:
            raise ValueError("Label ganda atau tanggal hilang")
        for b in x:
            key = rule, b.date
            day = str(b.date)
            if day in pos | neg or any(key in r for r in runs.values()):
                yield row(
                    "T35",
                    "SOL",
                    "selected",
                    rule,
                    b.date,
                    1 if day in pos else 0 if day in neg else -1,
                    runs,
                )


def aggregate(records, groups=False):
    data = defaultdict(list)
    for r in records:
        data[r["panel"], r["group"] if groups else "all", r["rule"]].append(r)
    for (panel, group, rule), rows in sorted(data.items()):
        for model in MODELS:
            known = [(r["label"], r[model]) for r in rows if r["label"] >= 0]
            yield dict(
                panel=panel,
                group=group,
                rule=rule,
                model=model,
                n=len(known),
                unknown_hits=sum(r[model] for r in rows if r["label"] < 0),
                **scores(known),
            )


def direction(x, signals, ledger):
    prices = {b.date: b.close for b in x}
    spans = {}
    for d in prices:
        spans[d] = spans.get(d - STEP, 0) + 1
    for model, events in signals.items():
        for rule in RULES:
            up = rule == "inverse_head_shoulders"
            side = "bullish" if up else "bearish"
            found = {d: a for (r, d), a in events.items() if r == rule}
            for h in (7, 14, 30):
                matches = []
                for d, a in sorted(found.items()):
                    sig = Signal(
                        pattern_id=UUID(int=1 + int(up)),
                        direction=side,
                        start_date=a[0],
                        confirmation_date=d,
                        confirmation_price=prices[d],
                        score=None,
                    )
                    v = evaluate(sig, prices, x[-1].date, h, 0)
                    matches.append(v)
                    ledger.append(
                        {
                            "model": model,
                            "rule": rule,
                            "anchors": " ".join(map(str, a)),
                            "D": str(d),
                            "available_at": str(d + STEP) + "T00:00:00Z",
                            "horizon": h,
                            "target": str(v.evaluation_date),
                            "outcome": v.outcome,
                            "reason": v.reason,
                            "change_pct": v.return_pct,
                        }
                    )
                count = sum(v.return_pct is not None for v in matches)
                correct = sum(v.outcome == "correct" for v in matches)
                low, high = wilson(correct, count)
                base = [
                    (prices[d + h * STEP] - prices[d]) * (1 if up else -1) > 0
                    for d in prices
                    if spans[d] >= 11 and d + h * STEP in prices
                ]
                yield {
                    "model": model,
                    "rule": rule,
                    "horizon": h,
                    "signals": len(found),
                    "correct": correct,
                    "evaluated": count,
                    "incorrect": count - correct,
                    "flat": sum(v.return_pct == 0 for v in matches),
                    "unresolved": len(found) - count,
                    "conflicts": sum(
                        (other, d) in events for d in found for other in RULES if other != rule
                    ),
                    "accuracy": ratio(correct, count),
                    "low": low,
                    "high": high,
                    "baseline_hits": sum(base),
                    "baseline_n": len(base),
                    "baseline": ratio(sum(base), len(base)),
                }


def check(x, p, runs):
    outputs = detect(x, p, asof=x[-1].close_at)
    if len(outputs) != len(runs["HS-01"]):
        raise ValueError("Sinyal ganda")
    for _, d, _ in outputs:
        cut = next(i + 1 for i, b in enumerate(x) if b.date == d)
        expect = [v for v in outputs if v[1] <= d]
        if detect(x[:cut], p, asof=x[cut - 1].close_at) != expect:
            raise ValueError("Prefix berubah")
        altered = x[:cut] + [b.model_copy(update={"close": b.close * 3}) for b in x[cut : cut + 38]]
        if [v for v in detect(altered, p, asof=altered[-1].close_at) if v[1] <= d] != expect:
            raise ValueError("Suffix mengubah sinyal")
    return len(outputs)


def main():
    p = read_lock()
    other = load_profile()
    data = list(stress(p, other))
    print("Stress", len(data), flush=True)
    data.extend(legacy(p, other))
    x, labels = sol()
    data.extend(panel_sol(x, labels, p, other))
    metrics = list(aggregate(data))
    for r in metrics:
        print(r["panel"], r["rule"], r["model"], r["tp"], r["fp"], r["fn"], r["f1"], flush=True)
    runs = run_models(x, p, other)
    ledger = []
    directions = list(direction(x, runs, ledger))
    audit = check(x, p, runs)
    timing = []
    for i in range(-2, 20):
        start = perf_counter()
        result = detect(x, p, asof=x[-1].close_at)
        elapsed = (perf_counter() - start) * 1000
        if {(r, d): a for r, d, a in result} != runs["HS-01"]:
            raise ValueError("Replay tidak konsisten")
        if i >= 0:
            timing.append({"iteration": i + 1, "ms": elapsed})
    read_lock()
    for name, rows in [
        ("metrics", metrics),
        ("breakdown", list(aggregate(data, True))),
        ("decisions", data),
        ("direction", directions),
        ("events", ledger),
        ("timing", timing),
    ]:
        save(name, rows)
    proof = {
        "profile": digest(LOCK),
        "dataset": labels["dataset_hash"],
        "t35_labels": digest(T35),
        "panel315": digest(ARCHIVE),
        "stress": fingerprint(list(cases(STRESS))),
        "prefix_checks": audit,
        "suffix_checks": audit,
        "cutoff": x[-1].close_at.isoformat(),
        "p95_ms": float(np.percentile([r["ms"] for r in timing], 95)),
        "independent_market": False,
        "outputs": {f.name: digest(f) for f in sorted(OUT.glob("*.csv"))},
    }
    (OUT / "proof.json").write_text(
        json.dumps(proof, indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
    print("Audit", audit, "p95", proof["p95_ms"], flush=True)


if __name__ == "__main__":
    main()
