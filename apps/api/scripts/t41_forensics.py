"""Replay SOL reversal labels offline. Only scan() determines the confusion matrix."""

import csv
import runpy
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal
from statistics import median
from uuid import UUID

import numpy as np

from app.config import ROOT
from app.engine import matching as m
from app.engine import rules, swings
from app.engine.presets import METHOD_PROFILES
from app.schemas import DAY
from app.strategy import PatternSnapshot
from dataset.build import label_matrix, reference_bars
from review.panel import RULES
from review.report import predictions
from review.study import pilot

OUTPUT = ROOT / "research/recognition316"
PROFILE = METHOD_PROFILES["3.1.5"]
THRESHOLD = 85
PERIODS = {"T35": [(2022, 2024), (2025, 2025)], "T40": [(2026, 2026)], "T41": [(2020, 2021)]}


def templates():
    """Read the immutable migration without connecting to a database."""
    groups = runpy.run_path(str(ROOT / "apps/api/alembic/versions/004_builtin.py"))["FAMILIES"]
    patterns = {}
    for i, (name, pair) in enumerate(groups, 1):
        for j, (rule, values) in enumerate(pair):
            patterns[rule] = PatternSnapshot(
                pattern_id=UUID(int=10 * i + j),
                strategy_id=UUID(int=i),
                type="builtin",
                name=name,
                direction="bearish" if j else "bullish",
                version=1,
                source_start=None,
                source_end=None,
                rule_type=rule,
                points=[{"t": t, "p": p} for t, p in enumerate(values)],
                duration_days=len(values) - 1,
                prediction={"direction": "down" if j else "up"},
            )
    return {code: patterns[rule] for code, rule in RULES.items()}


def decisions(labels, hits):
    result = {}
    for day in sorted(labels.keys() | hits):
        y = labels.get(day, -1)
        if y < 0:
            if day in hits:
                result[day] = "excluded"
        elif y:
            result[day] = "TP" if day in hits else "FN"
        else:
            result[day] = "FP" if day in hits else "TN"
    return result


@dataclass
class Check:
    rank: int
    stage: str
    detail: str
    ids: tuple = ()
    width: int = 0
    score: float | None = None


def trend(rows, first, up):
    if m.prior_trend(rows, first, up, local=True):
        return None
    if first < 5 or rows[first].date - rows[first - 5].date != 5 * DAY:
        return Check(4, "konteks", "Kurang dari 5 candle utuh sebelum pivot.")
    # Reflect bearish cases. The required incoming move is now always negative.
    c = [row.close * (1 if up else -1) for row in rows[first - 5 : first]]
    change = (c[-1] - c[0]) / abs(c[0])
    slope = sum((i - 2) * x for i, x in enumerate(c)) / (10 * abs(c[0]))
    return Check(
        4,
        "tren",
        f"OLS {slope:+.3%}/hari, neto {change:+.3%} (keduanya harus <0), impuls lokal gagal.",
    )


def shoulder_failure(points, up, rank):
    """Separate the prominence guard from the projected line, using exact decimals."""
    y = [Decimal(str(p.price)) * (1 if up else -1) for p in points]
    a, b, c, d, e = y
    height = max(y) - min(y)
    small = min(a - c, e - c, b - a, d - e)
    if 8 * small <= height:
        return Check(rank, "bahu", f"Jarak minimum bahu/kepala {small / height:.2%} ≤12,5% tinggi.")
    run = (points[3].date - points[1].date).days
    for i in (0, 2, 4):
        distance = (y[i] - b) * run - (d - b) * (points[i].date - points[1].date).days
        if distance >= 0:
            return Check(
                rank,
                "garis bahu",
                f"Pivot {points[i].date} berjarak {distance / run / height:+.2%} tinggi "
                "dari proyeksi leher (harus <0).",
            )
    raise ValueError("Unexplained distinct_turns failure")


