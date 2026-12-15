"""Kurva, Qetch-inspired dan PIP. Tanpa akses ke target harga."""

import itertools
from dataclasses import dataclass
from math import exp, hypot, isfinite, log

import numpy as np


@dataclass(frozen=True)
class Config:
    alpha: tuple = (1.0, 0.5)
    weights: tuple = (0.60, 0.25, 0.15)
    tau: float = 0.85
    decay: float = 1.0
    sign_limit: float = 0.50
    eps_q: float = 0.01
    lmin: int = 5
    lmax: int = 180
    samples: int = 17

    def __post_init__(self):
        if (
            not self.alpha
            or not all(0 < a <= 1 for a in self.alpha)
            or not 0 <= self.tau <= 1
            or not 0 <= self.sign_limit <= 1
            or not 0 <= self.eps_q < 1
            or not isfinite(self.decay)
            or self.decay <= 0
        ):
            raise ValueError("invalid config")
        if (
            not all(type(x) is int for x in (self.lmin, self.lmax, self.samples))
            or not 3 <= self.lmin <= self.lmax
            or self.samples < 3
        ):
            raise ValueError("invalid lengths")
        if (
            len(self.weights) != 3
            or not all(isfinite(x) and x >= 0 for x in self.weights)
            or not 0 < sum(self.weights) < float("inf")
        ):
            raise ValueError("invalid weights")


DEFAULT = Config()


def curve(y, x=None, screen=False):
    p = np.asarray(y, dtype=float)
    u = np.arange(len(p), dtype=float) if x is None else np.asarray(x, dtype=float)
    if (
        p.ndim != 1
        or u.shape != p.shape
        or not np.isfinite(p).all()
        or not np.isfinite(u).all()
    ):
        raise ValueError("INVALID_SKETCH")
    if screen:
        p = -p
    if len(p):
        keep = np.r_[True, (np.diff(u) != 0) | (np.diff(p) != 0)]
        u, p = u[keep], p[keep]
    if len(p) < 3 or np.any(np.diff(u) <= 0) or np.ptp(p) == 0:
        raise ValueError("INVALID_SKETCH")
    out = np.column_stack(((u - u[0]) / (u[-1] - u[0]), (p - min(p)) / np.ptp(p)))
    if not np.isfinite(out).all():
        raise ValueError("NUMERIC_ERROR")
    return out


def ema(p, a):
    if a == 1:
        return np.asarray(p, dtype=float)
    out = np.empty(len(p))
    out[0] = p[0]
    for i in range(1, len(p)):
        out[i] = a * p[i] + (1 - a) * out[i - 1]
    return out


def turns(y):
    step = np.diff(y)
    nz = np.flatnonzero(step)
    if not nz.size:
        return ()
    changes = np.flatnonzero(np.diff(np.sign(step[nz])))
    return (0, *map(int, nz[changes + 1]), len(y) - 1)


def simplify(q, eps=0.01):
    while True:
        idx = turns(q[:, 1])
        if not idx:
            raise ValueError("flat")
        small = next(
            (
                (a, b)
                for a, b in itertools.pairwise(idx)
                if abs(q[b, 1] - q[a, 1]) < eps
            ),
            None,
        )
        if small is None:
            return q
        a, b = small
        q = np.delete(q, b if b < len(q) - 1 else a, 0)


def template(y, x=None, screen=False, cfg=DEFAULT):
    raw = curve(y, x, screen)
    q = simplify(raw, cfg.eps_q)
    return raw, q, turns(q[:, 1])


def compatible(a, b, limit):
    return len(a) == len(b) > 0 and sum(i != j for i, j in zip(a, b)) / len(a) <= limit


def section_error(residuals, height):
    return sum(abs(v) for v in residuals) / (len(residuals) * height)


