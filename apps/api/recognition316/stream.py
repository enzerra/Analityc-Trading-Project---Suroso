"""Sequential events and historical prefix evaluation for closed, contiguous UTC candles."""

from dataclasses import dataclass

from .core import Trial, frame
from .inputs import RULES, validate

DEFAULT = Trial()


@dataclass(frozen=True, slots=True)
class Event:
    k: int
    uid: str
    state: str
    at: int
    first_seen: int
    anchors: tuple
    reason: str
    line: float | None
    width: float | None
    score: float | None
    scale: int | None


class Ledger:
    def __init__(self, source, seconds, logger=None):
        self.source = source
        self.seconds = seconds
        self.events = []
        self.active = {}
        self.completed = set()
        self.logger = logger

    def finish(self, k, at, reason):
        ident, first, z = self.active.pop(k)
        self.events.append(
            Event(
                k,
                ident,
                "INVALIDATED",
                at,
                first,
                z.anchors,
                reason,
                z.line,
                z.width,
                z.score,
                z.scale,
            )
        )

    def gap(self, at):
        for k in list(self.active):
            self.finish(k, at, "gap in source")

    def commit(self, answers, at):
        for k, z in answers.items():
            if self.logger:
                self.logger(k, at, z)
            old = self.active.get(k)
            key = (k, z.anchors)
            if old and old[2].anchors != z.anchors:
                self.finish(
                    k, at, z.reason if z.state == "REJECTED" else "replaced by another structure"
                )
                old = None
            if z.state == "REJECTED" or key in self.completed:
                continue
            if old:
                ident, first, _ = old
            else:
                first = at
                ident = (
                    f"{self.source}/{self.seconds}/{RULES[k]}/"
                    + ",".join(map(str, z.anchors))
                    + f"/{at}"
                )
            if z.state == "CONFIRMED":
                self.completed.add(key)
                self.active.pop(k, None)
            else:
                self.active[k] = (ident, first, z)
                if old:
                    continue
            self.events.append(
                Event(
                    k,
                    ident,
                    z.state,
                    at,
                    first,
                    z.anchors,
                    z.reason,
                    z.line,
                    z.width,
                    z.score,
                    z.scale,
                )
            )


class Scanner(Ledger):
    """Call push on each close. Cache only breakout decisions from previously committed bars."""

    def __init__(self, source, seconds, config=DEFAULT, indices=range(18), logger=None):
        super().__init__(source, seconds, logger)
        self.config = config
        self.indices = tuple(dict.fromkeys(indices))
        self.history = []
        self.breaks = {k: [] for k in self.indices if k in (8, 9)}

    def push(self, c, *, asof):
        if not validate([c], self.seconds, asof):
            raise ValueError("Candle is not closed")
        start = len(self.events)
        if self.history:
            elapsed = c.time - self.history[-1].time
            if elapsed <= 0:
                raise ValueError("Unordered or duplicate candle")
            if elapsed != self.seconds:
                self.gap(c.time + self.seconds)
                self.history.clear()
                for items in self.breaks.values():
                    items.clear()
        self.history.append(c)
        self.history = self.history[-126:]
        for items in self.breaks.values():
            while items and items[0][0] < c.time - 7 * self.seconds:
                items.pop(0)
        answers = frame(self.history, self.config, self.indices, breaks=self.breaks)
        self.commit(answers, c.time + self.seconds)
        for k, items in self.breaks.items():
            z = answers.get(k - 2)
            opt = self.config if isinstance(self.config, Trial) else self.config[k]
            if z is None or (not isinstance(self.config, Trial) and self.config.get(k - 2) != opt):
                z = frame(self.history, opt, [k - 2])[k - 2]
            if z.state == "CONFIRMED":
                items.append((c.time, z))
        return self.events[start:]


def replay(
    rows, seconds, source="SOL-USD", config=DEFAULT, indices=range(18), logger=None, asof=None
):
    """Batch reference: recompute the seven prior breakout decisions per prefix, without the cache."""
    if not rows:
        return []
    ledger = Ledger(source, seconds, logger)
    indices = tuple(dict.fromkeys(indices))
    start = 0
    for i, c in enumerate(
        validate(rows, seconds, rows[-1].time + seconds if asof is None else asof)
    ):
        if i and c.time - rows[i - 1].time != seconds:
            ledger.gap(c.time + seconds)
            start = i
        prefix = rows[max(start, i - 132) : i + 1]
        ledger.commit(frame(prefix, config, indices), c.time + seconds)
    return ledger.events
