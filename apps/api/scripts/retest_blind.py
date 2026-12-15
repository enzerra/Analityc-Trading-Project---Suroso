"""Separate retrospective review of all v1/v2 hits and sampled misses. Never a release gate."""

import json
from datetime import UTC, datetime
from random import Random

from focus3.packet import rank
from focus3.retest_tight import classify
from focus3.shape_metrics import RETEST, paired
from focus3.shape_review import FIRST, prices, to_rows
from focus3.tight_review import verify_lock
from recognition316.inputs import DAY, day
from recognition316.metrics import save
from scripts.blind316 import DOC, consensus, decode, freeze, human_packet

from .retest_benchmark import DEST, MODELS, PANELS, exchange_rows
from .retest_live import LOCAL, candles

FOLDER = DEST / "historical-review"
VERSIONS = MODELS[1:]


def sample(venue, rows, rng):
    hits, others = [], []
    for i, c in enumerate(rows):
        if i < 37 or c.time - rows[i - 37].time != 37 * DAY or day(c.time) >= str(FIRST):
            continue
        w = rows[i - 37 : i + 1]
        outputs = classify(w, asof=c.time + DAY)
        signals = {v: z.state == "CONFIRMED" for v, z in zip(VERSIONS, outputs, strict=True)}
        if any(signals.values()):
            hits.append((w, signals))
        else:
            others.append((w, signals))
    # Sample equally many non-alerts. Half near a past range high, the rest at random.
    others.sort(key=lambda item: rank(item[0], "return"), reverse=True)
    n = len(hits) // 2
    chosen = hits + others[:n] + rng.sample(others[n:], len(hits) - n)
    return [
        {"day": day(w[-1].time), "cohort": venue, "bars": prices(w), "signals": signals}
        for w, signals in chosen
    ]


def build():
    rng = Random(316204)
    packet = []
    for venue in PANELS:
        if venue == "coingecko":
            rows = to_rows(candles(LOCAL, datetime.now(UTC).date()))
        else:
            rows = exchange_rows(LOCAL / "archive" / f"{venue.title()}_SOLUSD_d.csv")
        packet.extend(sample(venue, rows, rng))
    rng.shuffle(packet)
    return packet


def prepare(folder, packet):
    folder.mkdir(parents=True, exist_ok=True)
    freeze(folder / "private.json", packet)
    template = (DOC / "review.html").read_text(encoding="utf8")
    template = (
        template.replace(
            "Nilai konfirmasi pertama saat candle 38 ditutup.",
            "Nilai Bullish Retest pada penutupan candle 38. Jika valid, tandai dua puncak lalu "
            "breakout pada candle 31–37. Candle 38 harus menguji zona itu untuk pertama kali "
            "sesudah breakout dan ditutup di atasnya.",
        )
        .replace(
            "if(!row.reason ||",
            'if(row.status==="valid" && (row.pivots.length!==3 || row.pivots[2]<31 || '
            'row.pivots[2]>37)){el("note").textContent="Tandai dua puncak dan breakout 31–37." ;'
            "return;} if(!row.reason ||",
        )
        .replace(
            "if(unsaved() || !confirm",
            'if(!current().length){el("note").textContent="Simpan penilaian dahulu.";return;} '
            "if(unsaved() || !confirm",
        )
    )
    for person in "AB":
        payload = human_packet(packet, person) | {"patterns": [RETEST]}
        (folder / f"{person}.html").write_text(
            template.replace("/*PACKET*/", json.dumps(payload)), encoding="utf8"
        )


def score(folder, packet):
    reviews = []
    for person in "AB":
        file = folder / f"jawaban-{person}.json"
        sealed = folder / f"sealed-{person}.json"
        if not file.exists() and not sealed.exists():
            continue
        raw = json.loads((file if file.exists() else sealed).read_bytes())
        if (raw["source"], raw["reviewer"]) != ("human", person):
            raise ValueError("Wrong reviewer identity")
        decoded = decode(packet, raw)
        if len(decoded["labels"]) != len(packet) or any(
            a["pattern"] != RETEST
            or (
                a["status"] == "valid" and (len(a["pivots"]) != 3 or not 31 <= a["pivots"][2] <= 37)
            )
            for a in raw["answers"]
        ):
            raise ValueError("Complete every chart and mark two peaks and breakout for positives")
        freeze(sealed, raw)
        reviews.append(decoded)
    if len(reviews) < 2:
        return []
    votes = {r["id"]: int(r["status"] == "valid") for r in consensus(*reviews)["labels"]}
    scores = []
    for venue in sorted({p["cohort"] for p in packet}):
        charts = {i: p for i, p in enumerate(packet, 1) if p["cohort"] == venue}
        labels = {i: votes.get(i, -1) for i in charts}
        for version in VERSIONS:
            hits = {i: p["signals"][version] for i, p in charts.items()}
            scores.append(
                paired(venue, version, RETEST, labels, hits) | {"independent_result": "diagnostic"}
            )
    return scores


def main():
    verify_lock()
    packet = build()
    prepare(FOLDER, packet)
    scores = score(FOLDER, packet)
    if scores:
        save(FOLDER / "diagnostic.csv", scores)
    print(len(packet), "grafik historis |", "dinilai" if scores else "menunggu dua penilai", FOLDER)


if __name__ == "__main__":
    main()
