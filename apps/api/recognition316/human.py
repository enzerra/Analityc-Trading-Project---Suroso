"""Score human agreement separately using the original immutable scan outputs."""

import json

from scripts.blind316 import PRIVATE, consensus, digest, sample

from .evaluate import compare
from .fit import load_csv
from .inputs import LOCAL
from .metrics import save


def relabel(rows, review):
    if review["source"] != "human" or review["reviewer"] != "consensus":
        raise ValueError("Only two-reviewer consensus is eligible")
    votes = {
        (r["day"], r["pattern"]): {"valid": 1, "invalid": 0}[r["status"]] for r in review["labels"]
    }
    if len(votes) != len(review["labels"]):
        raise ValueError("Non-unique consensus")
    result = []
    for r in rows:
        y = votes.pop((r["date"], r["rule"]), -1)
        result.append(
            r | {"label": y, "baseline": int(r["baseline"]), "candidate": int(r["candidate"])}
        )
    if votes:
        raise ValueError("No paired decision for consensus")
    return result


def main():
    review = json.loads((PRIVATE / "consensus.json").read_bytes())
    ballots = [json.loads((PRIVATE / f"human-{x}.json").read_bytes()) for x in ("A", "B")]
    if review != consensus(*ballots) or review["packet_sha256"] != digest(sample()):
        raise ValueError("Different ballots or packet")
    rows = load_csv(LOCAL / "decisions.csv")
    metrics = []
    pairs = []
    for span in ("38", "continuous"):
        cells = relabel([r for r in rows if r["panel"] == "SOL-" + span], review)
        if len(cells) != 1080:
            raise ValueError("Incomplete original scan")
        for group in ("all", "chronological", "random"):
            selected = [r for r in cells if group == "all" or group == r["group"]]
            m, p = compare("human-" + span + "-" + group, selected, group == "chronological")
            metrics.extend(m)
            pairs.extend(p)
    save(PRIVATE / "metrics-human.csv", metrics)
    save(PRIVATE / "pairs-human.csv", pairs)


if __name__ == "__main__":
    main()
