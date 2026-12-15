"""Single-candle SOL/USD samples. No detector, predictions or returns in the ballots."""

import json
from datetime import UTC, date, datetime
from hashlib import sha256

from app.config import ROOT
from scripts.blind316 import digest
from scripts.retest_live import candles

OUT = ROOT / "research" / "pinbar"
LOCAL = ROOT / ".local" / "pinbar"
START = date(2020, 4, 10)
ARCHIVE = date(2022, 1, 1)
TEST = date(2026, 1, 1)
END = date(2026, 12, 14)
LABELS = {"B": (1, 0), "S": (0, 1), "-": (0, 0), "b": (-1, 0), "s": (0, -1), "?": (-1, -1)}


def history():
    bars = candles(ROOT / ".local" / "retest-sol", datetime.now(UTC).date())
    return [b for b in bars if START <= b.date <= END]


def sample(bars, split):
    lo, hi = {"dev": (START, date(2021, 12, 31)), "test": (TEST, END)}[split]
    part = [b for b in bars if lo <= b.date <= hi]
    if len({b.date for b in part}) != (hi - lo).days + 1 or len(part) != (hi - lo).days + 1:
        raise ValueError("Incomplete or repeated Pin Bar test dates")
    return sorted(part, key=lambda b: sha256(f"pin-sol-01/{b.date}".encode()).digest())


def fingerprint(part):
    return digest([[str(b.date), b.open, b.high, b.low, b.close] for b in part])


def tiles(part, folder):
    """Monochrome contact sheets with no prices, dates, outcomes or machine states."""
    from PIL import Image, ImageDraw, ImageFont

    folder.mkdir(exist_ok=True, parents=True)
    font = ImageFont.load_default(size=14)
    for offset in range(0, len(part), 96):
        block = part[offset : offset + 96]
        image = Image.new("RGB", (12 * 68, ((len(block) + 11) // 12) * 149), "white")
        pen = ImageDraw.Draw(image)
        for i, bar in enumerate(block):
            x, y = 34 + i % 12 * 68, i // 12 * 149
            pen.text((x, y + 10), str(i + offset + 1), font=font, fill="#556277", anchor="mm")
            pen.line((x - 33, y, x + 33, y), fill="#dde1e8")
            body, wick = geometry(bar)
            base = y + 24
            pen.line((x, base, x, base + 116), fill="#183248", width=2)
            top = base + round(wick * 116)
            bottom = base + round((wick + body) * 116)
            pen.rectangle((x - 10, top, x + 10, bottom), fill="#183248")
        image.save(folder / f"{offset // 96 + 1}.png")


def geometry(bar):
    span = bar.high - bar.low
    if not span:
        return 0, 0.5
    return abs(bar.open - bar.close) / span, (bar.high - max(bar.open, bar.close)) / span


def pilot(part, path):
    doc = json.loads(path.read_bytes())
    if doc["source"] != "ai" or doc["sample"] != fingerprint(part):
        raise ValueError("Wrong Pin Bar panel")
    votes = {}
    for code, ids in doc["codes"].items():
        if code not in LABELS or code == "-":
            raise ValueError("Invalid pilot code")
        for i in ids:
            if type(i) is not int or not 1 <= i <= len(part) or i in votes:
                raise ValueError("Repeated or unknown candle")
            votes[i] = code
    if doc["reviewed"] != len(part):
        raise ValueError("Pilot did not cover entire panel")
    return {b.date: LABELS[votes.get(i, "-")] for i, b in enumerate(part, 1)}
