"""Private BackSketch research data. Only fetch contacts a provider."""

from argparse import ArgumentParser
from pathlib import Path

from dataset.annotation import PACKETS, export, merge
from dataset.build import DEST, build, verify_output
from dataset.sources import fetch


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=DEST)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("fetch", "build", "verify"):
        commands.add_parser(action)
    review = commands.add_parser("review")
    review.add_argument("--out", type=Path, default=PACKETS)
    join = commands.add_parser("merge")
    for key in ("a", "b", "output"):
        join.add_argument(key, type=Path)
    args = parser.parse_args()
    if args.action == "fetch":
        fetch()
    elif args.action == "review":
        export(args.folder, args.out)
    elif args.action == "merge":
        merge(args.folder, args.a, args.b, args.output)
    else:
        meta = build(args.folder) if args.action == "build" else verify_output(args.folder)
        print(args.folder, meta["version"], len(meta["sha256"]), "files verified")
        for name, stats in meta["series"].items():
            print(
                name,
                stats["candles"],
                "candles",
                stats["examples"],
                "rows",
                stats["labels"]["14d"]["ok"],
                "D+14",
            )


if __name__ == "__main__":
    main()
