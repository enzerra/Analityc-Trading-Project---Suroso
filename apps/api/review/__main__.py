"""Operator commands for the private T41 visual review."""

from argparse import ArgumentParser
from pathlib import Path

from review.report import combine, predictions, summarize
from review.study import pilot, prepare


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    export = commands.add_parser(
        "export", help="create private workbooks (CoinGecko credits unless cached)"
    )
    export.add_argument("folder", type=Path)
    commands.add_parser("pilot", help="show frozen AI pilot metrics offline")
    merge = commands.add_parser("merge", help="combine two completed workbooks and score offline")
    for arg in ("file_a", "file_b", "output_csv"):
        merge.add_argument(arg, type=Path)
    args = parser.parse_args()
    if args.action == "export":
        prepare(args.folder)
    elif args.action == "pilot":
        summarize(pilot(), predictions())
    else:
        combine(args.file_a, args.file_b, args.output_csv)


if __name__ == "__main__":
    main()
