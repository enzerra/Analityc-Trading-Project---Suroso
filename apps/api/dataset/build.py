"""Reproduce the frozen V4 development set without SQL, credentials or HTTP."""

import csv
import json
from collections import Counter
from datetime import date
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from app.config import ROOT
from app.market import parse
from dataset.features import HORIZONS, examples, iso
from dataset.shapes import SEED, sketches, synthetic
from dataset.sources import (
    CACHE,
    CHART,
    DAY,
    SOL_HOURLY,
    START,
    STOP,
    SUPPORT,
    aggregate_hours,
    coinbase,
    daily,
    download,
    volume_index,
)
from review.panel import RULES, freeze, verify, windows
from review.study import CHECKSUM, pilot

PRIVATE = ROOT / ".local"
DEST = PRIVATE / "datasets" / "v4"
INPUTS = json.loads((ROOT / "research/v4/inputs.json").read_text())


def check_input(name, data):
    if not isinstance(data, bytes):
        data = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    if sha256(data).hexdigest() != INPUTS[name]:
        raise ValueError(f"Changed input {name}. Review and version before use.")


def fingerprint(folder):
    return {
        p.relative_to(folder).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*"))
        if p.is_file() and p != folder / "manifest.json"
    }


def verify_output(folder):
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if not manifest["sha256"] or fingerprint(folder) != manifest["sha256"]:
        raise ValueError("Output checksum mismatch")
    return manifest


def reference_bars():
    samples = {}
    checksums = {"T41": CHECKSUM}
    for panel, file in [("T35", "labels.json"), ("T40", "labels_2026.json")]:
        text = (ROOT / "apps/api/tests" / file).read_text(encoding="utf-8")
        check_input(file, text.encode())
        source = json.loads(text)
        checksums[panel] = source["dataset_hash"]
        for code, rule in RULES.items():
            for key, target in (("positive", 1), ("negative", 0)):
                for day in source[rule][key]:
                    event = (date.fromisoformat(day), code)
                    if event in samples:
                        raise ValueError("Duplicate reference")
                    samples[event] = target
    bars = []
    for name, start, end in (
        ("T41", START, date(2021, 12, 31)),
        ("T35", date(2022, 1, 1), date(2025, 12, 31)),
        ("T40", date(2026, 1, 1), date(2026, 11, 30)),
    ):
        files = sorted((PRIVATE / "history" / name).glob("ohlc_*.json"))
        rows = [r for file in files for r in json.loads(file.read_bytes())]
        period = parse(rows, start, end)
        verify(freeze(period), checksums[name])
        bars.extend(period)
    return bars, samples


def label_matrix(days, ai, chosen):
    values = np.full((len(days), len(RULES)), -1, dtype="i1")
    for i, day in enumerate(days):
        for j, code in enumerate(RULES):
            if ai.get(day, "?") != "?":
                values[i, j] = int(code in ai[day].split("+"))
            else:
                values[i, j] = chosen.get((day, code), -1)
    return values


def curves(values):
    grid = np.linspace(0, 16, 32)
    left = grid.astype(int)
    right = np.minimum(left + 1, 16)
    raw = values[:, left] + (values[:, right] - values[:, left]) * (grid - left)
    span = np.ptp(raw, axis=1, keepdims=True)
    return np.divide(
        raw - raw.min(axis=1, keepdims=True), span, out=np.full_like(raw, 0.5), where=span > 0
    ).astype("f4")


def write_shapes(folder, bars, samples):
    panel = windows(bars)
    days = list(panel)
    labels = label_matrix(days, pilot(), samples)
    np.savez_compressed(
        folder / "sol_patterns.npz",
        day=np.array(list(map(str, days))),
        x17=np.array(list(panel.values()), dtype="f4"),
        x32=curves(np.array(list(panel.values()))),
    )
    np.savez_compressed(
        folder / "pilot_labels.npz",
        day=np.array(list(map(str, days))),
        columns=np.array(list(RULES)),
        y=labels,
    )

    path = PRIVATE / "Batch_2634095_batch_results.csv"
    check_input("qetch", path.read_bytes())
    with path.open(encoding="utf-8", newline="") as f:
        data = sketches(list(csv.DictReader(f)))
    if len(np.unique(data["x"], axis=0)) != len(data["x"]):
        raise ValueError("Duplicate drawings")
    np.savez_compressed(folder / "qetch.npz", **data)
    x, y = synthetic()
    np.savez_compressed(folder / "synthetic_train.npz", x=x, y=y)
    return {
        "windows": len(days),
        "with_any_pilot_label": int((labels >= 0).any(axis=1).sum()),
        "pilot_positive_events": int((labels == 1).sum()),
        "pilot_negative_events": int((labels == 0).sum()),
        "unavailable_reference_events": sum(d not in panel for d, _ in samples),
        "human_sol_consensus": 0,
        "sketches": dict(Counter(data["split"].tolist())),
        "participants": len(set(data["group"])),
        "synthetic_train": dict(Counter(y.tolist())),
    }


