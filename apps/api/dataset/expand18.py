"""Independent sampling for the second 18-pattern pilot. Only fetch reads the network."""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import numpy as np

from dataset import labels18 as lab
from dataset.sample18 import CUT, ROOT, WIDTH, Case, eligible, sample
from dataset.sources import DAY, START, STOP, coinbase, download

INPUT = ROOT / ".local/p18-02-input"
OUT = ROOT / ".local/datasets/labels18-v2"
REF = lab.RESEARCH / "v2"
# Number for each side, in each split. Allocation is fixed before visual review.
QUOTA = (16, 20, 12, 12, 20, 16, 20, 12, 12)


def validate(asset, rows, expected):
    candles = coinbase(rows, DAY)
    if not candles or (expected and lab.digest(rows) != expected):
        raise ValueError("Changed or empty daily series " + asset)
    return (
        [datetime.fromtimestamp(b.time, UTC).date() for b in candles],
        np.array([[b.open, b.high, b.low, b.close] for b in candles], dtype=float),
    )


def extra_series(folder=INPUT, hashes=None, client=None):
    if hashes is None:
        hashes = lab.read(REF / "inputs.json")
    for asset, checksum in sorted(hashes.items()):
        rows = download(client, folder, asset, DAY, START, STOP)
        days, x = validate(asset, rows, checksum)
        yield asset, days, x


def check_disjoint(cases):
    occupied = set()
    for c in cases:
        first = c.day - timedelta(days=WIDTH - 1)
        if first < CUT <= c.day:
            raise ValueError("Window crosses the split")
        for j in range(WIDTH):
            key = c.asset, first + timedelta(days=j)
            if key in occupied:
                raise ValueError("Candle already used")
            occupied.add(key)


def join(old, new, earlier, extra):
    check_disjoint(old + new)
    y = np.concatenate([lab.decode(old, earlier, "pilot"), lab.decode(new, extra, "pilot")])
    return y, np.select([y == -2, y == -1], ["unasked", "unsure"], "pilot")


