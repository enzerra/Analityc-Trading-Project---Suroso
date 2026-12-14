"""Independent, causal search for possible omissions on every eligible rule and day.

No detector imports, similarity scores, template coordinates, or future target labels.
Normalize the bearish case by reflecting prices so that confirmation is always up.
"""

from datetime import date
from decimal import Decimal
from itertools import combinations, pairwise
from statistics import median

FAMILIES = (
    ("double_bottom", "double_top", 8),
    ("inverse_head_shoulders", "head_shoulders", 10),
    ("support_bounce", "resistance_rejection", 30),
    ("resistance_breakout", "support_breakdown", 30),
    ("bullish_retest", "bearish_retest", 37),
    ("ascending_triangle", "descending_triangle", 30),
    ("triple_bottom", "triple_top", 30),
    ("bullish_engulfing", "bearish_engulfing", 6),
    ("bullish_pin_bar", "bearish_pin_bar", 0),
)


def falling(c, i):
    a, b, _, d, e = c[i - 5 : i]
    return a > e and 2 * a + b > d + 2 * e


STAGES = {
    "turns": "Tidak ada rangkaian pivot berselang-seling yang sesuai dalam jendela dengan riwayat cukup.",
    "head": "Tidak ada kepala yang melampaui kedua bahu.",
    "neckline": "Tidak ada penembusan pertama garis leher pada D dengan pivot terakhir yang masih utuh.",
    "symmetry": "Selisih dua ekstrem atau bahu melampaui toleransi simetri.",
    "trend": "Tren lima penutupan sebelum pola tidak memenuhi arah pembalikan.",
    "extreme": "Titik pertama Double belum mencapai ekstrem lima penutupan sebelumnya.",
    "legs": "Ada ayunan yang melewati ujung segmen atau koreksi lebih dari separuh rentangnya.",
    "candidate": "Lolos pencarian pembanding. Perlu memeriksa ukuran ayunan, skor dan sinyal yang bertumpang tindih.",
}


def clean_leg(c, start, stop, up):
    path = c[start : stop + 1]
    if not up:
        path = [-v for v in path]
    return (
        min(path) == path[0]
        and max(path) == path[-1]
        and all(2 * (max(path[:k]) - v) <= path[-1] - path[0] for k, v in enumerate(path[1:], 1))
    )


def reversal_stage(c, day, ids):
    first = ids[0]
    double = len(ids) == 3
    prices = [c[k] for k in ids]
    total = max(prices) - min(prices)
    if not total or any((c[j] > c[j - 1]) != bool(k % 2) for k, j in enumerate(ids)):
        return "turns"
    if double:
        if not max(c[ids[-1] : day]) <= prices[1] < c[day]:
            return "neckline"
    else:
        if prices[2] >= min(prices[0], prices[4]):
            return "head"
        dt = ids[3] - ids[1]
        slope = prices[3] - prices[1]
        distance = {
            j: (c[j] - prices[1]) * dt - slope * (j - ids[1]) for j in range(first, day + 1)
        }
        if not (
            all(distance[k] < 0 for k in ids[::2])
            and max(distance[k] for k in range(ids[-1], day)) <= 0 < distance[day]
        ):
            return "neckline"
    if min(c[ids[-1] : day + 1]) < prices[-1]:
        return "neckline"
    if abs(prices[-1] - prices[0]) * (4 if double else 8) > total:
        return "symmetry"
    if not falling(c, first):
        return "trend"
    if double and c[first] > min(c[first - 5 : first]):
        return "extreme"
    if not all(
        clean_leg(c, left, right, k % 2 == 0) for k, (left, right) in enumerate(pairwise(ids))
    ):
        return "legs"
    return "candidate"


def reversal_checks(c, day, length, n):
    since = max(day - length + 6, day - (15 if n == 3 else 11))
    turns = [j for j in range(since, day) if (c[j - 1] - c[j]) * (c[j + 1] - c[j]) > 0]
    for ids in combinations(turns, n):
        yield reversal_stage(c, day, ids), ids


def reversal_candidates(c, day, length):
    for method, n in enumerate((3, 5)):
        for stage, ids in reversal_checks(c, day, length, n):
            if stage == "candidate":
                yield method, list(ids)
                break


def explain_reversal(rows, rule):
    """Last check reached by any pivot combination, not an inferred human annotation."""
    sign = 1 if rule in (FAMILIES[0][0], FAMILIES[1][0]) else -1
    prices = [sign * Decimal(str(r.close)) for r in rows]
    n = 3 if rule.startswith("double") else 5
    length = 1
    for a, b in pairwise(reversed(rows)):
        if (a.date - b.date).days != 1:
            break
        length += 1
    stages = [stage for stage, _ in reversal_checks(prices, len(rows) - 1, length, n)]
    key = max(stages, key=list(STAGES).index, default="turns")
    return key, STAGES[key]


def candles(o, h, l, c, i, n):
    span = h[i] - l[i]
    body = abs(c[i] - o[i])
    if (
        0 < 3 * body <= span
        and 3 * (min(o[i], c[i]) - l[i]) >= 2 * span
        and 6 * (h[i] - max(o[i], c[i])) <= span
    ):
        yield 8, [i]
    if n < 7:
        return
    first = o[i - 1] - c[i - 1]
    if (
        10 * first > h[i - 1] - l[i - 1]
        and 3 * (c[i] - o[i]) > span
        and o[i] <= c[i - 1]
        and c[i] >= o[i - 1]
        and body > first
        and falling(c, i - 1)
    ):
        yield 7, [i - 1, i]


