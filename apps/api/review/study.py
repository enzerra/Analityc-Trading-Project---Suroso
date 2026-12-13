"""Frozen T41 calendar, data and visual pilot. No engine calls in this module."""

import csv
import json
import os
from datetime import date
from hashlib import sha256
from pathlib import Path
from time import monotonic

from app.config import Settings
from app.market import CoinGecko, days, parse
from app.schemas import DAY
from review.panel import CHOICES, WIDTH, blind, consensus, freeze, verify, windows
from review.workbook import export, read

START = date(2020, 4, 10)
END = date(2021, 12, 31)
CHECKSUM = "4e2ef8a4810da1b9e72f13d6fd49f2c38160a75e6971a208ee84c068d47dc1ca"
PILOT = Path(__file__).with_name("pilot.csv")
PILOT_SHA = "9136caec829d40709be33970c6e02d9e5709c30e16603c93a9c27aace9d57ac8"
PANEL = days(START + (WIDTH - 1) * DAY, END)


def codes(reviewer):
    return blind(dict.fromkeys(PANEL), CHECKSUM, reviewer)


def pilot(path=PILOT):
    text = path.read_text(encoding="utf-8")
    if sha256(text.encode()).hexdigest() != PILOT_SHA:
        raise ValueError("Pilot checksum mismatch")
    key = codes("pilot")
    labels = {}
    for row in csv.DictReader(text.splitlines()):
        day = key[row["case_id"]]
        if (
            day.isoformat() != row["confirmation_date"]
            or row["label"] not in CHOICES
            or day in labels
        ):
            raise ValueError("Invalid pilot case")
        labels[day] = row["label"]
    if list(labels) != PANEL:
        raise ValueError("Pilot calendar mismatch")
    return labels


def merge(file_a, file_b):
    a = read(file_a, codes("A"), "A")
    b = read(file_b, codes("B"), "B")
    return a, b, consensus(a, b)


def cached_rows():
    if folder := os.getenv("BACKSKETCH_REVIEW_DIR"):
        files = sorted(Path(folder).glob("ohlc_*.json"))
        if not files:
            raise FileNotFoundError("No ohlc_*.json in BACKSKETCH_REVIEW_DIR")
        return [r for path in files for r in json.loads(path.read_text())]
    return None


def prepare(folder):
    rows = cached_rows()
    if rows is None:
        key = Settings().coingecko_api_key
        if not key:
            raise ValueError("Set COINGECKO_API_KEY or BACKSKETCH_REVIEW_DIR")
        fetch = CoinGecko(key.get_secret_value())
        rows = []
        for start in days(START, END)[::180]:
            rows.extend(fetch(start, min(END, start + 179 * DAY), monotonic() + 60))
    series = freeze(parse(rows, START, END))
    verify(series, CHECKSUM)
    panel = windows(series.bars)
    if list(panel) != PANEL:
        raise ValueError("Incomplete calendar")
    folder.mkdir(parents=True, exist_ok=True)
    paths = {r: folder / f"BackSketch-Review-{r}.xlsx" for r in "AB"}
    for path in paths.values():
        if path.exists():
            raise FileExistsError(path)
    for reviewer, path in paths.items():
        export(path, panel, codes(reviewer), reviewer)
