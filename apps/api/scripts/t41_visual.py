"""Build the private, offline SOL viewer from the checked reversal replay."""

import csv
import json
from pathlib import Path

from app.config import ROOT
from app.schemas import DAY
from dataset.build import reference_bars
from review.study import pilot
from scripts.t41_forensics import OUTPUT, PERIODS

DEST = ROOT / ".local/recognition316/Visual-SOL.html"


def cases():
    bars, _ = reference_bars()
    indexes = {str(b.date): i for i, b in enumerate(bars)}
    labels = pilot()
    result = []
    with (OUTPUT / "t41-cases.csv").open(encoding="utf8") as file:
        for row in csv.DictReader(file):
            if row["version"] != "3.1.5":
                continue
            end = indexes[row["date"]]
            day = bars[end].date
            if row["panel"] == "T41":
                row["label"] = labels[day]
            else:
                row["label"] = row["code"] if row["status"] != "FP" else "negatif"
            # Include enough context for the longer, five-pivot swing path.
            start = end
            first = next(lo for lo, hi in PERIODS[row["panel"]] if lo <= day.year <= hi)
            while start and end - start < 23 and bars[start - 1].date == bars[start].date - DAY:
                if bars[start - 1].date.year < first:
                    break
                start -= 1
            row["bars"] = [
                [str(b.date), b.open, b.high, b.low, b.close] for b in bars[start : end + 1]
            ]
            result.append(row)
    return sorted(result, key=lambda c: (c["panel"], c["date"], c["code"]))


if __name__ == "__main__":
    html = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    payload = json.dumps(cases(), ensure_ascii=False, allow_nan=False).replace("<", r"\u003c")
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(html.replace("__CASES__", payload), encoding="utf8")