def priority(x):
    """Rank by coarse block shapes, with no production detector, future bars or prior labels."""
    scale = np.maximum((x[:, :, 1] - x[:, :, 2]).mean(axis=1), 1e-12)
    o, h, l, c = ((x - x[:, -1:, 3:4]) / scale[:, None, None]).transpose(2, 0, 1)
    last = c[:, -1]

    def hi(y, a, b):
        return y[:, a:b].max(axis=1)

    def lo(y, a, b):
        return y[:, a:b].min(axis=1)

    def margin(a):
        return np.clip(a, -3, 0.42)

    def fit(parts):
        return np.maximum.reduce(parts)

    # Fit time blocks rather than the detector's pivot sequences. Stronger prior moves
    # and balanced shoulders get priority. An analyst still decides if a pattern exists.
    doubles = []
    shoulders = []
    for step in (2, 3, 4, 5):
        j = -1 - 3 * step
        left = lo(c, j, j + step)
        right = lo(c, -1 - step, -1)
        neck = hi(c, j + step, -1 - step)
        doubles.append(
            1.8 * margin(last - neck)
            + margin(hi(c, j - 4, j) - neck)
            + margin(neck - np.maximum(left, right) - 0.68)
            - 1.8 * abs(left - right)
            + margin(neck - hi(c, -step, -1))
            + margin(c[:, -2] - right)
        )
    for step in (1, 2, 3):
        for offset in (0, 1, 2):
            k = -1 - offset
            j = k - 5 * step
            left = lo(c, j, j + step)
            a = hi(c, j + step, j + 2 * step)
            head = lo(c, j + 2 * step, j + 3 * step)
            b = hi(c, j + 3 * step, k - step)
            right = lo(c, k - step, -1)
            neck = (a + b) / 2
            shoulders.append(
                1.7 * margin(last - neck)
                + margin(hi(c, j - 4, j) - neck)
                + 1.6 * margin(np.minimum(left, right) - head - 0.45)
                + 1.7 * margin(np.minimum(a - left, b - right) - 0.4)
                - abs(a - b)
                - 1.45 * abs(left - right)
                + margin(neck - hi(c, k - step, -1))
            )
    double = fit(doubles)
    shoulder = fit(shoulders)
    floor = lo(l, -29, -5)
    bounce = (
        margin(last - floor)
        + margin(c[:, -2] - floor)
        - abs(l[:, -1] - floor) * 2
        + margin(lo(l, -5, -1) - floor)
    )
    crosses = []
    triangles = []
    for n in (18, 24, 30):
        start = -1 - n
        mid = -1 - n // 2
        a = hi(h, start, mid)
        b = hi(h, mid, -3)
        roof = (a + b) / 2
        clear = 1.7 * margin(last - roof) + margin(roof - hi(c, start, -1)) - 1.5 * abs(a - b)
        crosses.append(clear + margin(roof - lo(l, mid - 2, mid + 2) - 1))
        bottom = lo(l, start, mid)
        rise = lo(l, mid, -1)
        # The later lows should keep rising as the range narrows.
        triangles.append(
            clear
            + margin(rise - bottom - 0.6)
            + margin(lo(l, -5, -1) - rise - 0.35)
            + margin(roof - rise - 0.65)
            - abs((roof - rise) - 0.54 * (roof - bottom)) * 0.25
        )
    retests = []
    for lag in (2, 3, 4, 5, 6, 7):
        j = -1 - lag
        a = hi(h, j - 26, j - 13)
        b = hi(h, j - 13, j - 1)
        roof = (a + b) / 2
        retests.append(
            margin(c[:, j] - roof)
            + margin(roof - hi(c, j - 26, j))
            + 1.5 * margin(lo(l, j + 1, -1) - roof)
            + margin(last - roof)
            + margin(roof - lo(l, j - 15, j - 10) - 0.75)
            - 2 * abs(roof - l[:, -1])
            - 1.5 * abs(a - b)
        )
    triples = []
    for step in (4, 5, 6, 7):
        # Three comparable lows in successive blocks, two separate intervening highs.
        j = -1 - 5 * step
        a = lo(l, j, j + step)
        b = lo(l, j + 2 * step, j + 3 * step)
        d = lo(l, j + 4 * step, -2)
        p = hi(h, j + step, j + 2 * step)
        q = hi(h, j + 3 * step, j + 4 * step)
        neck = np.maximum(p, q)
        top = np.maximum.reduce([a, b, d])
        base = np.minimum.reduce([a, b, d])
        triples.append(
            1.6 * margin(last - neck)
            + margin(neck - hi(c, j, -1))
            + margin(np.minimum(p, q) - top - 1.1)
            + margin(lo(l, j + step, j + 2 * step) - base)
            + margin(lo(l, j + 3 * step, j + 4 * step) - base)
            - 1.8 * (top - base)
            - 0.6 * abs(p - q)
            - np.maximum(hi(h, j, -1) - neck, 0)
        )
    body = last - o[:, -1]
    prev = o[:, -2] - c[:, -2]
    engulf = (
        margin(prev - 0.12)
        + margin(body - prev)
        + margin(last - o[:, -2])
        + margin(c[:, -6] - o[:, -2] - 0.25)
    )
    engulf -= np.where(o[:, -1] > c[:, -2], 1, 0) + np.maximum(
        (h[:, -2] - l[:, -2]) * 0.28 - prev, 0
    )
    span = np.maximum(h[:, -1] - l[:, -1], 1e-8)
    pin = (
        (np.minimum(o[:, -1], last) - l[:, -1]) / span
        - abs(abs(body) / span - 0.16) * 1.4
        + 0.2 * margin(span - 0.9)
    )
    return np.column_stack(
        [
            double,
            shoulder,
            bounce,
            fit(crosses),
            fit(retests),
            fit(triangles),
            fit(triples),
            engulf,
            pin,
        ]
    )


