"""Two auxiliary sources. Neither supplies future SOL returns or real SOL pattern labels."""

import re
from collections import defaultdict

import numpy as np

TASKS = ("cwh", "fp", "hasb", "ihas", "rb", "sd", "sp", "sr")
SEED = 141


def sketch(text):
    coords = defaultdict(list)
    for x, y in re.findall(r"\((-?\d+),(-?\d+)\)", text):
        coords[int(x)].append(-int(y))
    if len(coords) < 2:
        raise ValueError("Missing pen movement")
    t = sorted(coords)
    values = np.interp(np.linspace(t[0], t[-1], 32), t, [np.mean(coords[i]) for i in t])
    if not np.ptp(values):
        raise ValueError("Flat sketch")
    return (values - values.min()) / np.ptp(values)


def sketches(rows):
    # One submission per participant in this pinned Qetch batch.
    people = {r["WorkerId"] for r in rows}
    if not all(people) or len(people) != len(rows):
        raise ValueError("Missing or duplicate participant")
    groups = np.random.default_rng(SEED).permutation(len(rows))
    samples = np.array([sketch(r[f"Answer.{k}-drawpts"]) for r in rows for k in TASKS])
    splits = np.where(
        groups < len(rows) * 0.7,
        "train",
        np.where(groups < int(len(rows) * 0.85), "validation", "test"),
    )
    return {
        "x": samples.astype("f4"),
        "task": np.tile(TASKS, len(rows)),
        "group": np.repeat(groups, len(TASKS)),
        "split": np.repeat(splits, len(TASKS)),
    }


def synthetic(per_class=10_000):
    """Randomize knot timing, relative depths, noise and direction. Training only."""
    rng = np.random.default_rng(SEED)
    grid = np.arange(32)
    labels = np.repeat(["DB", "DT", "HS", "IH", "no_break"], per_class)
    curves = np.empty((len(labels), 32), dtype="f4")
    for i, code in enumerate(labels):
        failed = code == "no_break"
        shape = ("DB", "DT", "HS", "IH")[i % 4] if failed else code
        # Start with an upward breakout. The two shoulders use a horizontal neckline.
        shoulder = rng.uniform(0.28, 0.53) if shape in ("IH", "HS") else 0.1
        levels = [rng.uniform(0.7, 0.94), shoulder, 1.0]
        if shape in ("IH", "HS"):
            levels.extend([0.0, 1.0])
        levels.extend([shoulder + rng.uniform(-0.08, 0.08), rng.uniform(0.63, 0.96)])
        n = len(levels) - 1
        lengths = 2 + rng.multinomial(30 - 2 * n, np.full(n, 1 / n))
        t = np.r_[0, np.cumsum(lengths)]
        v = np.interp(grid, t, levels)
        noise = rng.normal(0, rng.uniform(0.005, 0.045), 32)
        noise[t] = 0
        v[:31] = np.minimum(v[:31] + noise[:31], 1)
        v[-1] = rng.uniform(v[-2], 0.99) if failed else rng.uniform(1.01, 1.22)
        if shape in ("HS", "DT"):
            v = -v
        curves[i] = (v - v.min()) / np.ptp(v)
    order = rng.permutation(len(labels))
    return curves[order], labels[order]
