"""Independent, blind, local annotation. No reviewer sees dates, scores, or targets."""

import json
from datetime import date
from hashlib import sha256
from pathlib import Path

import numpy as np

from dataset.build import PRIVATE, label_matrix, verify_output
from review.panel import CHOICES, RULES, blind, consensus

PACKETS = PRIVATE / "v4-review"


def packet(charts, checksum, reviewer):
    codes = blind(charts, checksum, reviewer)
    return {
        "reviewer": reviewer,
        "batch": sha256(f"v4/{checksum}/{reviewer}".encode()).hexdigest()[:20],
        "cases": {key: charts[d] for key, d in codes.items()},
    }


def answers(payload, charts, checksum, reviewer):
    expected = packet(charts, checksum, reviewer)
    if payload["reviewer"] != reviewer or payload["batch"] != expected["batch"]:
        raise ValueError("Wrong reviewer or batch")
    picks = payload["answers"]
    codes = blind(charts, checksum, reviewer)
    if (
        not isinstance(picks, dict)
        or picks.keys() - codes.keys()
        or set(picks.values()) - set(CHOICES)
    ):
        raise ValueError("Invalid case ID or answer")
    return {day: picks.get(code, "?") for code, day in codes.items()}


def combine(charts, checksum, a, b):
    labels = consensus(answers(a, charts, checksum, "A"), answers(b, charts, checksum, "B"))
    return label_matrix(list(charts), labels, {})


def load_charts(folder):
    meta = verify_output(folder)
    with np.load(folder / "sol_patterns.npz", allow_pickle=False) as panel:
        charts = {
            date.fromisoformat(d): [round(float(x), 6) for x in row]
            for d, row in zip(panel["day"], panel["x17"], strict=True)
        }
    return charts, meta["sha256"]["sol_patterns.npz"]


def export(folder, destination=PACKETS):
    charts, checksum = load_charts(folder)
    template = Path(__file__).with_name("review.html").read_text(encoding="utf-8")
    destination.mkdir(parents=True)
    for role in ("A", "B"):
        data = json.dumps(packet(charts, checksum, role), separators=(",", ":"))
        (destination / f"Penilai-{role}.html").write_text(
            template.replace("__CASES__", data), encoding="utf-8"
        )
    print(len(charts), "cases for each reviewer", destination)


def merge(folder, a, b, outfile):
    charts, checksum = load_charts(folder)
    labels = combine(charts, checksum, json.loads(a.read_bytes()), json.loads(b.read_bytes()))
    with outfile.open("xb") as f:
        np.savez_compressed(
            f,
            day=np.array(list(map(str, charts))),
            columns=np.array(list(RULES)),
            y=labels,
            source=checksum,
        )
    print(int((labels[:, 0] != -1).sum()), "clear agreements of", len(labels))
