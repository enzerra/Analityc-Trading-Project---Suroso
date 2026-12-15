"""Panel dengan label berdasarkan konstruksi. Tidak memanggil detector."""

import itertools
from datetime import UTC, date, datetime, time, timedelta

import numpy as np

from app.market import Bar

VALIDATION = 151201
STRESS = 151209
KINDS = (
    "balanced",
    "tilt",
    "uneven",
    "noise",
    "shallow",
    "flat",
    "unequal",
    "early",
    "unbroken",
    "wrong_trend",
)


def cases(seed, count=40):
    """Pembangkit linear dan stress dengan ruas cosine dan noise berkorelasi."""
    stress = seed == STRESS
    rng = np.random.default_rng(seed)
    for sign, rule in [(1, "head_shoulders"), (-1, "inverse_head_shoulders")]:
        for k, kind in enumerate(KINDS):
            for rep in range(count):
                lengths = rng.integers(2, 6 if stress else 5, size=5)
                if kind == "uneven":
                    lengths[0:4] = (1, 2, 4, 4) if rep % 2 else (5, 4, 2, 1)
                lengths[4] = min(lengths[4], sum(lengths[2:4]))
                if kind == "early":
                    lengths[4] = 4
                t = np.r_[0, 6, 6 + np.cumsum(lengths)]
                slope = rng.uniform(-0.006, 0.006)
                if kind == "tilt":
                    slope = 0.016 if rep % 2 else -0.016
                shoulders = rng.uniform(0.31, 0.60, size=1)[0] + rng.uniform(-0.065, 0.065, size=2)
                if kind == "shallow":
                    shoulders = rng.uniform(0.18, 0.29, size=2)
                head = 1
                if kind == "flat":
                    head = min(shoulders) - 0.04
                if kind == "unequal":
                    shoulders = [0.14, 0.85]
                points = np.array(
                    [-0.45, *[shoulders[0], 0, head, 0, shoulders[1]], -rng.uniform(0.055, 0.35)]
                )
                if kind == "unbroken":
                    points[-1] = 0.06
                if kind == "wrong_trend":
                    points[0] = 1.25
                y = []
                for i, (a, b) in enumerate(itertools.pairwise(t)):
                    z = np.arange(b - a) / (b - a)
                    if stress:
                        z = (1 - np.cos(np.pi * z)) / 2
                    errors = rng.normal(0, 0.075 if kind == "noise" else 0.015, len(z))
                    if stress:
                        errors = (errors + np.roll(errors, 1)) * 0.8
                    errors[0] = 0
                    y.extend(points[i] + (points[i + 1] - points[i]) * z + errors)
                y = np.array([*y, points[-1]])
                if kind == "early":
                    y[-3:-1] = [-0.12, 0.10]
                if kind == "wrong_trend":
                    y[5] = y[6] - 0.07
                if kind != "early":
                    y[t[-2] + 1 : -1] = np.maximum(y[t[-2] + 1 : -1], 0.02)
                y += slope * (np.arange(len(y)) - t[2])
                values = 100 + sign * rng.uniform(0.5, 30) * y
                yield rule, kind, rep, int(k < 5), values.tolist()


def bars(values):
    result = []
    for i, v in enumerate(values):
        day = date(2001, 1, 1) + timedelta(days=i)
        op = values[i - 1] if i else v
        result.append(
            Bar(
                date=day,
                price=v,
                open=op,
                high=max(v, op) + 0.1,
                low=min(v, op) - 0.1,
                close=v,
                close_at=datetime.combine(day + timedelta(days=1), time.min, UTC),
            )
        )
    return result
