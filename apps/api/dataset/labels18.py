"""Blind review and independent, per-pattern labels for the 18 supported chart patterns."""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from dataset.sample18 import ROOT, RULES, Case, sample

BASE = ROOT / ".local/datasets/labels18"
RESEARCH = ROOT / "research/labels18"
TEMPLATE = Path(__file__).with_name("labels18.html")
ROLES = ("A", "B", "pilot")


def digest(data):
    return sha256(
        json.dumps(data, allow_nan=False, separators=(",", ":"), sort_keys=True).encode()
    ).hexdigest()


def code(case: Case, role):
    return digest(["p18-01", role, case.asset, str(case.day), case.ask, case.x.tolist()])[:18]


def packet(cases, role):
    if role not in ROLES:
        raise ValueError("Unknown reviewer")
    blind = {}
    for case in cases:
        key = code(case, role)
        if key in blind:
            raise ValueError("Duplicate case")
        x = case.x
        blind[key] = {"x": np.round((x - x.min()) / np.ptp(x), 8).tolist(), "ask": case.ask}
    return {
        "role": role,
        "batch": digest([RULES, role, blind]),
        "cases": dict(sorted(blind.items())),
    }


def decode(cases, submission, role):
    expected = packet(cases, role)
    if submission.get("role") != role or submission.get("batch") != expected["batch"]:
        raise ValueError("Wrong reviewer or stale batch")
    entries = submission.get("answers")
    if not isinstance(entries, dict) or entries.keys() != expected["cases"].keys():
        raise ValueError("Missing or unknown case")
    y = np.full((len(cases), 18), -2, dtype=np.int8)
    for j, case in enumerate(cases):
        answer = entries[code(case, role)]
        if not isinstance(answer, str) or len(answer) != len(case.ask) or set(answer) - set("01?"):
            raise ValueError("Incomplete or invalid ballot")
        y[j, case.ask] = [int(v) if v != "?" else -1 for v in answer]
    return y


def consensus(cases, a, b):
    left = decode(cases, a, "A")
    right = decode(cases, b, "B")
    states = np.select(
        [left == -2, (left == -1) | (right == -1), left != right],
        ["unasked", "unsure", "conflict"],
        "agree",
    )
    return np.where(states == "agree", left, np.where(states == "unasked", -2, -1)).astype(
        "i1"
    ), states


def pilot(cases, path):
    y = decode(cases, read(path), "pilot")
    return y, np.select([y == -2, y == -1], ["unasked", "unsure"], "pilot")


def read(path):
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("Duplicate JSON key")
        return fields

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def render(path, payload):
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    path.write_text(TEMPLATE.read_text(encoding="utf8").replace("__DATA__", data), encoding="utf8")


def export(cases, folder):
    folder.mkdir(parents=True)
    for role in ROLES:
        render(folder / f"Penilai-{role}.html", packet(cases, role))


def arrays(cases, y, states):
    return {
        "asset": np.array([c.asset for c in cases]),
        "day": np.array([str(c.day) for c in cases]),
        "split": np.array([c.split for c in cases]),
        "group": np.array([c.group for c in cases]),
        "ohlc": np.stack([c.x for c in cases]),
        "fields": np.array(["open", "high", "low", "close"]),
        "rules": np.array(RULES),
        "y": y,
        "states": states,
    }


def summary(cases, y, states):
    rows = []
    for split in ("dev", "test"):
        for group in ("random", "challenge"):
            selected = np.array([c.group == group and c.split == split for c in cases])
            for k, name in enumerate(RULES):
                labels = y[selected, k]
                counts = [int((labels == v).sum()) for v in (1, 0, -1)]
                rows.append(
                    [split, group, name, *counts, int((states[selected, k] == "conflict").sum())]
                )
    return rows


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def tables(cases, y, states):
    labels = [["asset", "day_utc", "split", "group", "rule", "label", "status"]]
    for i, c in enumerate(cases):
        for k in c.ask:
            labels.append(
                [c.asset, str(c.day), c.split, c.group, RULES[k], int(y[i, k]), states[i, k]]
            )
    return {
        "labels.csv": labels,
        "counts.csv": [
            ["split", "group", "rule", "positive", "negative", "unresolved", "of_which_conflict"],
            *summary(cases, y, states),
        ],
    }


def save(folder, cases, y, states, source, *, version="labels18-01"):
    folder.mkdir(parents=True)
    np.savez_compressed(folder / "labels.npz", **arrays(cases, y, states))
    for name, rows in tables(cases, y, states).items():
        write_csv(folder / name, rows)
    meta = {
        "version": version,
        "source": source,
        "charts": len(cases),
        "asked": int((y != -2).sum()),
        "positive": int((y == 1).sum()),
        "negative": int((y == 0).sum()),
        "unresolved": int((y == -1).sum()),
        "batch": packet(cases, "pilot")["batch"],
        "rules": RULES,
        "sha256": {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(folder.iterdir())},
    }
    (folder / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")
    viewer = packet(cases, "pilot")
    viewer["mode"] = source
    for j, c in enumerate(cases):
        viewer["cases"][code(c, "pilot")].update(
            asset=c.asset,
            day=str(c.day),
            split=c.split,
            group=c.group,
            verdict=[int(y[j, k]) for k in c.ask],
            state=[str(states[j, k]) for k in c.ask],
        )
    render(folder / "Lihat.html", viewer)


def verify(folder, cases, y, states, source, *, version="labels18-01"):
    meta = read(folder / "manifest.json")
    with np.load(folder / "labels.npz", allow_pickle=False) as data:
        expected = arrays(cases, y, states)
        if set(data.files) != set(expected) or not all(
            np.array_equal(data[k], v) for k, v in expected.items()
        ):
            raise ValueError("Matrix mismatch")
    with TemporaryDirectory() as tmp:
        other = Path(tmp) / "check"
        save(other, cases, y, states, source, version=version)
        # The original archive may have been written on another NumPy version.
        original = read(other / "manifest.json")
        original["sha256"]["labels.npz"] = sha256((folder / "labels.npz").read_bytes()).hexdigest()
        if meta != original or any(
            (other / f).read_bytes() != (folder / f).read_bytes()
            for f in ("labels.csv", "counts.csv", "Lihat.html")
        ):
            raise ValueError("Wrong panel, answers or checksum")
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["export", "pilot", "merge", "verify"])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--pair", nargs=2, type=Path, metavar=("A", "B"))
    args = parser.parse_args()
    cases = sample()
    if args.action == "export":
        folder = args.out or BASE / "review"
        export(cases, folder)
        print(len(cases), "charts per reviewer", folder)
        return
    if args.action == "merge" and not args.pair or args.action == "pilot" and args.pair:
        parser.error("merge requires --pair A B, pilot takes no pair")
    if args.pair:
        source = "consensus"
        y, states = consensus(cases, *(read(p) for p in args.pair))
    else:
        source = "pilot"
        y, states = pilot(cases, RESEARCH / "pilot.json")
    folder = args.out or BASE / source
    if args.action != "verify":
        save(folder, cases, y, states, source)
    meta = verify(folder, cases, y, states, source)
    print(folder, {k: v for k, v in meta.items() if k not in ("sha256", "rules")})


if __name__ == "__main__":
    main()
