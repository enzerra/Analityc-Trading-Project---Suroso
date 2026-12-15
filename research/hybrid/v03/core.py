"""Varian L. Hanya bukti yang tersedia pada penutupan hari itu atau sebelumnya."""

from dataclasses import dataclass
from math import exp, isfinite, log

from detector import Profile, iou, scan, setup
from v02.adaptive import by_length
from v02.selection import select

VERSIONS = ("0.1", "0.2", "0.2b", "0.3")


@dataclass(frozen=True)
class Config:
    metric: str = "VD"
    pivots: int = 5
    penalty: float = 1.0
    q_min: float = 0.0
    s_min: float = 0.0
    weights: tuple = (0.60, 0.25, 0.15)
    duration: int = 21
    duplicate: float = 0.50
    h_min: float = 0.85
    g_min: float = 0.85
    repeat: bool = True
    remove: str = ""

    def __post_init__(self):
        if self.metric not in ("VD", "PD", "ED") or not 3 <= self.pivots <= 17:
            raise ValueError("PIP")
        if (
            not all(
                0 <= u <= 1
                for u in (self.penalty, self.q_min, self.s_min, self.h_min, self.g_min)
            )
            or not 0 < self.duplicate <= 1
        ):
            raise ValueError("threshold")
        if (
            not 5 <= self.duration <= 181
            or len(self.weights) != 3
            or not all(isfinite(w) and w > 0 for w in self.weights)
            or abs(sum(self.weights) - 1) > 1e-12
        ):
            raise ValueError("config")
        if self.remove not in ("", "Q", "P", "S"):
            raise ValueError("ablation")


def features(y, runs, form, metric="VD", pivots=5, source=None, template=None):
    profile = Profile(setup(form) if template is None else template, metric, pivots)
    return scan(y, runs, profile, source=source)


def baseline(rows, runs, version):
    if version == "0.1":
        return select(rows, runs, "E07")
    _, journal = select(rows, runs, "TS")
    if version == "0.2":
        return [r for r in journal if r["status"] == "UNIQUE"], journal
    if version == "0.2b":
        return by_length(journal)
    raise ValueError("profile")


def prepare(rows):
    evidence = []
    for r in rows:
        segments = r["sections"]
        times = [log(x[0]) ** 2 for x in segments[:-1]]
        eligible = (
            r["p"] >= 0.88
            and r["mask"]["dirs"] == 1
            and any(not 2 / 3 <= s[0] <= 1.5 for s in segments[:-1])
        )
        evidence.append(
            {
                k: r[k]
                for k in ("d", "id", "start", "alpha", "cost", "q", "p", "s", "checks")
            }
            | {"recoverable": sum(times) if eligible else 0.0, "n": len(segments)}
        )
    return evidence


def rescore(r, c):
    q, p, s = r["q"], r["p"], r["s"]
    if not all(isfinite(v) and 0 <= v <= 1 for v in (q, p, s)):
        raise ValueError("evidence")
    cost = r["cost"] - (1 - c.penalty) * r["recoverable"]
    if cost != r["cost"]:
        q = exp(-max(0.0, cost) / r["n"])
    a, b, d = c.weights
    if c.remove:
        a, b, d = [0 if c.remove == k else w for k, w in zip("QPS", c.weights)]
    h = (q * a + p * b + s * d) / (a + b + d)
    g = (q * a + s * d) / (a + d)
    return dict(r, cost=cost, adjusted=q, score=h, support=g)


def decide(evidence, c, full=False):
    # Urutan kronologis dari scan. Bukti untuk pengulangan hanya dari D−1.
    kept, logrows = [], []
    earlier, current = [], []
    last = -1
    for source in evidence:
        d = source["d"]
        if d < last:
            raise ValueError("noncausal order")
        if d != last:
            earlier = current if d == last + 1 else []
            current = []
            last = d
        r = rescore(source, c)
        if full:
            logrows.append(r)
        if not all(r["checks"].values()):
            r["status"] = "HARD_REJECT"
        elif r["score"] < c.h_min:
            r["status"] = "HYBRID"
        else:
            current.append(r)
            if r["support"] < c.g_min:
                r["status"] = "SUPPORT"
            elif r["adjusted"] < c.q_min:
                r["status"] = "Q_MIN"
            elif r["s"] < c.s_min:
                r["status"] = "S_MIN"
            elif c.repeat and d - r["start"] + 1 >= c.duration:
                prev = next(
                    (
                        p
                        for p in earlier
                        if iou((p["start"], p["d"]), (r["start"], d)) >= 0.5
                    ),
                    None,
                )
                if prev is None:
                    r["status"] = "WAIT_REPEAT"
                else:
                    r.update(status="PASS", previous_id=prev["id"])
            else:
                r["status"] = "PASS"
        if r["status"] == "PASS":
            kept.append(r)
    unique = []
    for r in sorted(
        kept,
        key=lambda u: (
            u["d"],
            -min(u["score"], u["support"]),
            -u["score"],
            u["cost"],
            u["start"],
            -u["alpha"],
            u["id"],
        ),
    ):
        for old in unique:
            ov = iou((old["start"], old["d"]), (r["start"], r["d"]))
            if old["d"] == r["d"] or ov >= c.duplicate:
                r.update(status="SUPPRESSED", suppressed_by=old["id"], overlap=ov)
                break
        else:
            r["status"] = "UNIQUE"
            unique.append(r)
    return unique, logrows


def detect(y, runs, form, version, c, source=None, template=None):
    """Satu sketsa dan satu blok. Tanpa input evaluasi."""
    if version == "0.3":
        rows = features(y, runs, form, c.metric, c.pivots, source, template)
        return decide(prepare(rows), c, True)
    return baseline(
        features(y, runs, form, source=source, template=template), runs, version
    )
