"""Konfirmasi satu sketsa dalam satu blok. Tidak ada akses ke label atau harga target."""

from dataclasses import dataclass, field

from detector import accepted, iou

CHOICES = ("E07", "T", "S", "TS", "A")
METHODS = (*CHOICES, "E06")


def key(row, method):
    score = row["score"]
    rank = min(score, row["support"]) if method in ("S", "TS", "A") else score
    return (-rank, -score, row["cost"], row["start"], -row["alpha"], row["id"])


def passes(code, agrees, persists):
    return {
        "T": persists,
        "S": agrees,
        "TS": agrees and persists,
        "A": agrees or persists,
        "E07": True,
        "E06": True,
    }[code]


def overlap(a, b):
    return iou((a["start"], a["d"]), (b["start"], b["d"]))


@dataclass
class Selector:
    method: str
    last: int = -1
    run_length: int = field(default=0, init=False)
    previous: list = field(default_factory=list, init=False)
    kept: list = field(default_factory=list, init=False)

    def __post_init__(self):
        if self.method not in METHODS:
            raise ValueError("unknown method")

    def close(self, day, options, run):
        """Masukkan satu penutupan, termasuk hari tanpa kandidat. Run dihitung termasuk hari ini."""
        if day != self.last + 1 or run not in (1, self.run_length + 1):
            raise ValueError("invalid stream order")
        if run == 1:
            self.previous = []
            self.kept = []
        evidence, eligible, journal = [], [], []
        for option in options:
            d, start = option["d"], option["start"]
            if d != day or not day - run < start <= d:
                raise ValueError("invalid interval")
            scores = option["scores"]
            h, g = scores["E07"], scores["E06"]
            result = {
                "id": option["id"],
                "d": d,
                "start": start,
                "alpha": option["alpha"],
                "cost": option["cost"],
                "score": g if self.method == "E06" else h,
                "support": g,
                "previous_id": None,
                "suppressed_by": None,
                "overlap": None,
            }
            journal.append(result)
            status = accepted(result["score"], checks=option.get("checks"))
            if status != "ACCEPT":
                result["status"] = status
                continue
            agrees = accepted(g) == "ACCEPT"
            if (
                self.method in ("S", "TS", "A")
                and accepted(g) == "MISSING_REQUIRED_FEATURE"
            ):
                result["status"] = "MISSING_REQUIRED_FEATURE"
                continue
            supporting = next(
                (p for p in self.previous if overlap(p, result) >= 0.5), None
            )
            if supporting:
                result["previous_id"] = supporting["id"]
            # H kemarin tetap menjadi bukti meski belum disegel sebagai sinyal.
            if self.method in ("T", "TS", "A"):
                evidence.append(result)
            if not passes(self.method, agrees, supporting is not None):
                result["status"] = (
                    "WAIT_SUPPORT"
                    if self.method in ("S", "TS") and not agrees
                    else "WAIT_REPEAT"
                )
                continue
            eligible.append(result)
        winners = []
        for row in sorted(eligible, key=lambda r: key(r, self.method)):
            for old in self.kept:
                ratio = overlap(row, old)
                if old["d"] == day or ratio >= 0.5:
                    row.update(
                        status="SUPPRESSED", suppressed_by=old["id"], overlap=ratio
                    )
                    break
            else:
                row["status"] = "UNIQUE"
                self.kept.append(row.copy())
                winners.append(row.copy())
        self.previous = sorted(
            [r.copy() for r in evidence], key=lambda r: key(r, "E07")
        )
        self.last = day
        self.run_length = run
        return winners, sorted(journal, key=lambda r: r["id"])


def select(rows, runs, method):
    selector = Selector(method)
    accepted_rows, journal = [], []
    grouped = {}
    for r in rows:
        if not 0 <= r["d"] < len(runs):
            raise ValueError("candidate outside block")
        grouped.setdefault(r["d"], []).append(r)
    for day, run in enumerate(runs):
        new, steps = selector.close(day, grouped.get(day, ()), run)
        accepted_rows.extend(new)
        journal.extend(steps)
    return accepted_rows, journal
