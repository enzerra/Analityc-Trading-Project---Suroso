"""Continuous shadow replay. Only event counts, never estimate FP rates from unlabelled time."""

import json
from collections import Counter, defaultdict
from dataclasses import replace
from itertools import pairwise

from recognition316.inputs import DAY, RULES, archive, day, iso
from recognition316.metrics import save

from .engine import KEYS, REST, Live, compare_all, historical
from .fit import load_profile
from .panels import DIR


def overlaps(keys):
    if len(keys) < 2:
        return "single"
    return "opposing" if keys & {4, 6, 8} and keys & {5, 7} else "aligned"


def check_stream(rows, cfg):
    counted = Counter()

    def trace(k, bars, zones, out):
        if any(z.known > bars[-1].time for z in zones):
            raise ValueError("Unconfirmed pivot")
        counted["zone_checks"] += len(zones)

    stream = Live(cfg, trace=trace)
    for c in rows:
        stream.push(c, asof=c.time + DAY)
    events = historical(rows, cfg)
    if events != stream.events:
        raise ValueError("Streaming parity")
    if len({(e.uid, e.state) for e in events}) != len(events):
        raise ValueError("Duplicate transition")
    done = [e for e in events if e.state == "CONFIRMED"]
    for identity in ([(e.k, e.at) for e in done], [(e.k, e.anchors) for e in done]):
        if len(set(identity)) != len(identity):
            raise ValueError("Duplicate confirmation")
    if any(e.first_seen > e.at or any(x >= e.at for x in e.anchors) for e in events):
        raise ValueError("Future reference")
    breaks = {(e.at - DAY, e.anchors, e.line, e.width) for e in done if e.k == 6}
    for e in done:
        if e.k == 8 and (e.anchors[-1], e.anchors[:-1], e.line, e.width) not in breaks:
            raise ValueError("Retest detached from breakout")
    cut = min(32, max(1, len(rows) // 3))
    prefix = rows[:-cut]
    if prefix:
        end = prefix[-1].time + DAY
        mutation = [
            replace(c, open=c.open * 2, high=c.high * 2, low=c.low * 2, close=c.close * 2)
            for c in rows[-cut:]
        ]
        base = historical(prefix, cfg)
        for path in (events, historical(prefix + mutation, cfg)):
            if base != [e for e in path if e.at <= end]:
                raise ValueError("Prefix changed")
    days = defaultdict(set)
    for e in done:
        days[e.at].add(e.k)
    cases = Counter(overlaps(v) for v in days.values())
    return events, {
        "from": day(rows[0].time),
        "to": day(rows[-1].time),
        "bars": len(rows),
        "gaps": sum(b.time - a.time != DAY for a, b in pairwise(rows)),
        "missing_days": (rows[-1].time - rows[0].time) // DAY + 1 - len(rows),
        "zones_checked": counted["zone_checks"],
        "events": len(events),
        "confirmed": len(done),
        "concurrent_same_direction_days": cases["aligned"],
        "opposing_days": cases["opposing"],
        "prefix_days_mutated": cut,
        "stream_mismatches": 0,
        "duplicates": 0,
        "future_references": 0,
    }


def run():
    rows = archive("coinbase_SOL_USD_1d")
    cfg = load_profile()
    if any(not c.volume or c.volume <= 0 for c in rows):
        raise ValueError("Missing volume")
    events, report = check_stream(rows, cfg)
    old, new = compare_all(rows, cfg)
    unchanged = {key: v for key, v in old.items() if key[0] in REST}
    if unchanged != {key: v for key, v in new.items() if key[0] in REST}:
        raise ValueError("Scope drift")
    report["unchanged"] = {RULES[k]: sum(key[0] == k for key in unchanged) for k in REST}
    if {(k, t) for k, t in new if k in KEYS} != {
        (e.k, e.at - DAY) for e in events if e.state == "CONFIRMED"
    }:
        raise ValueError("Shadow mismatch")
    grouped = defaultdict(set)
    for e in events:
        if e.state == "CONFIRMED":
            grouped[e.at].add(e.k)
    log = []
    for e in events:
        log.append(
            {
                "day": day(e.at - DAY),
                "rule": RULES[e.k],
                "status": e.state,
                "id": e.uid,
                "first_seen": iso(e.first_seen),
                "event_at": iso(e.at),
                "elapsed_bars": (e.at - e.first_seen) // DAY,
                "anchors": "|".join(map(day, e.anchors)),
                "reason": e.reason,
                "overlap": overlaps(grouped[e.at]) if e.state == "CONFIRMED" else "",
            }
        )
    save(DIR / "events.csv", log)
    coverage = []
    for window in (30, 90, 180, 365, "all"):
        start = rows[0].time if window == "all" else rows[-1].time - (window - 1) * DAY
        for k in KEYS:
            states = Counter(e.state for e in events if e.k == k and e.at > start)
            selected = {t for i, t in new if i == k and t >= start}
            before = {t for i, t in old if i == k and t >= start}
            coverage.append(
                {
                    "window": window,
                    "first_day": day(start),
                    "last_day": report["to"],
                    "bars": sum(c.time >= start for c in rows),
                    "rule": RULES[k],
                    "baseline": len(before),
                    "confirmed": len(selected),
                    "same_day": len(selected & before),
                    "forming": states["FORMING"],
                    "invalidated": states["INVALIDATED"],
                    "opposing": sum(overlaps(grouped[t + DAY]) == "opposing" for t in selected),
                    "adjacent_days": sum(t - DAY in selected for t in selected),
                }
            )
    save(DIR / "activity.csv", coverage)
    (DIR / "replay.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    print(report)


if __name__ == "__main__":
    run()