def final_guard(rows, end, pattern, proof, strict):
    """Report normalized measures on the actual evidence, even for false alarms."""
    levels = [p.price for p in proof.pivots]
    height = max(levels) - min(levels)
    up = pattern.direction == "bullish"
    margin = (rows[end].close - proof.neckline[-1].price) * (1 if up else -1) / height
    detail = f"Selisih {abs(levels[0] - levels[-1]) / height:.2%}, tembus {margin:.2%} tinggi."
    if strict:
        anchor = end - (rows[end].date - proof.pivots[0].date).days
        if rejection := trend(rows, anchor, up):
            return rejection
        if not m.distinct_turns(rows, anchor, proof.pivots, up, require_prominence=True):
            if len(levels) == 3:
                prior = (min if up else max)(r.close for r in rows[anchor - 5 : anchor])
                return Check(
                    5,
                    "ekstrem",
                    f"Pivot pertama kurang {abs(levels[0] - prior) / height:.2%} tinggi dari ekstrem 5 hari.",
                )
            return shoulder_failure(proof.pivots, up, 5)
        history = rows[anchor:end]
        signal = m.Signal(
            pattern_id=pattern.pattern_id,
            direction=pattern.direction,
            start_date=rows[anchor].date,
            confirmation_date=rows[end].date,
            confirmation_price=rows[end].close,
            score=None,
            evidence=proof,
        )
        if not m.clear_reversal(signal, history, PROFILE):
            if len(levels) == 3:
                spread = median(b.high - b.low for b in history)
                if 5 * height < 2 * spread:
                    return Check(6, "tinggi", f"Tinggi {height / spread:.2%} median rentang <40%.")
            else:
                piv = proof.pivots
                left, right = (piv[2].date - piv[0].date).days, (piv[4].date - piv[2].date).days
                a, b, c, d, e = (v * (1 if up else -1) for v in levels)
                if 3 * min(left, right) < max(left, right) or 5 * abs(a - e) > height:
                    return Check(
                        6,
                        "proporsi",
                        f"Sisi {left}/{right} hari (maks. 3×), selisih bahu {abs(a - e) / height:.2%} (maks. 20%).",
                    )
                if 3 * min(a - c, e - c) < height:
                    return Check(
                        6,
                        "kepala",
                        f"Tonjolan kepala {min(a - c, e - c) / height:.2%} <1/3 tinggi.",
                    )
                if 4 * min(b - a, d - e) < height:
                    return Check(
                        6, "bahu", f"Kedalaman bahu {min(b - a, d - e) / height:.2%} <25% tinggi."
                    )
            if margin >= 0.05:
                raise ValueError("Unexplained final rejection")
            return Check(6, "margin", f"Penembusan {margin:.2%} <5% tinggi.")
    return Check(7, "lolos", detail)


def primary(rows, end, width, pattern, version):
    """Explain a failed confirm() using its own chosen pivots. No price export."""
    start = end + 1 - width
    c = [b.close for b in rows[start : end + 1]]
    rule = pattern.rule_type
    up = pattern.direction == "bullish"
    count = 3 if rule.startswith("double") else 5
    dc = count == 3 and version.startswith("3.")
    if dc:
        proof = rules.confirm_double(rule, c, rows[start].date, rules.V3_DOUBLE)
        step = (max(c[:-1]) - min(c[:-1])) * rules.V3_DOUBLE.reversal_fraction
        turns = list(rules.directional_changes(c, step))[-count:] if step else []
    else:
        proof = rules.confirm(rule, c, rows[start].date, adaptive=version != "1.0.0")
        turns = rules.pivots(c)[-count:]
    ids = tuple(start + t[0] for t in turns)
    if proof:
        result = final_guard(rows, end, pattern, proof, version == "3.1.5")
    elif len(ids) < count:
        result = Check(1, "pivot", f"Hanya {len(ids)}/{count} pivot.")
    elif turns[0][1] != ("trough" if up else "peak"):
        result = Check(1, "arah", "Urutan pivot dimulai dari sisi sebaliknya.")
    else:
        y = [rows[j].close * (1 if up else -1) for j in ids]
        span = max(y) - min(y)
        if version == "1.0.0":
            scale, limit, base = max(c) - min(c), 0.05, "jendela"
        else:
            scale, limit, base = span, rules.V3_DOUBLE.symmetry_fraction if dc else 0.125, "pivot"
        delta = abs(y[-1] - y[0])
        if delta > limit * scale:
            result = Check(
                2, "simetri", f"Selisih {delta / scale:.2%} rentang {base} >{limit:.2%}."
            )
        elif count == 5 and y[2] >= min(y[0], y[4]):
            result = Check(
                3, "kepala", f"Tonjolan kepala {min(y[0] - y[2], y[4] - y[2]) / span:.2%} ≤0%."
            )
        else:
            slope = 0 if count == 3 else (y[3] - y[1]) / (ids[3] - ids[1])

            def distance(j):
                return (rows[j].close * (1 if up else -1) - (y[1] + slope * (j - ids[1]))) / span

            gap = distance(end)
            earlier = next((rows[j].date for j in range(ids[-1], end) if distance(j) > 0), None)
            if gap > 0 and not earlier:
                raise ValueError("Unexplained confirmation failure")
            result = Check(
                3,
                "garis",
                f"Jarak D {gap:+.2%} tinggi. "
                + ("Belum tembus." if gap <= 0 else f"Sudah tembus pada {earlier}."),
            )
    result.width, result.ids = width, ids
    return result


