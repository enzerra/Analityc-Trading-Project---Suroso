"""Replay tambahan HS-02. Tidak menulis ulang hasil HS-01."""

import csv
import json
from datetime import date
from time import perf_counter

import numpy as np

from app.config import ROOT
from dataset.sources import DAY, Candle, midnight
from recognition316.fit import load_profile
from recognition316.inputs import RULES as CATALOG
from recognition316.inputs import transport

from .calibrate import EXTRA, PROFILE, additional, locked
from .detector import RULES, detect
from .local import scan
from .replay import ARCHIVE, IDS, MANIFEST, direction, run_models, sol
from .study import OUT, digest, fingerprint, save, scores
from .synthetic import STRESS, bars, cases

VARIANTS = ("HS-01", "geometri", "HS-02")
REF = ("3.1.5", "recognition316", *VARIANTS)
CB = ROOT / ".local/zec-to-sol/coinbase"


def models(x, p, cfg):
    kw = {"asof": x[-1].close_at}
    results = [detect(x, p, **kw), scan(x, p, cfg, thin=False, **kw), scan(x, p, cfg, **kw)]
    return {
        name: {(r, d): a for r, d, a in events}
        for name, events in zip(VARIANTS, results, strict=True)
    }


def coinbase():
    meta = json.loads((CB / "metadata.json").read_bytes())
    values = {}
    for filename, h in meta["hashes"].items():
        path = CB / filename
        if digest(path) != h:
            raise ValueError("Checksum Coinbase berbeda")
        for t, low, high, op, cl, volume in json.loads(path.read_bytes()):
            if not midnight(date(2022, 1, 1)) <= t < midnight(date(2026, 1, 1)):
                continue
            if t % DAY or not 0 < low <= min(op, cl) <= max(op, cl) <= high or volume < 0:
                raise ValueError("Candle tidak valid")
            c = Candle(t, op, high, low, cl, volume)
            if values.setdefault(t, c) != c:
                raise ValueError("Candle ganda")
    if len(values) != 1461:
        raise ValueError("Periode Coinbase tidak lengkap")
    return transport([values[t] for t in sorted(values)], DAY)


def synthetic(p, cfg, old):
    other = load_profile()
    for panel, rows in [("stress", cases(STRESS)), ("extra", additional(EXTRA))]:
        for rule, group, i, y, v in rows:
            x = bars(v)
            uid = f"{rule}-{group}-{i}"
            at = x[-1].date
            runs = models(x, p, cfg)
            pred = {m: int((rule, at) in found) for m, found in runs.items()}
            if panel == "extra":
                ref = run_models(x, p, other)
                pred.update({m: int((rule, at) in ref[m]) for m in REF[:2]})
            else:
                prev = old[panel, uid, rule, str(at)]
                if pred["HS-01"] != int(prev["HS-01"]):
                    raise ValueError("HS-01")
                pred.update({m: int(prev[m]) for m in REF[:2]})
            yield {
                "panel": panel,
                "case": uid,
                "group": group,
                "rule": rule,
                "D": str(at),
                "label": y,
                **pred,
            }


def markets(p, cfg, old, x):
    if digest(ARCHIVE) != json.loads(MANIFEST.read_bytes())["sha256"]["labels.npz"]:
        raise ValueError("Panel salah")
    with np.load(ARCHIVE, allow_pickle=False) as f:
        raw = dict(f)
    for j, labels in enumerate(raw["y"]):
        if all(labels[k] == -2 for k in IDS):
            continue
        at = str(raw["day"][j])
        t = midnight(date.fromisoformat(at))
        candles = [
            Candle(t + (i - 37) * DAY, *map(float, c), None) for i, c in enumerate(raw["ohlc"][j])
        ]
        results = models(transport(candles, DAY), p, cfg)
        for k in IDS:
            if labels[k] == -2:
                continue
            rule = CATALOG[k]
            entry = old["315", str(j), rule, at]
            yield {
                **entry,
                **{
                    m: int((rule, date.fromisoformat(at)) in signals)
                    for m, signals in results.items()
                },
            }
    for part in ([b for b in x if b.date.year < 2025], [b for b in x if b.date.year == 2025]):
        results = models(part, p, cfg)
        for bar in part:
            for rule in RULES:
                key = "T35", "SOL", rule, str(bar.date)
                pred = {m: int((rule, bar.date) in hits) for m, hits in results.items()}
                if key in old:
                    yield {**old[key], **pred}
                elif any(pred.values()):
                    yield {
                        "panel": "T35",
                        "case": "SOL",
                        "group": "selected",
                        "rule": rule,
                        "D": str(bar.date),
                        "label": -1,
                        "3.1.5": 0,
                        "recognition316": 0,
                        **pred,
                    }


