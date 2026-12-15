"""Adapter detector untuk demo lokal. Gunakan profil yang dibekukan, tanpa kalibrasi."""

import itertools
import json
from pathlib import Path

from geometry import template
from v03.core import Config
from v04.complex import Options
from v04.core import Variant
from v04c.engine import detect

HERE = Path(__file__).parent


def parameters():
    def load(name, field):
        return json.loads((HERE / name).read_bytes())[field]

    base = load("v03/results/frozen.json", "parameters")
    base["weights"] = tuple(base["weights"])
    variant = load("v04/results/chosen.json", "config")
    options = load("v04/results/chosen_b.json", "options")
    return Config(**base), Variant(**variant), Options(**options)


def search(points, closes, runs):
    if not 5 <= len(points) <= 512:
        raise ValueError("Gunakan 5 hingga 512 titik.")
    x, y = zip(*points, strict=True)
    if any(b <= a for a, b in itertools.pairwise(x)) or max(y) == min(y):
        raise ValueError("Gambar dari kiri ke kanan dengan tinggi yang bervariasi.")
    tpl = template(y, x, screen=True)
    count = len(tpl[2])
    hits, journal = detect(closes, runs, "custom", *parameters(), template=tpl)
    return {
        "profile": "0.4c" if count == 9 else "0.4",
        "boundaries": count,
        "candidates": len(journal),
        "hits": [
            {
                "start": r["start"],
                "end": r["d"],
                "q": r["adjusted"],
                "pip": r["p"],
                "structure": r["s"],
                "score": r["score"],
                "support": r["support"],
            }
            for r in hits
        ],
    }
