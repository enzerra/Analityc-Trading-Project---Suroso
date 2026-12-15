"""Blind SOL/USD shape review. Run from apps/api with python -m scripts.blind316."""

import argparse
import base64
import hashlib
import io
import json
from datetime import date, timedelta
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from dataset.sample18 import RULES

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = ROOT / ".local/recognition316/blind"
DOC = ROOT / "research/recognition316/blind"
INPUT = ROOT / ".local/datasets/v4/coinbase_SOL_USD_1d/candles.npz"
DAY = timedelta(days=1)
WIDTH = 38


def sample(file=INPUT):
    """Sample eligible endpoints, never filling gaps. Timestamp is exclusive close."""
    with np.load(file, allow_pickle=False) as data:
        closes = data["close_at"].tolist()
        if closes != sorted(set(closes)) or any(not t.endswith("T00:00:00Z") for t in closes):
            raise ValueError("Expected ordered, unique UTC midnights")
        values = np.column_stack([data[k] for k in ("open", "high", "low", "close", "volume")])
    rows = {}
    for stamp, vals in zip(closes, values, strict=True):
        op, hi, lo, cl, vol = vals
        if not np.isfinite(vals).all() or not (
            0 < lo <= min(op, cl) <= max(op, cl) <= hi and vol > 0
        ):
            raise ValueError(f"Invalid bar at {stamp}")
        day = date.fromisoformat(stamp[:10]) - DAY
        rows[day] = vals[:4].tolist()
    block = [date(2026, 11, 1) + i * DAY for i in range(30)]
    pool = [
        d
        for d in rows
        if date(2026, 6, 1) <= d <= block[0] - WIDTH * DAY
        and all(d - i * DAY in rows for i in range(WIDTH))
    ]
    chosen = sorted(Random(316).sample(pool, 30))
    return [
        {
            "id": i,
            "day": str(d),
            "cohort": "random" if i <= 30 else "chronological",
            "bars": [rows[d - j * DAY] for j in reversed(range(WIDTH))],
        }
        for i, d in enumerate(chosen + block, 1)
    ]


def digest(packet):
    return hashlib.sha256(json.dumps(packet, sort_keys=True, allow_nan=False).encode()).hexdigest()


def chart(bars):
    """Blind candles and aligned close line. Display prices rebased to first open."""
    values = np.array(bars) * 100 / bars[0][0]
    lo, hi = values.min(), values.max()

    def y(p):
        return round(200 * (hi - p) / (hi - lo or 1))

    image = Image.new("RGB", (760, 395), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=13)
    points = []
    for i, (op, high, low, close) in enumerate(values):
        x = 20 * i + 10
        draw.line((x, 8, x, 333), "#e7edf1")
        color = "#007665" if close >= op else "#b33c36"
        draw.line((x, y(high) + 8, x, y(low) + 8), color, width=2)
        draw.rectangle(
            (x - 6, y(max(op, close)) + 8, x + 6, y(min(op, close)) + 8),
            fill="white" if close >= op else color,
            outline=color,
            width=2,
        )
        draw.text((x, 342), str(i + 1), font=font, fill="#0c3345", anchor="mm")
        points.append((x, 223 + round(y(close) * 0.53)))
    draw.line(points, "#1e4f94", width=2)
    for x, yp in points:
        draw.ellipse((x - 2, yp - 2, x + 2, yp + 2), "#163467")
    for i in [36, 37]:
        nums = "    ".join(f"{k} {v:.4f}" for k, v in zip("OHLC", values[i], strict=True))
        draw.text((10, 355 + (i - 36) * 18), f"#{i + 1}    {nums}", fill="#0c3345", font=font)
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


def decode(packet, form):
    source, reviewer = form["source"], form["reviewer"]
    if (source, reviewer) not in {("human", "A"), ("human", "B"), ("ai", "pilot")} or form[
        "packet_sha256"
    ] != digest(packet):
        raise ValueError("Wrong reviewer or packet")
    seen = set()
    labels = []
    for answer in form["answers"]:
        i, name, status = answer["id"], answer["pattern"], answer["status"]
        marks, start, reason = answer["pivots"], answer["start"], answer["reason"]
        if (
            type(i) is not int
            or not 1 <= i <= len(packet)
            or name not in RULES
            or (i, name) in seen
            or status not in ("valid", "invalid", "uncertain")
            or not isinstance(reason, str)
            or not reason.strip()
            or type(start) is not int
            or not 1 <= start <= WIDTH
            or not isinstance(marks, list)
            or any(type(m) is not int or not start <= m <= WIDTH for m in marks)
            or marks != sorted(set(marks))
            or (status == "valid" and not marks)
        ):
            raise ValueError(f"Check answer {i}, {name}")
        seen.add((i, name))
        item = packet[i - 1]
        d = date.fromisoformat(item["day"])
        labels.append(
            {
                "id": i,
                "cohort": item["cohort"],
                "day": str(d),
                "pattern": name,
                "status": status,
                "start": str(d - (WIDTH - start) * DAY),
                "end": str(d),
                "pivots": [str(d - (WIDTH - m) * DAY) for m in marks],
                "confirmed_at": f"{d + DAY}T00:00:00Z" if status == "valid" else None,
                "reason": reason,
            }
        )
    return {
        "source": source,
        "reviewer": reviewer,
        "packet_sha256": form["packet_sha256"],
        "labels": labels,
    }


