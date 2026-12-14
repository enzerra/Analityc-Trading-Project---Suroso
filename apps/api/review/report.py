"""Use frozen events when scoring returned workbooks offline, never current settings."""

import csv
from datetime import date
from hashlib import sha256
from pathlib import Path

from app.market import days
from review.panel import RULES, evaluate
from review.study import END, PANEL, START, merge, pilot

REPORT = Path(__file__).resolve().parents[3] / "docs" / "t41-results.csv"
REPORT_SHA = "73203d5e194a9e88597473941bdc184415fa02fa7a7a9fbc9b56098967fa1ffc"
EVENTS = REPORT.parents[1] / "research" / "pre-v3" / "events.csv"
EVENTS_SHA = "0ddc6dca9492a710ab1e2d0bf63567593c5778968de1e413a83f153772a09d8c"


def v3_reference(path=EVENTS):
    """Select only the locked hybrid's hits. Do not use its exploratory labels."""
    data = path.read_bytes()
    if sha256(data).hexdigest() != EVENTS_SHA:
        raise ValueError("V3 event checksum mismatch")
    panels = {}
    for row in csv.DictReader(data.decode().splitlines()):
        if row["hit"] != "1":
            continue
        code = row["code"]
        selector = ("DC", "0.25") if code in ("DB", "DT") else ("LOCAL", "0.125")
        if (row["selector"], row["tolerance"]) == selector:
            key = (RULES[code], date.fromisoformat(row["date"]))
            panels.setdefault(row["panel"], {})[key] = row["move14"]
    return panels


def predictions(path=REPORT):
    text = path.read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != REPORT_SHA:
        raise ValueError("Replay checksum mismatch")
    reference = pilot()
    engines = {v: {r: set() for r in RULES.values()} for v in ("1.0.0", "2.0.0")}
    for day, row in zip(days(START, END), csv.DictReader(text.splitlines()), strict=True):
        if date.fromisoformat(row["confirmation_date"]) != day or row["pilot"] != reference.get(
            day, "WARMUP"
        ):
            raise ValueError("Replay calendar or pilot mismatch")
        for version, events in engines.items():
            if row[version] != "NONE":
                for code in row[version].split("+"):
                    events[RULES[code]].add(day)
    engines["3.0.0"] = {rule: set() for rule in RULES.values()}
    for rule, day in v3_reference()["T41"]:
        engines["3.0.0"][rule].add(day)
    return engines


def summarize(labels, engines):
    def pct(n, d):
        return f"{n / d:.2%}" if d else "n/a"

    scored = sum(c != "?" for c in labels.values())
    print("dates", len(labels), "excluded dates", len(labels) - scored)
    for version, hits in engines.items():
        for code in (*RULES, None):
            s = evaluate(labels, hits, only=code)
            print(
                version,
                code or "all",
                s,
                "F1",
                f"{s.f1:.2%}" if s.f1 is not None else "n/a",
                "precision",
                pct(s.tp, s.tp + s.fp),
                "recall",
                pct(s.tp, s.tp + s.fn),
                "coverage",
                pct(s.tp + s.fp, s.tp + s.fp + s.excluded),
                "FP/100d",
                f"{100 * s.fp / scored:.2f}" if scored else "n/a",
            )


def combine(a, b, output):
    left, right, labels = merge(a, b)
    engines = predictions()
    with output.open("x", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["confirmation_date", "A", "B", "consensus"])
        for day in PANEL:
            writer.writerow([day, left[day], right[day], labels[day]])
    unsure = sum("?" in (left[d], right[d]) for d in PANEL)
    excluded = sum(v == "?" for v in labels.values())
    print(
        "same clear label", len(PANEL) - excluded, "disagree", excluded - unsure, "unsure", unsure
    )
    summarize(labels, engines)