def scores(pattern, vectors, trim=0):
    points = pattern.points[trim:-trim] if trim else pattern.points
    reference = m.normalize([p.t - points[0].t for p in points], [p.p for p in points])
    valid, values = m.score_batch(reference, vectors, "dtw")
    return dict(zip(valid, values, strict=True))


def full_windows(rows, ends, pattern, version):
    """Score all eligible widths in batches. Also inspect sub-threshold structures."""
    minimum = 5 if pattern.rule_type.startswith("double") else 7
    widths = (
        m.lengths(pattern.duration_days)
        if version == "1.0.0"
        else range(minimum, 2 * pattern.duration_days + 2)
    )
    by_day = defaultdict(list)
    for width in widths:
        complete = [
            j
            for j in ends
            if j + 1 >= width and rows[j].date - rows[j + 1 - width].date == (width - 1) * DAY
        ]
        if not complete:
            continue
        batch = np.array([[b.close for b in rows[j + 1 - width : j + 1]] for j in complete])
        if version != "1.0.0":
            m.limit_breakout(batch)
        found = scores(pattern, batch)
        for k, j in enumerate(complete):
            result = primary(rows, j, width, pattern, version)
            result.score = found.get(k)
            by_day[j].append(result)
    return by_day


def swing_rejection(rows, end, ids, up, prices):
    """Diagnose sequences absent from aligned_swings. Check parity before scoring."""
    if rejection := trend(rows, ids[0], up):
        return rejection
    levels = [prices[i] for i in ids]
    height = max(levels) - min(levels)
    delta = abs(levels[0] - levels[-1])
    if 4 * delta > height:
        return Check(5, "simetri", f"Selisih {delta / height:.2%} >25% tinggi.")
    exceed = levels[-1] - min(prices[ids[-1] : end])
    if exceed > 0:
        return Check(6, "rusak", f"Pivot akhir terlampaui {exceed / height:.2%} tinggi sebelum D.")
    if len(ids) == 3:
        before = prices[ids[0] - 1 : end]
        move = min(levels[1] - levels[0], levels[1] - levels[2])
        spread = max(before) - min(before)
        if 8 * move < spread:
            return Check(
                7, "pantulan", f"Pantulan {move / spread:.2%} rentang awal s.d. D−1 <12,5%."
            )
        rise, run = Decimal(0), 1
    else:
        head = min(levels[0], levels[4]) - levels[2]
        if 4 * head < height:
            return Check(7, "kepala", f"Tonjolan kepala {head / height:.2%} <25% tinggi.")
        rise, run = levels[3] - levels[1], ids[3] - ids[1]
    gaps = [(prices[k] - levels[1]) * run - rise * (k - ids[1]) for k in range(ids[-1], end + 1)]
    if gaps[-1] <= 0 or max(gaps[:-1]) > 0:
        what = "Belum tembus." if gaps[-1] <= 0 else "Sudah tembus sebelumnya."
        return Check(8, "garis", f"Jarak D {gaps[-1] / run / height:+.2%} tinggi. {what}")
    points = [
        rules.Pivot(
            date=rows[i].date, price=rows[i].close, kind="trough" if (k % 2 == 0) == up else "peak"
        )
        for k, i in enumerate(ids)
    ]
    if not m.distinct_turns(rows, ids[0], points, up, require_prominence=True):
        if len(ids) == 3:
            prior = min(prices[ids[0] - 5 : ids[0]])
            return Check(
                9,
                "ekstrem",
                f"Pivot pertama kurang {(levels[0] - prior) / height:.2%} tinggi dari ekstrem 5 hari.",
            )
        return shoulder_failure(points, up, 9)
    return None