def consensus(a, b):
    if (
        a["source"] != "human"
        or b["source"] != "human"
        or {a["reviewer"], b["reviewer"]} != {"A", "B"}
        or a["packet_sha256"] != b["packet_sha256"]
    ):
        raise ValueError("Expected A and B for the same packet")
    other = {(r["id"], r["pattern"]): r for r in b["labels"]}
    labels = []
    for r in a["labels"]:
        s = other.get((r["id"], r["pattern"]))
        if s and r["status"] == s["status"] != "uncertain":
            vote = {k: r[k] for k in ("id", "day", "pattern", "status", "cohort", "confirmed_at")}
            vote["evidence"] = {a["reviewer"]: r, b["reviewer"]: s}
            labels.append(vote)
    return {
        "source": "human",
        "reviewer": "consensus",
        "packet_sha256": a["packet_sha256"],
        "labels": labels,
    }


# Each "-" is an explicit rejection of the corresponding criterion, recorded during review.
REJECTIONS = (
    "Tidak ada W/M dengan penembusan pertama titik tengah pada D.",
    "Kepala dan bahu dengan penembusan garis leher pada D tidak terlihat.",
    "Tidak terlihat pengujian ulang zona yang bertahan dan penutupan kembali di sisi asal.",
    "Tidak terlihat penutupan pertama di luar dua ekstrem terpisah yang selevel.",
    "Tidak terlihat uji balik pertama yang bertahan setelah penembusan sepekan ini.",
    "Tidak tampak penembusan sisi datar dari rentang yang menyempit.",
    "Tidak ada tiga ekstrem sebanding dan penembusan dua pemisah pada D.",
    "Pergantian warna, konteks, dan cakupan dua badan tidak terpenuhi bersamaan.",
    "Proporsi sumbu dan badan pendek yang terlihat tidak terpenuhi untuk arah ini.",
)


def pilot(packet, ballot):
    answers = []
    for i, (marks, *details) in enumerate(ballot["votes"], 1):
        if (
            set(marks) - set("+-?")
            or len(marks) != len(RULES)
            or len(details) != len(marks.replace("-", ""))
        ):
            raise ValueError(f"Missing or ambiguous vote at chart {i}")
        evidence = iter(details)
        for j, (name, mark) in enumerate(zip(RULES, marks, strict=True)):
            if mark == "-":
                start, pivots, reason = 1, [], REJECTIONS[j // 2]
            else:
                indices, reason = next(evidence).split("|", 1)
                pivots = list(map(int, indices.split()))
                start = pivots[0]
            answers.append(
                {
                    "id": i,
                    "pattern": name,
                    "status": {"+": "valid", "-": "invalid", "?": "uncertain"}[mark],
                    "start": start,
                    "pivots": pivots,
                    "reason": reason,
                }
            )
    if len(ballot["votes"]) != len(packet) or ballot["source"] != "ai":
        raise ValueError("Incomplete pilot or wrong source")
    return decode(packet, ballot | {"answers": answers})


def freeze(file, result):
    content = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode() + b"\n"
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(content)
    if file.read_bytes() != content:
        raise ValueError(f"Refusing to replace frozen labels in {file}")
    return hashlib.sha256(content).hexdigest()


def human_packet(packet, reviewer):
    return {
        "reviewer": reviewer,
        "packet_sha256": digest(packet),
        "charts": [base64.b64encode(chart(item["bars"])).decode() for item in packet],
        "patterns": RULES,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("prepare")
    commands.add_parser("pilot")
    commands.add_parser("lock").add_argument("file", type=Path)
    commands.add_parser("consensus")
    args = cli.parse_args()
    PRIVATE.mkdir(parents=True, exist_ok=True)
    packet = sample()
    print("Packet", digest(packet))
    if args.action == "prepare":
        template = (DOC / "review.html").read_text(encoding="utf-8")
        for reviewer in ("A", "B"):
            payload = human_packet(packet, reviewer)
            out = PRIVATE / f"{reviewer}.html"
            out.write_text(template.replace("/*PACKET*/", json.dumps(payload)), encoding="utf-8")
            print(out)
    elif args.action == "pilot":
        ballot = json.loads((DOC / "pilot.json").read_bytes())
        print(freeze(DOC / "ai.json", pilot(packet, ballot)))
    elif args.action == "lock":
        form = json.loads(args.file.read_bytes())
        result = decode(packet, form)
        if result["source"] != "human":
            raise ValueError("Human ballot required")
        print(freeze(PRIVATE / f"human-{result['reviewer']}.json", result))
    else:
        a, b = [json.loads((PRIVATE / f"human-{r}.json").read_bytes()) for r in ("A", "B")]
        if a["packet_sha256"] != digest(packet):
            raise ValueError("Packet has changed")
        print(freeze(PRIVATE / "consensus.json", consensus(a, b)))


if __name__ == "__main__":
    main()