def turns_ohlc(h, l, i):
    peaks = []
    troughs = []
    turns = []
    for j in range(i - 28, i - 2):
        neighbours = [j - 2, j - 1, j + 1, j + 2]
        peak = h[j] > max(h[k] for k in neighbours)
        bottom = l[j] < min(l[k] for k in neighbours)
        if peak == bottom:
            continue
        (peaks if peak else troughs).append(j)
        if turns and (turns[-1] in peaks) == peak:
            if h[j] > h[turns[-1]] if peak else l[j] < l[turns[-1]]:
                turns[-1] = j
        else:
            turns.append(j)
    return peaks, troughs, turns


def search(bars):
    """Return a candidate per rule and D. Date arithmetic protects every warm-up window."""
    days = [date.fromisoformat(b["date"]).toordinal() for b in bars]
    streak = []
    for i, t in enumerate(days):
        streak.append(streak[-1] + 1 if i and t == days[i - 1] + 1 else 1)
    result = {}
    for side in (0, 1):
        sign = 1 if not side else -1
        o, h, l, c = (
            [Decimal(str(b[key])) * sign for b in bars]
            for key in ("open", "low" if side else "high", "high" if side else "low", "close")
        )
        broken = set()
        triangles = set()
        pending = []
        for i, n in enumerate(streak):
            if n == 1:
                broken.clear()
                triangles.clear()
                pending.clear()

            def save(
                method,
                ids,
                description,
                zone=None,
                breakout=None,
                *,
                side=side,
                sign=sign,
                i=i,
                n=n,
            ):
                rule = FAMILIES[method][side]
                if n <= FAMILIES[method][2] or (rule, i) in result:
                    return
                entry = {"indices": ids, "basis": description}
                if zone is not None:
                    entry["zone"] = sorted([float(sign * value) for value in zone])
                if breakout is not None:
                    entry["breakout"] = breakout
                result[rule, i] = entry

            for method, ids in candles(o, h, l, c, i, n):
                save(method, ids, "Geometri badan dan sumbu")
            if n >= 9:
                for method, ids in reversal_candidates(c, i, n):
                    save(method, ids, "Titik balik penutupan dan penembusan garis leher")
            if n <= 30:
                continue
            # Each valid breakout can have its own first test even on a day with several pairs.
            waiting = []
            # Most recent break first, then latest second and first pivot.
            for b, ids, lower, upper in sorted(
                pending, key=lambda p: (p[0], p[1][1], p[1][0]), reverse=True
            ):
                if i - b > 7:
                    continue
                if l[i] > upper:
                    waiting.append((b, ids, lower, upper))
                elif l[i] >= lower and c[i] > upper:
                    save(4, ids, "Kontak pertama pada zona yang dibekukan", (lower, upper), b)
            pending = waiting
            width = median(h[j] - l[j] for j in range(i - 14, i)) / 4
            if width <= 0:
                continue
            tops, bottoms, turns = turns_ohlc(h, l, i)
            for j in reversed(bottoms):
                low, high = l[j] - width, l[j] + width
                if low <= l[i] <= high < min(c[i], c[i - 1]) and min(c[j + 1 : i]) >= low:
                    save(2, [j], "Uji zona tanpa penutupan yang membatalkan", (low, high))
                    break
            for last, first in combinations(reversed(tops), 2):
                if (
                    (first, last) in broken
                    or last - first < 3
                    or abs(h[first] - h[last]) > 2 * width
                ):
                    continue
                mid = (h[first] + h[last]) / 2
                if max(c[first + 1 : i]) <= mid + width < c[i]:
                    broken.add((first, last))
                    save(
                        3,
                        [first, last],
                        "Penutupan pertama melewati dua pivot",
                        (mid - width, mid + width),
                    )
                    pending.append((i, [first, last], mid - width, mid + width))
            if len(turns) >= 4:
                ids = turns[-4:]
                flat_first = ids[0] in tops
                a, b = ids[::2] if flat_first else ids[1::2]
                x, y = ids[1::2] if flat_first else ids[::2]
                mid = (h[a] + h[b]) / 2
                shift = l[y] - l[x]
                if (
                    (a, b) not in triangles
                    and abs(h[a] - h[b]) <= 2 * width
                    and shift > width
                    and h[a] - l[x] > h[b] - l[y]
                    and l[y] < mid - width
                    and (mid - l[y]) * (y - x) > shift * (i - y)
                    and max(c[a + 1 : i]) <= mid + width < c[i]
                ):
                    triangles.add((a, b))
                    save(
                        5,
                        ids,
                        "Sisi datar muncul lebih dulu"
                        if flat_first
                        else "Sisi miring muncul lebih dulu",
                        (mid - width, mid + width),
                    )
            if len(turns) >= 5:
                for j in range(len(turns) - 5, -1, -1):
                    ids = turns[j : j + 5]
                    a, b, k, y, f = ids
                    if a not in bottoms:
                        continue
                    levels = [l[a], l[k], l[f]]
                    mid = median(levels)
                    high = max(h[b], h[y])
                    if (
                        max(levels) - mid <= width
                        and mid - min(levels) <= width
                        and min(h[b], h[y]) > mid + width
                        and max(c[f:i]) <= high < c[i]
                        and min(c[f + 1 : i]) >= mid - width
                    ):
                        save(
                            6,
                            ids,
                            "Tiga ekstrem sejajar dengan penembusan pertama",
                            (mid - width, mid + width),
                        )
                        break
    return result, streak
