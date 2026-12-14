"""Select questions using only Coinbase daily OHLC through D, without detector outputs."""

import itertools
import json
from dataclasses import dataclass
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / ".local/datasets/v4"
MANIFEST = ROOT / "research/v4/manifest.json"
WIDTH = 38
CUT = date(2024, 6, 1)
RULES = (
    "double_bottom",
    "double_top",
    "inverse_head_shoulders",
    "head_shoulders",
    "support_bounce",
    "resistance_rejection",
    "resistance_breakout",
    "support_breakdown",
    "bullish_retest",
    "bearish_retest",
    "ascending_triangle",
    "descending_triangle",
    "triple_bottom",
    "triple_top",
    "bullish_engulfing",
    "bearish_engulfing",
    "bullish_pin_bar",
    "bearish_pin_bar",
)


@dataclass(frozen=True)
class Case:
    asset: str
    day: date
    group: str
    family: int | None
    x: np.ndarray

    @property
    def split(self):
        return "dev" if self.day < CUT else "test"

    @property
    def ask(self):
        if self.family is None:
            return list(range(18))
        return [2 * self.family, 2 * self.family + 1]


def eligible(days, x):
    if (
        len(days) != len(x)
        or x.shape != (len(days), 4)
        or not np.all(np.isfinite(x))
        or np.min(x) <= 0
    ):
        raise ValueError("Invalid OHLC")
    o, h, l, c = x.T
    if (
        np.any(h < np.maximum(o, c))
        or np.any(l > np.minimum(o, c))
        or any(a >= b for a, b in itertools.pairwise(days))
    ):
        raise ValueError("Corrupt date or candle")
    return np.array(
        [
            i
            for i in range(WIDTH - 1, len(days))
            if (days[i] - days[i - WIDTH + 1]).days == WIDTH - 1
            and not days[i - WIDTH + 1] < CUT <= days[i]
            and np.ptp(x[i - WIDTH + 1 : i + 1]) > 0
        ],
        dtype=int,
    )


def series(folder=FOLDER):
    manifest = json.loads(MANIFEST.read_bytes())
    for name in sorted(manifest["series"]):
        if not name.startswith("coinbase_") or not name.endswith("_USD_1d"):
            continue
        key = name + "/candles.npz"
        source = folder / key
        if sha256(source.read_bytes()).hexdigest() != manifest["sha256"][key]:
            raise ValueError("Source changed " + key)
        with np.load(source, allow_pickle=False) as data:
            days = [
                date.fromisoformat(stamp[:10]) - timedelta(days=1) for stamp in data["close_at"]
            ]
            x = np.column_stack([data[k] for k in ("open", "high", "low", "close")])
        yield name.split("_")[1], days, x