def swing_checks(rows, ends, pattern):
    """DTW vectors come directly from production. Explain rejected sequences separately."""
    up = pattern.direction == "bullish"
    size = 3 if pattern.rule_type.startswith("double") else 5
    duration = (2 if size == 3 else 3) * pattern.duration_days
    prices = [Decimal(str(b.close)) * (1 if up else -1) for b in rows]
    skip = {b.date for j, b in enumerate(rows) if j not in ends}
    actual = list(swings.aligned_swings(rows, pattern, skip, lambda: None, refined=True))
    by_day = defaultdict(list)
    accepted = set()
    if actual:
        found = scores(pattern, np.array([x[3] for x in actual]), 2 if size == 3 else 1)
        for k, (start, end, proof, _) in enumerate(actual):
            ids = tuple(end - (rows[end].date - p.date).days for p in proof.pivots)
            accepted.add((end, ids))
            score = found.get(k)
            if score is None or score < THRESHOLD:
                result = Check(10, "DTW", "Skor ayunan <85.")
            else:
                result = final_guard(rows, end, pattern, proof, True)
                result.rank = 12 if result.stage == "lolos" else 11
            result.ids, result.width, result.score = ids, end + 1 - start, score
            by_day[end].append(result)
    for end in ends:
        first = end
        while (
            first > 0
            and end - first < duration + 5
            and rows[first].date - rows[first - 1].date == DAY
        ):
            first -= 1
        left = max(first + 5, end - duration + 1)
        turns = [
            (j, prices[j] < prices[j - 1])
            for j in range(left, end)
            if (prices[j] - prices[j - 1]) * (prices[j] - prices[j + 1]) > 0
        ]
        for ids in swings.sequences(prices, turns, size):
            result = swing_rejection(rows, end, ids, up, prices)
            if result is None:
                if (end, ids) not in accepted:
                    raise ValueError("Missed exclusion in aligned_swings")
                accepted.remove((end, ids))
            else:
                result.ids, result.width = ids, end - ids[0] + 2
                by_day[end].append(result)
        if not by_day[end]:
            available = tuple(j for j, _ in turns)
            count = len(available)
            if count < size:
                reason = f"Hanya {count}/{size} pivot."
            else:
                reason = f"{count} pivot, tanpa urutan bergantian yang lolos syarat segmen."
            by_day[end].append(Check(1, "urutan", reason, available))
    if accepted:
        raise ValueError("Unexpected accepted swings")
    return by_day


def passed(check):
    return check.score is not None and check.score >= THRESHOLD


def best(items):
    return max(items, key=lambda c: (c.rank, c.score or 0, c.width))


def dates(rows, check):
    return " ".join(str(rows[i].date) for i in check.ids)