def qcost(q, qi, c, ci, cfg=DEFAULT):
    """Penyebut utama height(C). Simpan juga sensitivitas height(c_i)."""
    x, y = q.T
    u, z = c.T
    if len(qi) != len(ci) or len(ci) < 2:
        return None
    signs = lambda v, t: np.sign(np.diff(v[list(t)]))
    if not compatible(signs(y, qi), signs(z, ci), cfg.sign_limit):
        return None
    height = float(np.ptp(z))
    if not height or not np.ptp(y):
        return None
    gx = float((u[-1] - u[0]) / (x[-1] - x[0]))
    gy = float(height / np.ptp(y))
    trace = []
    for a, b, l, r in zip(qi, qi[1:], ci, ci[1:]):
        h = abs(z[r] - z[l])
        if not h or y[b] == y[a] or u[r] <= u[l] or x[b] <= x[a]:
            return None
        rx = (u[r] - u[l]) / (gx * (x[b] - x[a]))
        ry = h / (gy * abs(y[b] - y[a]))
        lde = log(rx) ** 2 + log(ry) ** 2
        qy = np.interp(np.linspace(x[a], x[b], cfg.samples), x, y) - y[a]
        cy = np.interp(np.linspace(u[l], u[r], cfg.samples), u, z) - z[l]
        se = section_error(gy * ry * qy - cy, height)
        trace.append(tuple(map(float, (rx, ry, lde, se, se * height / h))))
    cost = sum(t[2] + t[3] for t in trace)
    if not isfinite(cost):
        raise ValueError("NUMERIC_ERROR")
    return {
        "cost": cost,
        "q": exp(-cost / (len(trace) * cfg.decay)),
        "q_segment": exp(-sum(t[2] + t[4] for t in trace) / (len(trace) * cfg.decay)),
        "G": [gx, gy],
        "sections": trace,
        "bounds": ci,
    }


def shortlist(tpl, prices, cfg=DEFAULT):
    """Satu prefix kontinu. Indeks relatif terhadap prices."""
    _, q, qi = tpl
    shift = max(0, len(prices) - cfg.lmax)
    raw = np.asarray(prices[shift:], dtype=float)
    if len(raw) < cfg.lmin:
        return
    for alpha in cfg.alpha:
        y = ema(raw, alpha)
        idx = turns(y)
        if len(idx) < len(qi):
            continue
        start = idx[-len(qi)]
        if len(y) - start < cfg.lmin or np.ptp(raw[start:]) == 0:
            continue
        c = np.column_stack((np.arange(len(y) - start), y[start:]))
        result = qcost(q, qi, c, tuple(i - start for i in idx[-len(qi) :]), cfg)
        if result is not None:
            yield dict(
                result,
                alpha=alpha,
                start=start + shift,
                input_start=shift if alpha != 1 else start + shift,
            )


def distance(a, p, b, metric):
    dx, dy = b[0] - a[0], b[1] - a[1]
    x, y = p[0] - a[0], p[1] - a[1]
    if not 0 < x < dx:
        raise ValueError("time order")
    if metric == "ED":
        return hypot(x, y) + hypot(b[0] - p[0], b[1] - p[1])
    if metric == "PD":
        return abs(dx * y - dy * x) / hypot(dx, dy)
    if metric == "VD":
        return abs(y - dy * x / dx)
    raise ValueError("metric")


def pips(points, metric="VD", k=5, eta=None):
    if (
        metric not in ("ED", "PD", "VD")
        or type(k) is not int
        or k < 3
        or (eta is not None and (not isfinite(eta) or eta < 0))
    ):
        raise ValueError("invalid PIP config")
    if len(points) < 3 or (eta is None and len(points) < k):
        raise ValueError("INSUFFICIENT_POINTS")
    chosen = [0, len(points) - 1]
    log_rows = []
    while True:
        candidates = []
        max_vd = 0.0
        for a, b in itertools.pairwise(chosen):
            for i in range(a + 1, b):
                args = points[a], points[i], points[b]
                d = distance(*args, metric)
                vd = d if metric == "VD" else distance(*args, "VD")
                max_vd = max(max_vd, float(vd))
                candidates.append((float(d), -i, a, b))
        if eta is None and len(chosen) == k:
            reason = "FIXED_COUNT"
        elif not candidates:
            reason = "EXHAUSTED"
        elif eta is not None and max_vd <= eta:
            reason = "RESIDUAL_OK"
        elif len(chosen) == k:
            reason = "CAP_REACHED"
        else:
            d, neg, a, b = max(candidates)
            chosen.append(-neg)
            chosen.sort()
            log_rows.append((-neg, a, b, d))
            continue
        return {
            "indices": chosen,
            "points": points[chosen].tolist(),
            "steps": log_rows,
            "reason": reason,
            "residual": max_vd,
        }


