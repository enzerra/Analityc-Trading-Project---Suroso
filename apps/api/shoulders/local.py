"""HS-02. Pemeriksaan geometri per sisi dan langkah close pada D."""

from dataclasses import dataclass
from itertools import combinations, pairwise
from statistics import median

from .detector import DAY, RULES, WIDTH, detect, retrace


@dataclass(frozen=True)
class Local:
    depth: float
    asymmetry: float
    step: float


def extra(values, rule, profile, cfg, thin=True):
    y = [v if rule == RULES[0] else -v for v in values]
    d = len(y) - 1
    if d < 10 or y[-1] >= y[-2]:
        return
    peaks = [i for i in range(5, d) if y[i - 1] <= y[i] > y[i + 1]]
    for a, c, e in combinations(peaks, 3):
        if y[c] <= max(y[a], y[e]) or max(y[e + 1 :]) > y[e]:
            continue
        if max(c - a, e - c) > 4 * min(c - a, e - c) or d - e > e - c:
            continue
        b = min(range(a + 1, c), key=y.__getitem__)
        f = min(range(c + 1, e), key=y.__getitem__)
        height = y[c] - min(y[b], y[f])
        if height <= 0 or abs(y[b] - y[f]) > 0.45 * height:
            continue
        before = y[a - 5 : a]
        if y[a] <= median(before) or y[a] - min(before) < 0.35 * height:
            continue
        balance = abs(y[a] - y[e]) / height
        if balance > cfg.asymmetry or min(y[a] - y[b], y[e] - y[f]) <= 0:
            continue
        left = (y[a] - y[b]) / (y[c] - y[b])
        right = (y[e] - y[f]) / (y[c] - y[f])
        depth = min(left, right, 1 - left, 1 - right)
        if depth < cfg.depth:
            continue
        # Positif bila di bawah neckline. Bandingkan pada presisi relatif.
        gaps = [
            ((y[b] - y[i]) + (y[f] - y[b]) * (i - b) / (f - b)) / height for i in range(e, d + 1)
        ]
        if max(gaps[:-1]) > 1e-10 or gaps[-1] <= 1e-10:
            continue
        if gaps[-1] < profile.margin and (not thin or (y[-2] - y[-1]) / height < cfg.step):
            continue
        idx = (a, b, c, f, e)
        noise = max(retrace(y, i, j) for i, j in pairwise((*idx, d)))
        if noise <= profile.noise:
            yield depth - balance - noise, idx


def scan(x, profile, cfg, *, asof, thin=True):
    # detect memeriksa seluruh grid UTC dan cutoff sebelum menilai cabang lokal.
    source = detect(x, profile, asof=asof)
    regular = {(r, d): a for r, d, a in source}
    out = []
    seen = set()
    first = 0
    for i, bar in enumerate(x):
        if i and bar.date != x[i - 1].date + DAY:
            first = i
        start = max(first, i - WIDTH + 1)
        values = [b.close for b in x[start : i + 1]]
        for rule in RULES:
            anchors = regular.get((rule, bar.date))
            if anchors is None:
                best = max(extra(values, rule, profile, cfg, thin), default=None)
                if best is None:
                    continue
                anchors = tuple(x[start + j].date for j in best[1])
            key = rule, anchors[2]
            if key not in seen:
                seen.add(key)
                out.append((rule, bar.date, anchors))
    return out