def analyze(rows, pattern, version, labels, reference=None):
    """Reconcile all positive and disputed decisions with actual production hits."""
    hits, _ = m.scan(
        rows,
        pattern,
        THRESHOLD,
        "dtw",
        legacy=version == "1.0.0",
        double_rules=rules.V3_DOUBLE if version.startswith("3.") else None,
        preset=METHOD_PROFILES.get(version),
    )
    actual = {h.confirmation_date: h for h in hits}
    if len(actual) != len(hits) or (reference is not None and actual.keys() != reference):
        raise ValueError("Frozen events differ")
    outcomes = decisions(labels, actual.keys())
    ends = [j for j, b in enumerate(rows) if outcomes.get(b.date) in ("TP", "FP", "FN")]
    if len(ends) != sum(s in ("TP", "FP", "FN") for s in outcomes.values()):
        raise ValueError("Missing labeled day")
    windows = full_windows(rows, ends, pattern, version)
    extras = {}
    if version == "3.1.5":
        pending = {j for j in ends if not any(passed(x) and x.stage == "lolos" for x in windows[j])}
        extras = swing_checks(rows, pending, pattern)
    cases = []
    for j in ends:
        day = rows[j].date
        group = windows[j]
        high = [x for x in group if passed(x)]
        passing = [x for x in high if x.stage == "lolos"]
        paths = extras.get(j, [])
        wins = passing + [x for x in paths if x.stage == "lolos"]
        candidate = best(wins) if wins else None
        chosen = best(high or group)
        swing = best(paths) if paths else None
        if candidate:
            if passing:
                chosen = candidate
            else:
                swing = candidate
            hit = actual.get(day)
            if hit:
                if (
                    hit.start_date != rows[j + 1 - candidate.width].date
                    or abs(candidate.score - hit.score) > 1e-9
                    or dates(rows, candidate) != " ".join(str(p.date) for p in hit.evidence.pivots)
                ):
                    raise ValueError(f"Wrong winning window {day}")
            else:
                # The best same-day match may have lost to a previously accepted signal.
                prior = next(
                    (
                        h
                        for h in hits
                        if 0 < (day - h.confirmation_date).days <= 3
                        and m.overlap_at_least_half(
                            h,
                            h.model_copy(
                                update={
                                    "confirmation_date": day,
                                    "start_date": rows[j + 1 - candidate.width].date,
                                }
                            ),
                        )
                    ),
                    None,
                )
                if not prior:
                    raise ValueError(f"Unexplained suppression {day}")
                candidate.stage, candidate.detail = (
                    "duplikat",
                    f"IoU ≥50% dengan {prior.confirmation_date}.",
                )
        elif day in actual:
            raise ValueError(f"No explaining candidate {day}")
        cases.append(
            {
                "date": day,
                "status": outcomes[day],
                "windows": len(group),
                "above85": len(high),
                "structural": sum(x.stage == "lolos" for x in group),
                "max_score": round(max((x.score or 0 for x in group), default=0), 5),
                "width": chosen.width,
                "score": round(chosen.score, 5) if chosen.score is not None else "",
                "stage": chosen.stage if high else "DTW",
                "detail": chosen.detail
                if high
                else "Semua skor <85. Uji struktur terpisah. " + chosen.detail,
                "pivots": dates(rows, chosen),
                "swing_paths": len(paths) if swing and swing.stage != "urutan" else 0,
                "swing_stage": swing.stage if swing else "",
                "swing_detail": swing.detail if swing else "",
                "swing_score": round(swing.score, 5) if swing and swing.score is not None else "",
                "swing_pivots": dates(rows, swing) if swing else "",
                "reasons": " ".join(
                    f"{s}={k}"
                    for s, k in sorted(
                        Counter(x.stage if passed(x) else "DTW" for x in group).items()
                    )
                ),
                "swing_reasons": " ".join(
                    f"{s}={k}" for s, k in sorted(Counter(x.stage for x in paths).items())
                ),
            }
        )
    return cases, Counter(outcomes.values())


def replay():
    rows, selected = reference_bars()
    labels = label_matrix([b.date for b in rows], pilot(), selected)
    frozen = predictions()
    cases, totals = [], []
    patterns = templates()
    for name, periods in PERIODS.items():
        versions = [*frozen, "3.1.5"] if name == "T41" else ["3.1.5"]
        for version in versions:
            all_counts = Counter()
            for k, code in enumerate([*RULES, "all"]):
                meta = {"panel": name, "version": version, "code": code}
                if code == "all":
                    counts = all_counts
                else:
                    counts = Counter()
                    for lo, hi in periods:
                        indexes = [i for i, b in enumerate(rows) if lo <= b.date.year <= hi]
                        gold = {rows[i].date: labels[i, k] for i in indexes}
                        observations, part = analyze(
                            [rows[i] for i in indexes],
                            patterns[code],
                            version,
                            gold,
                            frozen.get(version, {}).get(RULES[code]),
                        )
                        cases.extend(meta | r for r in observations)
                        counts.update(part)
                    all_counts.update(counts)
                a, b, c = counts["TP"], counts["FP"], counts["FN"]
                totals.append(
                    meta
                    | {q: counts[q] for q in ("TP", "FP", "FN", "TN", "excluded")}
                    | {
                        "precision": round(a / (a + b), 6) if a + b else "",
                        "recall": round(a / (a + c), 6) if a + c else "",
                        "f1": round(2 * a / (2 * a + b + c), 6) if 2 * a + b + c else "",
                    }
                )
    return cases, totals


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, observations in zip(("cases", "scores"), replay(), strict=True):
        with (OUTPUT / f"t41-{name}.csv").open("w", encoding="utf8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(observations[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(observations)