def additions(old):
    return select(old, extra_series(), QUOTA, ("dev", "test"), 8, 180315)


def select(old, series, quota, splits, random_count, seed):
    """Fill the random quota first. Reusing any asset/day from either cohort is forbidden."""
    used = set()
    picked = []

    def reserve(c):
        used.update((c.asset, c.day + timedelta(days=j)) for j in range(1 - WIDTH, WIDTH))

    for c in old:
        reserve(c)
    pool = []
    scores = []
    for asset, days, x in series:
        ids = eligible(days, x)
        windows = np.lib.stride_tricks.sliding_window_view(x, WIDTH, axis=0)[
            ids - WIDTH + 1
        ].transpose(0, 2, 1)
        # Skip flat, stale candles and extreme discontinuities in a chart.
        span = windows[:, :, 1] - windows[:, :, 2]
        mask = (span.min(axis=1) > 0) & (span.max(axis=1) < 10 * np.median(span, axis=1))
        win = windows[mask]
        if len(win) == 0:
            continue
        scores.append(np.stack([priority(win), priority(-win[:, :, [0, 2, 1, 3]])], axis=2))
        pool.extend(
            Case(asset, days[i], "random", None, w) for i, w in zip(ids[mask], win, strict=True)
        )
    scores = np.round(np.concatenate(scores), 8)
    rng = np.random.default_rng(seed)
    for split in splits:
        ix = np.array([i for i, c in enumerate(pool) if c.split == split])
        random_assets = set()
        for i in rng.permutation(ix):
            c = pool[i]
            if c.asset not in random_assets and (c.asset, c.day) not in used:
                random_assets.add(c.asset)
                reserve(c)
                picked.append(c)
                if len(random_assets) == random_count:
                    break
        if len(random_assets) != random_count:
            raise ValueError("Insufficient random cases")
        for family in (1, 4, 6, 0, 5, 7, 8, 2, 3):
            ordered = [
                iter(ix[np.argsort(-scores[ix, family, s], kind="stable")]) for s in range(2)
            ]
            per_asset = Counter()
            for turn in range(quota[family]):
                for side in (turn % 2, 1 - turn % 2):
                    for i in ordered[side]:
                        c = pool[i]
                        if (c.asset, c.day) in used or per_asset[c.asset] >= 3:
                            continue
                        reserve(c)
                        per_asset[c.asset] += 1
                        picked.append(Case(c.asset, c.day, "challenge", family, c.x))
                        break
                    else:
                        raise ValueError("Insufficient disjoint cases")
    check_disjoint(old + picked)
    return sorted(picked, key=lambda c: (c.asset, c.day))


def expanded():
    old = sample()
    return old, additions(old)


def labels(old, new):
    return join(old, new, lab.read(lab.RESEARCH / "pilot.json"), lab.read(REF / "pilot.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["fetch", "export", "pilot", "merge", "verify"])
    parser.add_argument("--pair", type=Path, nargs=2, metavar=("A", "B"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.action == "fetch":
        with httpx.Client(timeout=20) as client:
            for name, days, _ in extra_series(client=client):
                print(name, len(days))
        return
    if (
        args.action == "merge"
        and not args.pair
        or args.pair
        and args.action not in ("merge", "verify")
    ):
        parser.error("Use --pair A B with merge or verify")
    old, new = expanded()
    cases = old + new
    if args.action == "export":
        dst = args.out or OUT / "review"
        lab.export(cases, dst)
        print(dst, len(cases))
        return
    if args.pair:
        y, states = lab.consensus(cases, *(lab.read(p) for p in args.pair))
        source = "consensus"
    else:
        y, states = labels(old, new)
        source = "pilot"
    folder = args.out or OUT / source
    if args.action != "verify":
        lab.save(folder, cases, y, states, source, version="labels18-02")
    meta = lab.verify(folder, cases, y, states, source, version="labels18-02")
    print(folder, {k: v for k, v in meta.items() if k not in ("rules", "sha256")})


if __name__ == "__main__":
    main()
