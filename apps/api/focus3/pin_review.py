"""Anonymous paired review. Pilot answers cannot be used as human answers."""

import json
from datetime import date

from app.config import ROOT
from scripts.blind316 import digest, freeze
from stage1.ballots import sha

from .pin_panel import LABELS, OUT, fingerprint, geometry
from .pinbar import CONTROL, NAME, RULES
from .shape_metrics import paired

LOCK = OUT / "lock.json"
OLD = ROOT / "research/recognition316/blind/ai.json"


def check(part):
    ref = json.loads(LOCK.read_bytes())
    if fingerprint(part) != ref["sample"]:
        raise ValueError("Changed Pin Bar test prices or order")
    for name, expected in ref["files"].items():
        if sha(ROOT / name) != expected:
            raise ValueError(f"Changed Pin Bar study file: {name}")
    return sha(LOCK)


def sheets(part, person):
    if person not in ("A", "B"):
        raise ValueError("Expected A or B")
    key = digest([fingerprint(part), person])
    by_id = {digest([key, n])[:20]: b for n, b in enumerate(part)}
    if len(by_id) != len(part):
        raise ValueError("Duplicate review ID")
    cards = [{"id": i, "shape": geometry(by_id[i])} for i in sorted(by_id)]
    return {"reviewer": person, "packet": key, "cards": cards}, by_id


def prepare(folder, part):
    folder.mkdir(exist_ok=True, parents=True)
    template = (OUT / "review.html").read_text(encoding="utf8")
    for person in "AB":
        payload, _ = sheets(part, person)
        (folder / f"{person}.html").write_text(
            template.replace("/*PACKET*/", json.dumps(payload)), encoding="utf8"
        )


def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError("Duplicate ballot key")
    return obj


def read_review(folder, part):
    votes = []
    for person in "AB":
        path = folder / f"pin-{person}.json"
        frozen = folder / f"sealed-{person}.json"
        if not path.exists() and not frozen.exists():
            continue
        raw = json.loads((path if path.exists() else frozen).read_bytes(), object_pairs_hook=unique)
        packet, lookup = sheets(part, person)
        if (raw["source"], raw["reviewer"], raw["packet"]) != ("human", person, packet["packet"]):
            raise ValueError("Wrong reviewer or packet")
        answers = raw["answers"]
        if not isinstance(answers, dict) or set(answers) != set(lookup):
            raise ValueError("Expected one answer per chart")
        if any(not isinstance(code, str) or code not in LABELS for code in answers.values()):
            raise ValueError("Unknown Pin Bar label")
        freeze(frozen, raw)
        votes.append({lookup[k].date: LABELS[v] for k, v in answers.items()})
    if len(votes) != 2:
        return None
    a, b = votes
    return {d: tuple(x if x == y else -1 for x, y in zip(a[d], b[d], strict=True)) for d in a}


def old_dates():
    old = {date.fromisoformat(r["day"]) for r in json.loads(OLD.read_bytes())["labels"]}
    if len(old) != 60:
        raise ValueError("Previous pilot dates changed")
    return old


def scores(panel, labels, predictions, *, source):
    if source not in ("ai", "human"):
        raise ValueError("Unexpected source")
    if labels is not None and set(labels) != set(predictions):
        raise ValueError("Unmatched dates")
    for i, rule in enumerate(RULES):
        for version in (CONTROL, NAME):
            truth = {d: codes[i] for d, codes in (labels or {}).items()}
            hits = {d: predictions[d][version] == rule for d in truth}
            row = paired(panel, version, rule, truth, hits)
            decision = "diagnostic"
            if source == "human" and panel == "test":
                decision = row["thresholds"] if labels else "pending"
            yield row | {
                "source": source,
                "reviewed": len(truth),
                "eligible": len(predictions),
                "independent_result": decision,
            }
