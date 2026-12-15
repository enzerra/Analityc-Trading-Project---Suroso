"""Kalibrasi khusus validation buatan dan utilitas untuk audit HS-01."""

import csv
import json
import platform
import subprocess
from dataclasses import asdict
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

from app.config import ROOT

from .detector import RULES, Profile, detect
from .synthetic import STRESS, VALIDATION, bars, cases

OUT = ROOT / "research/shoulders"
HERE = Path(__file__).parent
LOCK = OUT / "profile.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def fingerprint(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def save(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ratio(n, d):
    return n / d if d else None


def wilson(n, d):
    if not d:
        return None, None
    z = 1.959963984540054
    center = (n + z * z / 2) / (d + z * z)
    width = z * ((n * (d - n) / d + z * z / 4) ** 0.5) / (d + z * z)
    return max(0.0, center - width), min(1.0, center + width)


def scores(pairs):
    tp = sum(a == b == 1 for a, b in pairs)
    fp = sum(a == 0 and b == 1 for a, b in pairs)
    fn = sum(a == 1 and b == 0 for a, b in pairs)
    tn = sum(a == b == 0 for a, b in pairs)
    p, r, f = ratio(tp, tp + fp), ratio(tp, tp + fn), ratio(2 * tp, 2 * tp + fp + fn)
    pl, ph = wilson(tp, tp + fp)
    rl, rh = wilson(tp, tp + fn)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": p,
        "recall": r,
        "f1": f,
        "p_low": pl,
        "p_high": ph,
        "r_low": rl,
        "r_high": rh,
        "meets": all(
            v is not None and v >= g for v, g in zip((p, r, f), (0.85, 0.80, 0.82), strict=True)
        ),
    }


def files():
    paths = [HERE / f for f in ("detector.py", "synthetic.py", "study.py", "replay.py")]
    paths += [
        OUT / "PROTOCOL.md",
        ROOT / "apps/api/uv.lock",
        ROOT / "research/recognition316/profile.json",
    ]
    paths += [
        HERE.parent / p
        for p in (
            "app/engine/matching.py",
            "app/engine/swings.py",
            "app/engine/rules.py",
            "app/engine/presets.py",
            "app/engine/evaluate.py",
            "recognition316/inputs.py",
            "recognition316/core.py",
            "recognition316/stream.py",
        )
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in paths}


def read_lock():
    if digest(LOCK) != (OUT / "profile.sha256").read_text().strip():
        raise ValueError("Segel parameter berubah.")
    lock = json.loads(LOCK.read_bytes())
    if lock["sources"] != files() or lock["grid"] != digest(OUT / "grid.csv"):
        raise ValueError("Sumber atau grid berubah. Buat eksperimen baru.")
    return Profile(**lock["profile"])


def tune():
    if LOCK.exists():
        print("Profil dikunci", read_lock())
        return
    samples = list(cases(VALIDATION))
    panel = [(rule, y, bars(values)) for rule, _, _, y, values in samples]
    trials = []
    grid = []
    for depth, imb, noise, margin in product(
        (0.15, 0.20, 0.25), (0.20, 0.30), (0.35, 0.50), (0.02, 0.05)
    ):
        p = Profile(depth, imb, noise, margin)
        by = {r: [] for r in RULES}
        for rule, label, x in panel:
            hits = detect(x, p, asof=x[-1].close_at)
            pred = any(r == rule and d == x[-1].date for r, d, _ in hits)
            by[rule].append((label, int(pred)))
        metrics = [scores(by[rule]) for rule in RULES]
        for rule, m in zip(RULES, metrics, strict=True):
            grid.append(dict(**asdict(p), rule=rule, **m))
        key = tuple(min(m[k] or 0 for m in metrics) for k in ("f1", "precision"))
        trials.append(((*key, depth, -imb, -noise, margin), p))
    save("grid", grid)
    winner = max(trials, key=lambda t: t[0])[1]
    meta = {
        "revision": "HS-01",
        "profile": asdict(winner),
        "sources": files(),
        "grid": digest(OUT / "grid.csv"),
        "validation": fingerprint(samples),
        "seeds": [VALIDATION, STRESS],
        "python": platform.python_version(),
        "numpy": np.__version__,
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "dirty": bool(subprocess.check_output(["git", "status", "--porcelain"])),
        "official_test_opened": False,
    }
    with LOCK.open("x", encoding="utf8", newline="\n") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
        f.write("\n")
    with (OUT / "profile.sha256").open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(LOCK) + "\n")
    print(winner)
    print([r for r in grid if all(r[k] == v for k, v in asdict(winner).items())])


if __name__ == "__main__":
    tune()
