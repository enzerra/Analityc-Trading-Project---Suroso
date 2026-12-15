"""Isolated, opt-in SOL support/resistance study. Team review labels never enter selection."""

import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import product

from .core import Trial, frame, reject
from .diagnose import panels
from .fit import load_profile, period
from .inputs import OUT, RULES
from .metrics import save, score

DIR = OUT / "zones"
SIDES = (4, 5)


@dataclass(frozen=True, slots=True)
class ZoneTrial(Trial):
    """Use the existing mirrored coordinate system so evidence is symmetric."""

    window: int = 30
    recent: bool = False
    sweep: bool = False
    flip: bool = False
    strong: bool = False

    def bounce(self, v, unit):
        low, high, close, opening, d = v.l, v.h, v.c, v.o, v.d
        span = high[d] - low[d]
        if span <= 0:
            return reject("zero range")
        w = unit / 4
        recovery = (close[d] - low[d]) / span
        wick = (min(opening[d], close[d]) - low[d]) / span
        if self.strong and (recovery < 0.4 or close[d] - low[d] < w):
            return reject("weak reaction")
        base = v.zone(2, self, unit)
        if base.state == "CONFIRMED":
            return base
        if self.recent:
            # A one-neighbour turning point at D-2 was already known on D-1.
            j = d - 2
            level = low[j]
            if (
                min(low[j - 1], low[j + 1]) > level
                and close[d - 1] > level + w
                and abs(low[d] - level) <= w
                and close[d] > level + w
                and recovery >= 0.5
                and max(close[j], close[d - 1]) - level >= 0.4 * unit
            ):
                return v.signal([j, d], "recent pivot and confirmed recovery", True, level, w)
        floors, ceilings = v.turns
        if self.sweep and recovery >= 0.6 and wick >= 1 / 3:
            for j in reversed(floors):
                if j < d - self.window:
                    break
                level = low[j]
                # A brief excursion below support is only accepted on a decisive close back above.
                if not (w < level - low[d] <= 0.65 * unit and close[d] > level + w):
                    continue
                if close[d - 1] <= level + w:
                    continue
                if min(close[j + 1 : d]) < level - w or min(low[j + 1 : d]) < level - 2 * w:
                    continue
                return v.signal([j, d], "wick sweep with recovery", True, level, w)
        if self.flip and recovery >= 0.5:
            for j in reversed(ceilings):
                if j < d - self.window:
                    break
                level = high[j]
                if abs(low[d] - level) > w or close[d] <= level + w:
                    continue
                # The level must exist before the break. Two closes on the new side
                # precede D, with no earlier return to its near edge.
                cross = next((t for t in range(j + 3, d) if close[t] > level + w), None)
                if cross is None or cross > d - 2:
                    continue
                if max(close[cross:d]) - level < 0.75 * unit:
                    continue
                if min(low[cross + 1 : d]) <= level + w:
                    continue
                return v.signal([j, cross, d], "level flip and first return", True, level, w)
        return reject("no qualified intact zone or reversal")


def variants():
    for flags in product((False, True), repeat=4):
        if any(flags):
            yield ZoneTrial(recent=flags[0], sweep=flags[1], flip=flags[2], strong=flags[3])


def recipe(opt):
    return "+".join(key for key in ("recent", "sweep", "flip", "strong") if getattr(opt, key))


def configured():
    raw = (DIR / "trial.json").read_bytes()
    if sha256(raw).hexdigest() != (DIR / "trial.sha256").read_text().strip():
        raise ValueError("Changed trial")
    trial = ZoneTrial(**json.loads(raw))
    return load_profile() | {k: trial for k in SIDES}


def fit():
    DIR.mkdir(parents=True, exist_ok=True)
    cases = []
    for _, asset, end, _, candles, y in panels():
        if period(end) is None:
            continue
        for k in SIDES:
            if y[k] >= 0:
                cases.append((asset, end, k, candles, int(y[k])))
    labels = {i: c[-1] for i, c in enumerate(cases)}
    rows = []
    options = list(variants())
    for opt in [None, *options]:
        cfg = opt or load_profile()
        hits = [
            i
            for i, (_, _, k, bars, _) in enumerate(cases)
            if frame(bars, cfg, [k])[k].state == "CONFIRMED"
        ]
        for side in (None, *SIDES):
            part = {i: y for i, y in labels.items() if side is None or cases[i][2] == side}
            rows.append(
                {"method": recipe(opt) if opt else "316", "rule": RULES[side] if side else "all"}
                | score(part, hits)
            )
    aggregate = [r for r in rows if r["rule"] == "all" and r["method"] != "316"]
    champion = max(aggregate, key=lambda r: (r["f1"], -r["fp"]))
    winner = next(q for q in options if recipe(q) == champion["method"])
    path = DIR / "trial.json"
    raw = (json.dumps(asdict(winner), indent=2) + "\n").encode()
    if path.exists() and path.read_bytes() != raw:
        raise ValueError("Cannot alter frozen trial")
    path.write_bytes(raw)
    (DIR / "trial.sha256").write_bytes((sha256(raw).hexdigest() + "\n").encode())
    save(DIR / "training.csv", rows)
    print(champion, sha256(raw).hexdigest())


if __name__ == "__main__":
    fit()
