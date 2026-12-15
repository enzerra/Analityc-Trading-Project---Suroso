"""Profil riset standalone. Arah hipotesis tidak diterima oleh generator."""

import json
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite

import numpy as np

import geometry as g

ARMS = ["E01", "E02", "E03", "E04", "E05", "E06", "E07"]
FORMS = ("W", "M")
BASE = [0.85, 0, 0.7, 0.05, 1.0]
CONFIG = g.DEFAULT


def setup(form):
    if form not in FORMS:
        raise ValueError("unknown sketch")
    y = np.interp(np.arange(17), [0, 4, 8, 12, 16], BASE)
    return g.template(y if form == "W" else 1 - y)


def query_id(tpl):
    return sha256(
        json.dumps(tpl[0].tolist(), separators=(",", ":")).encode()
    ).hexdigest()


def weighted(scores, weights):
    if (
        len(weights) != len(scores)
        or not all(isfinite(w) and w >= 0 for w in weights)
        or not 0 < sum(weights) < float("inf")
    ):
        raise ValueError("weights")
    if any(
        w and (s is None or not isfinite(s) or not 0 <= s <= 1)
        for s, w in zip(scores, weights)
    ):
        raise ValueError("missing or invalid score")
    return sum(s * w for s, w in zip(scores, weights) if w) / sum(weights)


def accepted(score, tau=0.85, checks=None):
    if checks is not None and not all(checks.values()):
        return "HARD_REJECT"
    if score is None or not isfinite(score) or not 0 <= score <= 1:
        return "MISSING_REQUIRED_FEATURE"
    return "ACCEPT" if score >= tau else "BELOW_THRESHOLD"


def arms(q, p, s):
    wq, wp, ws = CONFIG.weights
    return {
        "E04": q,
        "E05": weighted((q, p), (wq, wp)),
        "E06": weighted((q, s), (wq, ws)),
        "E07": weighted((q, p, s), CONFIG.weights),
    }


@dataclass
class Profile:
    tpl: tuple
    metric: str = "VD"
    k: int = 5
    eta: float | None = None

    def __post_init__(self):
        self.ref = g.pips(self.tpl[0], self.metric, self.k, self.eta)
        self.attrs = g.features(self.ref["points"])

    def enrich(self, raw, r):
        z = g.curve(raw[r["start"] :])
        if self.eta is None and len(z) < self.k:
            return None
        cand = g.pips(z, self.metric, self.k, self.eta)
        attrs = g.features(cand["points"])
        p, trace = g.alignment(self.ref["points"], cand["points"])
        s, mask = g.structure(self.attrs, attrs)
        return dict(
            r,
            p=p,
            s=s,
            pip=cand,
            attributes=attrs,
            pairs=trace,
            mask=mask,
            scores=arms(r["q"], p, s),
            segment_score=arms(r["q_segment"], p, s)["E07"],
        )

    def search(self, raw, rule=None, source=None, offset=0):
        if rule not in (None, "DB5", "DT5"):
            raise ValueError("rule")
        for r in g.shortlist(self.tpl, raw):
            if source is not None and intersects(
                (offset + r["input_start"], offset + len(raw) - 1), source
            ):
                continue
            event = self.enrich(raw, r)
            if event is None:
                continue
            checks = {}
            if rule:
                checks = g.double_checks(
                    g.curve(raw[r["start"] :])[:, 1],
                    event["pip"]["indices"],
                    rule == "DT5",
                )
            yield dict(event, checks=checks)


def intersects(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def iou(a, b):
    common = max(0, min(a[1], b[1]) - max(a[0], b[0]) + 1)
    return common / (a[1] - a[0] + b[1] - b[0] + 2 - common)


def dedupe(rows):
    """Satu baris per interval. Pertahankan sinyal pertama yang layak."""
    kept = []
    for r in sorted(
        rows,
        key=lambda v: (
            v["d"],
            -v["score"],
            v.get("cost", 0),
            v["start"],
            -v.get("alpha", 1),
            v["id"],
        ),
    ):
        reason = accepted(r["score"], checks=r.get("checks"))
        if reason != "ACCEPT":
            r["status"] = reason
            continue
        for prior in kept:
            ratio = iou((prior["start"], prior["d"]), (r["start"], r["d"]))
            if r["d"] == prior["d"] or ratio >= 0.5:
                r.update(status="SUPPRESSED", suppressed_by=prior["id"], overlap=ratio)
                break
        else:
            r.update(status="UNIQUE")
            kept.append(r)
    return kept


def length_by_day(days):
    out = []
    for i, d in enumerate(days):
        out.append(out[-1] + 1 if i and (d - days[i - 1]).days == 1 else 1)
    return out


def scan(raw, runs, profile, source=None, rule=None):
    """Simpan bukti satu kali untuk semua lengan yang memakai shortlist sama."""
    result = []
    for i, n in enumerate(runs):
        if n < CONFIG.lmin:
            continue
        left = i - min(n, CONFIG.lmax) + 1
        for row in profile.search(raw[left : i + 1], rule, source, left):
            row.update(
                d=i, start=left + row["start"], input_start=left + row["input_start"]
            )
            row["id"] = f"{i}-{row['start']}-{row['alpha']}"
            result.append(row)
    return result