def ranks(x):
    """Soft cues for oversampling only. Each rank is local to its own window."""
    o, h, l, c = x.transpose(2, 0, 1)
    scale = np.maximum((h - l).mean(axis=1), 1e-12)

    def div(y):
        return y / scale

    def peak(y, a, b):
        return np.max(y[:, a:b], axis=1)

    def floor(y, a, b):
        return np.min(y[:, a:b], axis=1)

    def close_to(a, b):
        return -np.abs(div(a - b))

    def above(a, b):
        return np.clip(div(a - b), -2, 0.35)

    def line_fit(knots, widths):
        # Compare rough silhouettes on a fixed grid, no extrema enumeration or rule thresholds.
        scores = []
        for width in widths:
            y = c[:, -width:]
            step = np.linspace(0, len(knots) - 1, width)
            shape = np.interp(step, np.arange(len(knots)), knots)
            shape = (shape - shape.mean()) / np.linalg.norm(shape - shape.mean())
            centered = y - y.mean(axis=1, keepdims=True)
            fit = np.sum(centered * shape, axis=1) / np.maximum(
                np.linalg.norm(centered, axis=1), 1e-12
            )
            scores.append(
                fit
                + 0.10 * above(c[:, -1], peak(c, -width + 2, -1))
                + 0.06 * above(c[:, -width], c[:, -width + 1])
            )
        return np.maximum.reduce(scores)

    double = line_fit([1.3, 0, 0.95, 0, 1.2], (6, 8, 9, 11, 13, 15))
    shoulders = line_fit([1.2, 0.12, 0.9, -0.9, 0.9, 0.12, 1.2], (7, 9, 11, 13, 15))
    last = c[:, -1]
    height = np.maximum(h[:, -1] - l[:, -1], 1e-12)
    finish = (last - l[:, -1]) / height
    bottom = floor(l, -29, -4)
    bounce = (
        close_to(l[:, -1], bottom) + above(last, bottom) + above(c[:, -2], bottom) + 0.5 * finish
    )
    a, b = peak(h, -29, -14), peak(h, -14, -3)
    roof = (a + b) / 2
    cross = above(last, roof) + above(roof, peak(c, -29, -1)) + close_to(a, b)
    breakout = cross + 0.3 * above(last, c[:, -2])
    lift = floor(l, -14, -3) - floor(l, -29, -14)
    triangle = cross + np.clip(div(lift), -1, 2) * 0.3 + above(roof, floor(l, -14, -3))
    retests = []
    for lag in (2, 3, 4, 5, 6):
        j = -1 - lag
        early, late = peak(h, -32, -17), peak(h, -17, j)
        z = (early + late) / 2
        retests.append(
            close_to(early, late)
            + close_to(l[:, -1], z)
            + above(last, z)
            + above(c[:, j], z)
            + above(z, peak(c, -32, j))
            + above(floor(l, j + 1, -1), z)
        )
    retest = np.maximum.reduce(retests)
    triples = []
    for j in (-32, -27, -22):
        # Similar floors in three successive blocks separated by two rallies.
        k = (abs(j) - 2) // 3
        u, v, w = floor(l, j, j + k), floor(l, j + k, j + 2 * k), floor(l, j + 2 * k, -2)
        p, q = peak(h, j + k // 2, j + k + k // 2), peak(h, j + k + k // 2, j + 2 * k + k // 2)
        ceiling = np.maximum(p, q)
        triples.append(
            close_to(u, v)
            + close_to(v, w)
            + 0.4 * close_to(p, q)
            + above(last, ceiling)
            + above(ceiling, peak(c, j, -1))
            + above(np.minimum(p, q), np.maximum.reduce([u, v, w]) + scale)
        )
    triple = np.maximum.reduce(triples)
    body = last - o[:, -1]
    prev = o[:, -2] - c[:, -2]
    engulf = (
        above(prev, 0)
        + above(body, prev)
        + above(last, o[:, -2])
        + above(c[:, -2], o[:, -1])
        + 0.5 * above(c[:, -6], o[:, -2])
        + 0.3 * div(body)
    )
    pin = (
        (np.minimum(last, o[:, -1]) - l[:, -1]) / height
        - 0.6 * (h[:, -1] - np.maximum(last, o[:, -1])) / height
        + 0.12 * np.minimum(div(height), 2)
    )
    return np.column_stack(
        [double, shoulders, bounce, breakout, retest, triangle, triple, engulf, pin]
    )


def sample(folder=FOLDER):
    """First draw random days. Then fill directed challenge quotas without sharing candles."""
    rng = np.random.default_rng(180314)
    cases = []
    for asset, days, x in series(folder):
        ids = eligible(days, x)
        windows = np.lib.stride_tricks.sliding_window_view(x, WIDTH, axis=0)[
            ids - WIDTH + 1
        ].transpose(0, 2, 1)
        rank = np.stack([ranks(windows), ranks(-windows[:, :, [0, 2, 1, 3]])], axis=2)
        for j, i in enumerate(ids):
            cases.append((Case(asset, days[i], "random", None, windows[j]), rank[j]))
    picked = []
    used = set()

    def add(case, family):
        picked.append(
            Case(case.asset, case.day, "random" if family is None else "challenge", family, case.x)
        )
        used.update((case.asset, case.day + timedelta(days=d)) for d in range(1 - WIDTH, WIDTH))

    for split in ("dev", "test"):
        pool = [(c, s) for c, s in cases if c.split == split]
        for asset in sorted({c.asset for c, _ in pool}):
            chosen = 0
            subset = [c for c, _ in pool if c.asset == asset]
            for k in rng.permutation(len(subset)):
                c = subset[k]
                if (asset, c.day) in used:
                    continue
                add(c, None)
                chosen += 1
                if chosen == (4 if asset == "SOL" else 2):
                    break
            if chosen != (4 if asset == "SOL" else 2):
                raise ValueError("Insufficient random windows")
        # Rare shapes take precedence. Alternate sides to avoid starving the mirror.
        for family in (1, 6, 5, 0, 4, 7, 8, 3, 2):
            ordered = [
                sorted(
                    pool,
                    key=lambda row, side=side, family=family: (
                        -round(float(row[1][family, side]), 9)
                    ),
                )
                for side in range(2)
            ]
            for turn in range(8):
                for side in (turn % 2, 1 - turn % 2):
                    case = next((c for c, _ in ordered[side] if (c.asset, c.day) not in used), None)
                    if case is None:
                        raise ValueError("Insufficient disjoint challenge windows")
                    add(case, family)
    return sorted(picked, key=lambda c: (c.asset, c.day))
