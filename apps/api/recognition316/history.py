"""UTC window reports. Unlabelled hits are activity counts, never errors."""

from collections import Counter
from math import log
from statistics import median, pstdev

from .fit import load_csv
from .inputs import DAY, LOCAL, NOW, OUT, RULES, day, iso
from .metrics import save
from .simulate import SOURCES, series


def coverage(rows, step, end, days):
    start = end - days * DAY if days else rows[0].time
    num = sum(start <= v.time < end for v in rows)
    expected = (end - start) // step
    prior = [v for v in rows if v.time < start]
    contiguous = 0
    for v in reversed(prior):
        if v.time != start - (contiguous + 1) * step:
            break
        contiguous += 1
    return {
        "start": iso(start),
        "end_exclusive": iso(end),
        "expected": expected,
        "observed": num,
        "missing": expected - num,
        "complete": int(expected == num),
        "span_available": int(rows[0].time <= start and rows[-1].time + step >= end),
        "warmup": contiguous,
    }


def regimes(rows, step):
    # Descriptive tags available after current close. No full-sample thresholds.
    context = []
    activity = []
    tags = {}
    for i, v in enumerate(rows):
        if i and v.time != rows[i - 1].time + step:
            context.clear()
            activity.clear()
        elif i:
            context.append(log(v.close / rows[i - 1].close))
        context = context[-21:]
        current = []
        if len(context) >= 21:
            s = pstdev(context[:-1])
            movement = sum(context[-20:])
            bound = s * 20**0.5
            current.append(
                "bullish" if movement > bound else "bearish" if movement < -bound else "sideways"
            )
            if s and abs(context[-1]) >= 3 * s:
                current.append("extreme")
            if len(activity) >= 60:
                current.append("high_vol" if s > median(activity) else "low_vol")
            activity.append(s)
            activity = activity[-60:]
        tags[v.time] = current
    return tags


def reports():
    windows = []
    counts = []
    market = []
    for src, step in SOURCES.items():
        rows = series(src)
        end = rows[-1].time + step
        old = {(int(r["k"]), int(r["t"])) for r in load_csv(LOCAL / f"legacy-{src}.csv")}
        logrows = load_csv(LOCAL / f"events-{src}.csv")
        events = [
            (
                int(r["k"]),
                int(r["at"]) - step,
                r["state"],
                (int(r["at"]) - int(r["first_seen"])) // step,
            )
            for r in logrows
        ]
        states = ("FORMING", "CONFIRMED", "INVALIDATED")
        new = {(k, t) for k, t, z, _ in events if z == "CONFIRMED"}
        if len(new) != sum(z == "CONFIRMED" for _, _, z, _ in events):
            raise ValueError("Duplicate day")
        tags = regimes(rows, step)
        for tag in ("bullish", "bearish", "sideways", "high_vol", "low_vol", "extreme"):
            times = {t for t, v in tags.items() if tag in v}
            market.append(
                {
                    "series": src,
                    "regime": tag,
                    "bars": len(times),
                    "baseline": sum(t in times for _, t in old),
                    "candidate": sum(t in times for _, t in new),
                }
            )
        spans = [("available", end, n) for n in (30, 90, 180, 365, None)]
        if end != NOW:
            spans.extend(("calendar", NOW, n) for n in (30, 90, 180, 365))
        for clock, stop, n in spans:
            header = {"series": src, "clock": clock, "days": n or "all"}
            bounds = coverage(rows, step, stop, n)
            start = stop - n * DAY if n else rows[0].time
            left = Counter(k for k, t in old if start <= t < stop)
            visits = Counter((k, z) for k, t, z, _ in events if start <= t < stop)
            waits = [wait for _, t, z, wait in events if start <= t < stop and z == "CONFIRMED"]
            windows.append(
                header
                | bounds
                | dict(
                    legacy=sum(left.values()),
                    **{z: sum(visits[k, z] for k in range(18)) for z in states},
                    early_candidates=sum(w > 0 for w in waits),
                    max_wait=max(waits, default=None),
                )
            )
            for k, name in enumerate(RULES):
                counts.append(
                    header | dict(rule=name, baseline=left[k], **{z: visits[k, z] for z in states})
                )
        if src == "gecko":
            recent = []
            for c in rows:
                if c.time < NOW - 30 * DAY:
                    continue

                def labels(engine, timestamp=c.time):
                    return " ".join(RULES[k] for k in range(18) if (k, timestamp) in engine)

                recent.append(
                    {
                        "day_utc": day(c.time),
                        "close_utc": iso(c.time + DAY),
                        "baseline": labels(old),
                        "candidate": labels(new),
                        "forming": " ".join(
                            RULES[k] for k, t, z, _ in events if t == c.time and z == "FORMING"
                        ),
                        "invalidated": " ".join(
                            RULES[k] for k, t, z, _ in events if t == c.time and z == "INVALIDATED"
                        ),
                        "regime": " ".join(tags[c.time]),
                    }
                )
            save(OUT / "last30.csv", recent)
            save(
                OUT / "transitions30.csv",
                [
                    r
                    | {
                        "pattern": RULES[int(r["k"])],
                        "at_utc": iso(r["at"]),
                        "first_seen_utc": iso(r["first_seen"]),
                    }
                    for r in logrows
                    if int(r["at"]) > NOW - 30 * DAY
                ],
            )
    save(OUT / "periods.csv", windows)
    save(OUT / "activity.csv", counts)
    save(OUT / "regimes.csv", market)


if __name__ == "__main__":
    reports()