def alignment(a, b):
    """Edit distance, tie substitusi lalu hapus lalu tambah."""
    n, m = len(a), len(b)
    d = [[0.0] * m for _ in range(n)]
    prev = {}
    for i in range(1, n - 1):
        d[i][0] = i
    for j in range(1, m - 1):
        d[0][j] = j

    def cost(p, q):
        return (abs(p[0] - q[0]) + abs(p[1] - q[1])) / 2

    for i in range(1, n - 1):
        for j in range(1, m - 1):
            d[i][j], prev[i, j] = min(
                (d[i - 1][j - 1] + cost(a[i], b[j]), 0),
                (d[i - 1][j] + 1, 1),
                (d[i][j - 1] + 1, 2),
            )
    i, j = n - 2, m - 2
    score = 1 - (cost(a[0], b[0]) + d[i][j] + cost(a[-1], b[-1])) / max(n, m)
    pairs = [(n - 1, m - 1)]
    while i or j:
        step = prev[i, j] if i and j else (1 if i else 2)
        pairs.append((None if step == 2 else i, None if step == 1 else j))
        i -= step != 2
        j -= step != 1
    return score, [(0, 0), *reversed(pairs)]


def sign(v, eps=0.01):
    # Stabilkan batas simbol setelah translasi harga. Skor akhir tetap dibandingkan eksak.
    return int(v > eps + 1e-12) - int(v < -eps - 1e-12)


def features(points):
    z = [p[1] for p in points]
    dz = [b - a for a, b in itertools.pairwise(z)]
    du = [b[0] - a[0] for a, b in itertools.pairwise(points)]
    dirs = [sign(v) for v in dz]
    peaks, valleys = [], []
    last = 0
    for i, s in enumerate(dirs):
        if s:
            if s != last and last:
                (peaks if last > 0 else valleys).append(i)
            last = s

    def hierarchy(idx):
        return [sign(z[j] - z[i], 0.05) for i, j in itertools.pairwise(idx)]

    def ratios(v):
        return [abs(b / a) if a else None for a, b in itertools.pairwise(v)]

    return {
        "dirs": dirs,
        "peaks": hierarchy(peaks),
        "valleys": hierarchy(valleys),
        "trend": [sign(z[-1] - z[0])],
        "peak_indices": peaks,
        "valley_indices": valleys,
        "duration": du,
        "amplitude": dz,
        "time_ratios": ratios(du),
        "amplitude_ratios": ratios(dz),
    }


def seq_score(a, b):
    if not a and not b:
        return None
    row = list(range(len(b) + 1))
    for i, x in enumerate(a):
        old, row = row, [i + 1]
        for j, y in enumerate(b):
            row.append(min(old[j] + (x != y), old[j + 1] + 1, row[-1] + 1))
    return 1 - row[-1] / max(len(a), len(b))


def structure(a, b):
    scores = {f: seq_score(a[f], b[f]) for f in ("dirs", "peaks", "valleys", "trend")}
    active = [s for s in scores.values() if s is not None]
    return sum(active) / len(active), scores


def double_checks(raw, idx, top=False):
    if len(idx) != 5:
        return {"required_points": False}
    z = [1 - v if top else v for v in raw]
    p = [z[i] for i in idx]
    return {
        "sequence": [sign(b - a) for a, b in itertools.pairwise(p)] == [-1, 1, -1, 1],
        "level": bool(abs(p[1] - p[3]) <= 0.10),
        "bounce": bool(p[2] - max(p[1], p[3]) >= 0.20),
        "cross": bool(p[4] > p[2] and max(z[idx[3] : idx[4]]) <= p[2]),
    }
