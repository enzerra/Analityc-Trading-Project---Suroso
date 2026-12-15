"""Pilih dari panel validasi. Tidak membaca data pasar selama pemilihan."""

import csv
import hashlib
import json
from pathlib import Path
from time import perf_counter

from market import ROOT
from v02.panels import choose, measure, tables

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "results"
OUT = HERE / "results"
PRIVATE = ROOT / ".local" / "hybrid-02"
LOCK = OUT / "selection.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open("w", encoding="utf8", newline="") as file:
        w = csv.DictWriter(file, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def as_json(value):
    return json.dumps(
        value, sort_keys=True, allow_nan=False, ensure_ascii=True, separators=(",", ":")
    )


def verify():
    old_manifest = OLD / "manifest.json"
    assert (
        digest(old_manifest)
        == "063ab59b480c338b4bce4e5aa539b52457ee77ffdcef06248c2d8f047998ea6e"
    )
    meta = json.loads(old_manifest.read_bytes())
    for path, sha in meta["source_hashes"].items():
        assert digest(ROOT / path) == sha, path
    for filename, sha in meta["run"]["hashes"].items():
        assert digest(OLD / filename) == sha, filename
    return {
        p.name: digest(p)
        for p in [
            HERE / "PROTOCOL.md",
            HERE / "selection.py",
            HERE / "panels.py",
            HERE / "freeze.py",
            old_manifest,
        ]
    }


def evaluate_panel(name):
    PRIVATE.mkdir(parents=True, exist_ok=True)
    path = PRIVATE / f"{name}.jsonl"
    with path.open("w", encoding="ascii", newline="\n") as file:
        data, fingerprint = measure(name, lambda r: file.write(as_json(r) + "\n"))
    table, detail = tables(data)
    write(name + ".csv", table)
    write(name + "_cases.csv", data)
    write(name + "_groups.csv", detail)
    return data, table, {"labels_and_data": fingerprint, "decisions": digest(path)}


def validate():
    hashes = verify()
    start = perf_counter()
    _data, stats, checks = evaluate_panel("validation")
    winner = choose(stats)
    lock = {
        "version": "pilot-0.2",
        "selected": winner,
        "sources": hashes,
        "seed": 90210,
        "validation": checks,
        "table_sha256": digest(OUT / "validation.csv"),
    }
    if LOCK.exists():
        assert lock == json.loads(LOCK.read_bytes()), "frozen selection changed"
    else:
        LOCK.write_text(as_json(lock) + "\n", encoding="utf8")
    print("Selection:", winner, "seconds", round(perf_counter() - start, 2))
    return lock


def frozen():
    lock = json.loads(LOCK.read_bytes())
    assert (
        verify() == lock["sources"]
        and digest(OUT / "validation.csv") == lock["table_sha256"]
    )
    return lock


if __name__ == "__main__":
    validate()