def report(rows):
    for panel in ("stress", "extra", "315", "T35"):
        for group in ("all", "challenge", "random") if panel == "315" else ("all",):
            for r in RULES:
                data = [
                    v
                    for v in rows
                    if v["panel"] == panel
                    and v["rule"] == r
                    and (group == "all" or v["group"] == group)
                ]
                for m in REF:
                    pairs = [(int(v["label"]), int(v[m])) for v in data if int(v["label"]) >= 0]
                    yield {
                        "panel": panel,
                        "group": group,
                        "rule": r,
                        "model": m,
                        "n": len(pairs),
                        "unknown_hits": sum(int(v[m]) for v in data if int(v["label"]) < 0),
                        **scores(pairs),
                    }


def main():
    p, cfg = locked()
    proof = json.loads((OUT / "proof.json").read_bytes())
    if digest(OUT / "decisions.csv") != proof["outputs"]["decisions.csv"]:
        raise ValueError("Label lama berubah")
    with (OUT / "decisions.csv").open(encoding="utf8") as f:
        old = {(r["panel"], r["case"], r["rule"], r["D"]): r for r in csv.DictReader(f)}
    rows = list(synthetic(p, cfg, old))
    x, labels = sol()
    if labels["dataset_hash"] != proof["dataset"]:
        raise ValueError("T35")
    rows.extend(markets(p, cfg, old, x))
    stats = list(report(rows))
    for s in stats:
        if s["group"] == "all" and s["model"] == "HS-02":
            print(s["panel"], s["rule"], s["tp"], s["fp"], s["fn"], s["f1"], flush=True)
    signals = models(x, p, cfg)
    ledger = []
    returns = list(direction(x, signals, ledger))
    cb = coinbase()
    secondary = models(cb, p, cfg)
    cross = []
    for model in VARIANTS:
        for rule in RULES:
            a, b = ({d for r, d in rx[model] if r == rule} for rx in (signals, secondary))
            cross.append(
                {
                    "model": model,
                    "rule": rule,
                    "coingecko": len(a),
                    "coinbase": len(b),
                    "both": len(a & b),
                    "union": len(a | b),
                }
            )
    checks = 0
    for series, run in [(x, signals), (cb, secondary)]:
        for d in sorted({date_ for _, date_ in run["HS-02"]}):
            i = next(i + 1 for i, v in enumerate(series) if v.date == d)
            alt = series[:i] + [
                b.model_copy(update={"close": b.close * 0.1}) for b in series[i : i + 38]
            ]
            expected = {k: v for k, v in run["HS-02"].items() if k[1] <= d}
            for data in (series[:i], alt):
                got = scan(data, p, cfg, asof=data[-1].close_at)
                if {(r, t): a for r, t, a in got if t <= d} != expected:
                    raise ValueError("Perubahan suffix/prefix")
            checks += 1
    times = []
    for i in range(-2, 20):
        start = perf_counter()
        result = scan(x, p, cfg, asof=x[-1].close_at)
        elapsed = (perf_counter() - start) * 1000
        if {(r, d): a for r, d, a in result} != signals["HS-02"]:
            raise ValueError("Replay berubah")
        if i >= 0:
            times.append({"iteration": i + 1, "ms": elapsed})
    locked()
    outputs = {}
    for name, values in [
        ("decisions02", rows),
        ("metrics02", stats),
        ("events02", ledger),
        ("direction02", returns),
        ("crosscheck", cross),
        ("timing02", times),
    ]:
        save(name, values)
        outputs[name + ".csv"] = digest(OUT / (name + ".csv"))
    result = {
        "profile": digest(PROFILE),
        "audit01": digest(OUT / "proof.json"),
        "evidence": outputs,
        "secondary": digest(CB / "metadata.json"),
        "prefix": checks,
        "suffix": checks,
        "stress": fingerprint(list(additional(EXTRA))),
        "independent_market": False,
        "p95_ms": float(np.percentile([r["ms"] for r in times], 95)),
    }
    (OUT / "proof02.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8"
    )
    print(checks, result["p95_ms"])


if __name__ == "__main__":
    main()
