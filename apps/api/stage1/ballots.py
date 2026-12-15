"""Load frozen AI votes. Human ballots have an independent path and cannot enter fitting."""

import argparse
import csv
import hashlib
import io
import json
from datetime import date
from pathlib import Path

from dataset.sources import DAY, Candle, midnight
from recognition316.zone_review import votes as zone_votes
from scripts.blind316 import consensus, decode, freeze, human_packet

from .engine import KEYS
from .panels import DIR, NAMES, PRIVATE, agree, checked, parse


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_tsv(raw, count, size=180, keep=None):
    data = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter="\t")
    cols = ["s", "r", "up", "down", "test"][-count:]
    if count not in (3, 5) or data.fieldnames != ["id", *cols, "note"]:
        raise ValueError("Unexpected schema")
    seen = set()
    votes = {}
    for row in data:
        i = int(row["id"])
        if i in seen or None in row or not (row["note"] or "").strip():
            raise ValueError(f"Invalid row {i}")
        seen.add(i)
        if keep is not None and i not in keep:
            continue
        try:
            votes[i] = {
                k: (*parse(row[c], k - 4), row["note"])
                for k, c in zip(KEYS[-count:], cols, strict=True)
            }
        except ValueError as e:
            raise ValueError(f"Malformed vote at {i}") from e
    if seen != set(range(1, size + 1)):
        raise ValueError("Incomplete review")
    return votes


def frozen(reviewer, ids):
    file = DIR / f"{reviewer}.tsv"
    if sha(file) != json.loads((DIR / "sealed.json").read_bytes())[reviewer]:
        raise ValueError(f"Changed ballot {reviewer}")
    return read_tsv(file.read_bytes(), 5 if reviewer in "RS" else 3, keep=ids)


def old_votes():
    """Read original sealed votes, never the prior model's predictions."""
    result = {}
    folder = DIR.parent / "recognition316/zones"
    for manifest, seal, pair in [("manifest", "sealed", "MN"), ("check", "sealed-check", "PQ")]:
        records = json.loads((folder / f"{manifest}.json").read_bytes())
        hashes = json.loads((folder / f"{seal}.json").read_bytes())
        for name in pair:
            if sha(folder / f"{name}.tsv") != hashes[name]:
                raise ValueError("Changed zone ballot")
        forms = [zone_votes(name, len(records)) for name in pair]
        for r in records:
            for j in (0, 1):
                key = (r["day"], 4 + j)
                if key in result:
                    raise ValueError("Duplicate audit day")
                values = [form[r["id"]][j] for form in forms]
                result[key] = tuple(
                    ({"?": -1, "N": 0, "Y": 1}[symbol], points, note)
                    for symbol, points, note in values
                )
    return result


def candles(r):
    t = midnight(date.fromisoformat(r["day"]))
    return [Candle(t + (i - 37) * DAY, *v, None) for i, v in enumerate(r["bars"])]


def panel(name, folds):
    if name not in ("new", "audit"):
        raise ValueError("Unknown panel")
    charts = [r for r in checked(name) if r["fold"] in folds]
    ids = {r["id"] for r in charts}
    if not ids:
        raise ValueError("Empty panel")
    a, b = [frozen(reviewer, ids) for reviewer in ("RS" if name == "new" else "TU")]
    old = old_votes() if name == "audit" else {}
    for r in charts:
        i = r["id"]
        votes = {k: (a[i][k], b[i][k]) if k in a[i] else old[r["day"], k] for k in KEYS}
        r.update(
            rows=candles(r),
            votes=votes,
            truth={k: agree(x[0], y[0]) for k, (x, y) in votes.items()},
        )
    return charts


def human_vote(packet, form):
    decoded = decode(packet, form)
    if decoded["source"] != "human":
        raise ValueError("Human reviewer required")
    for row in form["answers"]:
        status = {"valid": "Y", "invalid": "N", "uncertain": "?"}[row["status"]]
        parse(status + ":" + ",".join(map(str, row["pivots"])), NAMES.index(row["pattern"]))
    return decoded


def human_forms(packet, folder):
    template = (DIR.parent / "recognition316/blind/review.html").read_text(encoding="utf8")
    template = "\n".join(
        line
        for line in template.splitlines()
        if "<li>" not in line or "<li>Pantulan" in line or "<li>Retest" in line
    )
    template = template.replace(
        "Untuk pola satu candle gunakan 38.",
        "Acuan hanya 1–37. Pantulan minimal satu titik, tembus dua, retest dua puncak dan bar tembus 31–37.",
    )
    template = template.replace("p>38", "p>37").replace(
        'row.status==="valid" && !row.pivots.length',
        'row.status==="valid" && (row.pivots.length<[1,1,2,2,3][selected] || (selected===4 && row.pivots.at(-1)<31))',
    )
    payload = human_packet(packet, "A") | {"patterns": NAMES}
    for user in ("A", "B"):
        payload["reviewer"] = user
        (folder / f"{user}.html").write_text(
            template.replace("/*PACKET*/", json.dumps(payload)), encoding="utf8"
        )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare", "lock", "consensus"))
    cli.add_argument("file", type=Path, nargs="?")
    args = cli.parse_args()
    packet = [r | {"cohort": r["fold"]} for r in checked("new")]
    folder = PRIVATE / "human"
    folder.mkdir(exist_ok=True, parents=True)
    if args.action == "prepare":
        human_forms(packet, folder)
    elif args.action == "lock" and args.file:
        form = json.loads(args.file.read_bytes())
        human_vote(packet, form)
        print(freeze(folder / f"{form['reviewer']}.json", form))
    elif args.action == "consensus":
        print(
            freeze(
                folder / "consensus.json",
                consensus(
                    *(
                        human_vote(packet, json.loads((folder / f"{a}.json").read_bytes()))
                        for a in "AB"
                    )
                ),
            )
        )
    else:
        cli.error("lock requires a file")
