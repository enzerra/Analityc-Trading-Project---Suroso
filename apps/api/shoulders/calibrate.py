"""Kalibrasi HS-02 pada skenario sintetis tambahan, terpisah dari seluruh label pasar."""

import json
from dataclasses import asdict
from itertools import pairwise, product

import numpy as np

from .detector import RULES
from .local import Local, scan
from .study import HERE, LOCK, OUT, digest, fingerprint, read_lock, save, scores
from .synthetic import bars

DEV, EXTRA = 151216, 151231
PROFILE = OUT / "second.json"
SEAL = OUT / "second.sha256"


def additional(seed):
    rng = np.random.default_rng(seed)
    stress = seed == EXTRA
    for rule in RULES:
        for group in (
            "sloped",
            "shallow",
            "thin",
            "uneven",
            "touch",
            "small_head",
            "lopsided",
            "trend",
        ):
            for rep in range(40):
                lengths = rng.integers(2, 6 if stress else 5, 5)
                lengths[-1] = 1 if group == "thin" else 2
                tilt = rng.uniform(-0.09, 0.09)
                if group == "sloped":
                    tilt = rng.uniform(0.14, 0.32) * (-1 if rep % 2 else 1)
                left = rng.uniform(0.26, 0.59)
                right = left + rng.uniform(-0.19, 0.19)
                if group == "shallow":
                    left, right = rng.uniform(0.115, 0.19, size=2)
                    tilt = 0.0
                if group == "uneven":
                    right = left + 0.23
                    tilt = 0.12
                if group == "small_head":
                    left, right = 0.96, 0.95
                if group == "lopsided":
                    left, right = 0.22, 0.72
                # Ukur lintasan terhadap leher pada titik terakhir.
                neck = tilt * (1 + (lengths[3] + lengths[4]) / (lengths[1] + lengths[2]))
                right = max(right, neck + 0.09, tilt + 0.12)
                delta = rng.uniform(0.002, 0.047) if group == "thin" else rng.uniform(0.10, 0.32)
                end = neck - delta if group != "touch" else neck
                points = [1.4 if group == "trend" else -0.65, left, 0.0, 1.0, tilt, right, end]
                ys = []
                for i, (a, b) in enumerate(pairwise(points)):
                    t = np.arange(6 if i == 0 else lengths[i - 1]) / float(
                        6 if i == 0 else lengths[i - 1]
                    )
                    if stress:
                        t = (1 - np.cos(t * np.pi)) * 0.5
                    noise = rng.normal(0, 0.052 if stress else 0.009, len(t))
                    noise[0] = 0.0
                    ys.extend(a + t * (b - a) + noise)
                if group == "trend":
                    ys[5] = left - 0.04
                if lengths[-1] == 2:
                    ys[-1] = max(ys[-1], (tilt + neck) / 2 + 0.04)
                sign = 1 if rule == RULES[0] else -1
                src = 100 + sign * np.array([*ys, end]) * rng.uniform(0.3, 30)
                yield (
                    rule,
                    group,
                    rep,
                    int(group in ("sloped", "shallow", "thin", "uneven")),
                    src.tolist(),
                )


def signature():
    return {
        f.name: digest(f)
        for f in (
            HERE / "calibrate.py",
            HERE / "local.py",
            HERE / "second.py",
            OUT / "PROTOCOL_02.md",
            LOCK,
            OUT / "grid02.csv",
        )
    }


def locked():
    profile = read_lock()
    meta = json.loads(PROFILE.read_bytes())
    if digest(PROFILE) != SEAL.read_text().strip() or meta["source"] != signature():
        raise ValueError("Segel HS-02 tidak cocok")
    return profile, Local(**meta["config"])


def main():
    if PROFILE.exists():
        print(locked())
        return
    profile = read_lock()
    samples = list(additional(DEV))
    panel = [(rule, truth, bars(y)) for rule, _, _, truth, y in samples]
    rows = []
    grid = []
    for depth, asym, step in product((0.10, 0.15, 0.20), (0.20, 0.30), (0.10, 0.20)):
        cfg = Local(depth, asym, step)
        by = {r: [] for r in RULES}
        for rule, label, x in panel:
            signals = scan(x, profile, cfg, asof=x[-1].close_at)
            pred = any(r == rule and d == x[-1].date for r, d, _ in signals)
            by[rule].append((label, int(pred)))
        values = [scores(by[r]) for r in RULES]
        for r, m in zip(RULES, values, strict=True):
            rows.append({**asdict(cfg), "rule": r, **m})
        key = tuple(min(m[k] or 0 for m in values) for k in ("f1", "precision"))
        grid.append(((*key, depth, -asym, step), cfg))
    save("grid02", rows)
    winner = max(grid, key=lambda r: r[0])[1]
    meta = {
        "revision": "HS-02",
        "config": asdict(winner),
        "source": signature(),
        "seeds": [DEV, EXTRA],
        "validation": fingerprint(samples),
        "independent_market": False,
    }
    with PROFILE.open("x", encoding="utf8", newline="\n") as f:
        json.dump(meta, f, indent=2, sort_keys=True)
        f.write("\n")
    with SEAL.open("x", encoding="ascii", newline="\n") as f:
        f.write(digest(PROFILE) + "\n")
    print(locked())


if __name__ == "__main__":
    main()
