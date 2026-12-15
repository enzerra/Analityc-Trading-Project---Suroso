"""Build the self-contained local SOL viewer after stage1.evaluate."""

import json
from pathlib import Path

from .panels import DIR, PRIVATE


def render(charts, notes):
    if not charts:
        raise ValueError("Empty chart packet")
    data = json.dumps(
        {"charts": charts, "notes": notes}, ensure_ascii=False, separators=(",", ":")
    ).replace("<", r"\u003c")
    return (
        Path(__file__).with_name("review.html").read_text(encoding="utf8").replace("/*DATA*/", data)
    )


def build():
    charts = json.loads((PRIVATE / "visual.json").read_bytes())
    notes = json.loads((DIR / "review.json").read_bytes())
    misses = [
        str(r["id"])
        for chart in charts
        for r in chart["details"]
        if r["fold"] == "test" and r["new_outcome"] in ("FP", "FN")
    ]
    if sorted(misses) != sorted(notes):
        raise ValueError("Incomplete notes for held-out errors")
    out = PRIVATE / "BackSketch-Lima.html"
    out.write_bytes(render(charts, notes).encode())
    print(out)


if __name__ == "__main__":
    build()
