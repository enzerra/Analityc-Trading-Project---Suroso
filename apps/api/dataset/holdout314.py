"""Unseen asset universe. Freeze before detector development and replay by input hashes."""

import argparse
import json

import httpx

from dataset import expand18 as ex
from dataset import labels18 as lab
from dataset.sample18 import CUT, ROOT
from dataset.sources import DAY, STOP, SUPPORT, download

REF = lab.RESEARCH / "holdout314"
PANELS = {
    "314": ((16, 24, 8, 12, 12, 24, 24, 12, 12), 48, 314018),
    "315": ((8, 16, 8, 8, 8, 16, 16, 8, 8), 32, 315018),
}


def paths(round_id):
    name = "holdout" + round_id
    return lab.RESEARCH / name, ROOT / ".local/datasets" / name


def series(hashes, client=None, round_id="314"):
    known = {"SOL", *SUPPORT, *lab.read(ex.REF / "inputs.json")}
    if round_id == "315":
        known.update(lab.read(REF / "inputs.json"))
    cache = ROOT / ".local" / ("holdout" + round_id)
    if known.intersection(hashes):
        raise ValueError("Asset already in pilot")
    for asset, checksum in sorted(hashes.items()):
        rows = download(client, cache, asset, DAY, CUT, STOP)
        yield asset, *ex.validate(asset, rows, checksum)


def sample(round_id="314"):
    ref, _ = paths(round_id)
    quota, n, seed = PANELS[round_id]
    return ex.select(
        [], series(lab.read(ref / "inputs.json"), round_id=round_id), quota, ("test",), n, seed
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["fetch", "blind", "pilot", "verify"])
    parser.add_argument("--panel", choices=PANELS, default="314")
    args = parser.parse_args()
    ref, out = paths(args.panel)
    tag = "holdout-" + args.panel
    if args.action == "fetch":
        with httpx.Client(timeout=20) as client:
            for asset, days, _ in series(lab.read(ref / "inputs.json"), client, args.panel):
                print(asset, len(days))
        return
    cases = sample(args.panel)
    if args.action == "blind":
        packet = lab.packet(cases, "pilot")
        lab.export(cases, out / "review")
        (out / "blind.json").write_text(json.dumps(packet), encoding="utf8")
        print(len(cases), packet["batch"])
        return
    y, states = lab.pilot(cases, ref / "pilot.json")
    if args.action == "pilot":
        lab.save(out / "pilot", cases, y, states, "pilot", version=tag)
    meta = lab.verify(out / "pilot", cases, y, states, "pilot", version=tag)
    print({k: v for k, v in meta.items() if k not in ("sha256", "rules")})


if __name__ == "__main__":
    main()
