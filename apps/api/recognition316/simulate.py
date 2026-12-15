"""Evaluate each provider in isolation. Compare every transition, including candidate invalidations."""

import argparse
import itertools
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from hashlib import sha256

from .fit import load_profile
from .inputs import DAY, LOCAL, NOW, OUT, archive, gecko, iso, original, validate
from .metrics import save
from .stream import Scanner, replay

SOURCES = {"1h": 3600, "4h": 14400, "gecko": DAY, "1d": DAY, "15m": 900}


def series(src):
    if src == "gecko":
        rows = gecko()
    elif src == "15m":
        from scripts.extra15 import load

        rows = load()
    else:
        rows = archive("coinbase_SOL_USD_" + src)
    return validate(rows, SOURCES[src], NOW)


def run(src, legacy):
    rows = series(src)
    step = SOURCES[src]
    if legacy:
        old = original(rows, step)
        save(LOCAL / ("legacy-" + src + ".csv"), [{"k": k, "t": t} for k, t in old])
    cfg = load_profile()
    live = Scanner(src, step, cfg)
    frozen = []
    for bar in rows:
        frozen.extend(live.push(bar, asof=bar.time + step))
    if frozen != live.events:
        raise ValueError("non append-only events")
    save(LOCAL / ("events-" + src + ".csv"), [asdict(e) for e in frozen])
    confirmations = [e for e in frozen if e.state == "CONFIRMED"]
    historical = replay(rows, step, src, cfg)
    if historical != frozen:
        raise ValueError("Replay mismatch " + src)
    for e in frozen:
        if max(e.anchors) >= e.at or e.first_seen > e.at:
            raise ValueError("Invalid timestamps")
    if len({(e.k, e.anchors) for e in confirmations}) != len(confirmations):
        raise ValueError("Duplicate anchor set")
    # Re-run with a different, real contiguous suffix, carrying the original timestamps.
    from dataclasses import replace

    n = 32
    altered = [replace(rows[j], time=rows[-n + j].time) for j in range(n)]
    start = max(0, len(rows) - n - 256)
    part = rows[start:-n]

    def prefix(suffix):
        seq = replay(part + suffix, step, src, cfg)
        return [e for e in seq if e.at <= part[-1].time + step]

    if prefix(altered) != prefix(rows[-n:]):
        raise ValueError("Suffix affected history")
    result = {
        "series": src,
        "seconds": step,
        "bars": len(rows),
        "start": iso(rows[0].time),
        "end_exclusive": iso(rows[-1].time + step),
        "gaps": sum((b.time - a.time) // step - 1 for a, b in itertools.pairwise(rows)),
        "null_volume": sum(v.volume is None for v in rows),
        "zero_volume": sum(v.volume == 0 for v in rows),
        "transitions": len(frozen),
        "confirmed": len(confirmations),
        "duplicate_anchors": 0,
        "changed_events": 0,
        "future_timestamp": 0,
        "suffix_prefix_bars": len(part),
        "suffix_changed_events": 0,
        "replay_match": 1,
        "sha256": sha256(repr(rows).encode()).hexdigest(),
    }
    print(result, flush=True)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--cached-legacy", action="store_true")
    args = cli.parse_args()
    with ProcessPoolExecutor(max_workers=4) as pool:
        stats = list(pool.map(run, SOURCES, [not args.cached_legacy] * len(SOURCES)))
    save(OUT / "parity.csv", stats)
