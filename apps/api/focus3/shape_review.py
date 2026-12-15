"""Separate prospective CoinGecko panels. The locked Coinbase study remains unchanged."""

import json
from datetime import date, timedelta

from app.config import ROOT
from dataset.sources import DAY, Candle, midnight
from recognition316.inputs import RULES, day, original, validate
from scripts.blind316 import DOC, consensus, decode, digest, freeze, human_packet
from stage1.ballots import sha

from .packet import OUT
from .retest_forward import check_lock
from .retest_shape import NAME, classify
from .shape_metrics import RETEST, paired

FIRST = date(2026, 12, 15)
FRESH = FIRST + timedelta(days=37)
LOCK = OUT / "retest-shape-lock.json"


def verify_lock():
    check_lock()
    ref = json.loads(LOCK.read_bytes())
    for path, expected in ref.items():
        if sha(ROOT / path) != expected:
            raise ValueError(f"Changed shape experiment: {path}")
    return sha(LOCK)


def to_rows(bars):
    return [Candle(midnight(b.date), b.open, b.high, b.low, b.close, None) for b in bars]


def prices(window):
    return [[c.open, c.high, c.low, c.close] for c in window]


def proposal(window, asof, lock):
    """No prices after D, inferred date mapping, or automatic labels."""
    if len(window) != 38 or window[-1].time < midnight(FIRST):
        raise ValueError("Historical charts cannot enter prospective scoring")
    _, z = classify(window, asof=asof)
    t = window[-1].time
    cohort = "fresh" if t >= midnight(FRESH) else "context_overlap"
    packet = [{"day": day(t), "cohort": cohort, "bars": prices(window)}]
    control = original(window, DAY)
    state = {
        "lock": lock,
        "chart": digest(packet),
        "control": [rule for k, rule in enumerate(RULES) if (k, t) in control],
        "candidate": z.state == "CONFIRMED",
    }
    return packet, state


def prepare(folder, packet, state):
    folder.mkdir(parents=True, exist_ok=True)
    freeze(folder / "predictions.json", state)
    # Distribute only one anonymous HTML per reviewer. Predictions stay with the analyst.
    template = (
        (DOC / "review.html")
        .read_text(encoding="utf8")
        .replace(
            "Nilai konfirmasi pertama saat candle 38 ditutup.",
            "Nilai semua 18 pola saat candle 38 ditutup. Untuk retest valid, tandai dua "
            "puncak atau lembah dan candle breakout (31 sampai 37).",
        )
    )
    for person in "AB":
        path = folder / f"{person}.html"
        if not path.exists():
            payload = human_packet(packet, person)
            path.write_text(template.replace("/*PACKET*/", json.dumps(payload)), encoding="utf8")


def ballots(folder, packet):
    reviews = []
    for person in "AB":
        path = folder / f"jawaban-{person}.json"
        sealed = folder / f"sealed-{person}.json"
        if path.exists():
            raw = json.loads(path.read_bytes())
        elif sealed.exists():
            raw = json.loads(sealed.read_bytes())
        else:
            continue
        if raw["source"] != "human" or raw["reviewer"] != person:
            raise ValueError("Wrong reviewer")
        review = decode(packet, raw)
        if len(review["labels"]) != len(RULES):
            raise ValueError("Each reviewer must address all 18 patterns")
        for a in raw["answers"]:
            if (
                a["status"] == "valid"
                and a["pattern"].endswith("_retest")
                and (len(a["pivots"]) != 3 or not 31 <= a["pivots"][-1] <= 37)
            ):
                raise ValueError("Mark two pivots and the breakout at candle 31-37")
        freeze(sealed, raw)
        reviews.append(review)
    if len(reviews) != 2:
        return None
    agreed = consensus(*reviews)
    return {r["pattern"]: int(r["status"] == "valid") for r in agreed["labels"]}


def summaries(panel, reviews):
    for rule in RULES:
        labels = {d: vote.get(rule, -1) for d, (vote, _) in reviews.items()}
        control = {d: rule in state["control"] for d, (_, state) in reviews.items()}
        yield paired(panel, "3.1.5", rule, labels, control)
        if rule == RETEST:
            picks = {d: state["candidate"] for d, (_, state) in reviews.items()}
            yield paired(panel, NAME, rule, labels, picks)


def forward(rows, folder, asof):
    """Enumerate every eligible D in order. Never select charts by detected status."""
    lock = verify_lock()
    closed = validate(rows, DAY, asof)
    cohorts = {"context_overlap": {}, "fresh": {}}
    pending = {k: 0 for k in cohorts}
    gaps = {k: 0 for k in cohorts}
    by_time = {c.time: i for i, c in enumerate(closed)}
    for t in range(midnight(FIRST), asof - DAY + 1, DAY):
        section = "fresh" if t >= midnight(FRESH) else "context_overlap"
        i = by_time.get(t)
        if i is None or i < 37 or t - closed[i - 37].time != 37 * DAY:
            gaps[section] += 1
            continue
        packet, state = proposal(closed[i - 37 : i + 1], asof, lock)
        dest = folder / day(t)
        prepare(dest, packet, state)
        votes = ballots(dest, packet)
        if votes is None:
            pending[section] += 1
        else:
            cohorts[section][day(t)] = (votes, state)
    report = []
    for panel, data in cohorts.items():
        for row in summaries(panel, data):
            status = "diagnostic" if panel != "fresh" else "pending"
            if panel == "fresh" and data and not pending[panel] and not gaps[panel]:
                status = row["thresholds"]
            report.append(
                row
                | {
                    "reviewed": len(data),
                    "awaiting": pending[panel],
                    "gaps": gaps[panel],
                    "independent_result": status,
                }
            )
    return report