def write_series(out, candles, step, lag):
    out.mkdir(parents=True)
    times = [iso(c.time + step) for c in candles]
    raw = {
        k: np.array([getattr(c, k) for c in candles], dtype=float)
        for k in ("open", "high", "low", "close", "volume")
    }
    np.savez_compressed(out / "candles.npz", close_at=times, **raw)
    pairs = list(examples(candles, step, lag))
    if not pairs:
        raise ValueError("No contiguous input after indicator warm-up")
    xrows, yrows = zip(*pairs, strict=True)
    x = {
        k: np.array(
            [r[k] for r in xrows], dtype=str if k in ("close_at", "regime", "block") else float
        )
        for k in xrows[0]
    }
    y = {
        k: np.array([r[k] for r in yrows], dtype=float)
        if k.startswith("return_")
        else np.array([r[k] or "" for r in yrows])
        for k in yrows[0]
    }
    indices = np.searchsorted(times, x["close_at"])
    x["curve"] = curves(np.lib.stride_tricks.sliding_window_view(raw["close"], 17)[indices - 16])
    if any(
        not np.isfinite(v).all()
        for k, v in x.items()
        if k != "volume_ratio" and v.dtype.kind == "f"
    ):
        raise ValueError("Nonfinite feature")
    np.savez_compressed(out / "X.npz", **x)
    np.savez_compressed(out / "y.npz", **y)
    return {
        "first_close": times[0],
        "last_close": times[-1],
        "candles": len(times),
        "missing_intervals": (candles[-1].time - candles[0].time) // step + 1 - len(times),
        "examples": len(xrows),
        "missing_volume_feature": int(np.isnan(x["volume_ratio"]).sum()),
        "blocks": dict(Counter(x["block"].tolist())),
        "labels": {f"{n}d": dict(Counter(y[f"status_{n}d"].tolist())) for n in HORIZONS},
    }


def assemble(folder):
    bars, samples = reference_bars()
    volume = json.loads((CACHE / CHART).read_bytes())["total_volumes"]
    check_input("total_volumes", volume)
    main = daily(bars, volume_index(volume))
    datasets = {"coingecko_SOL_USD_1d": write_series(folder / "coingecko_SOL_USD_1d", main, DAY, 2)}
    for symbol in ("SOL", *SUPPORT):
        step, start = (3600, SOL_HOURLY) if symbol == "SOL" else (DAY, START)
        records = download(None, CACHE, symbol, step, start, STOP)
        check_input(symbol, records)
        actual = coinbase(records, step)
        name = f"coinbase_{symbol}_USD_" + ("1h" if step == 3600 else "1d")
        datasets[name] = write_series(folder / name, actual, step, 0)
        datasets[name]["excluded_zero_volume"] = len(records) - len(actual)
        if symbol == "SOL":
            for size, suffix in [(4, "4h"), (24, "1d")]:
                key = f"coinbase_SOL_USD_{suffix}"
                datasets[key] = write_series(
                    folder / key, aggregate_hours(actual, size), size * step, 0
                )
    meta = {
        "version": "v4-dev-01",
        "seed": SEED,
        "inputs": INPUTS,
        "ohlc_hash": freeze(bars).checksum(),
        "series": datasets,
        "patterns": write_shapes(folder, bars, samples),
    }
    meta["sha256"] = fingerprint(folder)
    (folder / "manifest.json").write_text(
        json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline=""
    )
    return verify_output(folder)


def build(dest: Path = DEST):
    if dest.exists():
        raise FileExistsError(f"Preserve existing output: {dest}")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as staging:
        folder = Path(staging) / "complete"
        folder.mkdir()
        meta = assemble(folder)
        folder.rename(dest)
    return meta
