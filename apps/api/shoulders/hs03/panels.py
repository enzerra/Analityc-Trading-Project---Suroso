"""Pulihkan paket pilot yang sudah terbit. Cache OHLC selalu lokal."""

from datetime import UTC, datetime
from unittest.mock import patch

import numpy as np

from dataset import expand18 as expand
from dataset import holdout314 as hold
from dataset import labels18 as lab
from dataset import sample18 as base
from dataset.sources import (
    DAY,
    SOL_HOURLY,
    START,
    STOP,
    SUPPORT,
    Candle,
    aggregate_hours,
    coinbase,
    download,
    midnight,
)
from recognition316.inputs import transport

from ..detector import RULES
from ..replay import IDS

CACHE = base.ROOT / ".local/hs03"
OUT = base.ROOT / "research/shoulders/hs03"


def inputs(name):
    if name == "base":
        hashes = lab.read(base.MANIFEST)["inputs"]
        return {a: hashes[a] for a in ("SOL", *SUPPORT)}
    ref = {"v2": expand.REF, "holdout314": hold.REF}[name]
    return lab.read(ref / "inputs.json")


def daily(name, asset, checksum, client=None):
    if name == "base" and asset == "SOL":
        rows = download(client, CACHE / name, asset, 3600, SOL_HOURLY, STOP)
        if lab.digest(rows) != checksum:
            raise ValueError("Hash data per jam SOL berubah")
        candles = aggregate_hours(coinbase(rows, 3600), 24)
        return (
            asset,
            [datetime.fromtimestamp(b.time, UTC).date() for b in candles],
            np.array([[b.open, b.high, b.low, b.close] for b in candles], dtype=float),
        )
    start = base.CUT if name == "holdout314" else START
    rows = download(client, CACHE / name, asset, DAY, start, STOP)
    return asset, *expand.validate(asset, rows, checksum)


def series(name):
    for a, h in sorted(inputs(name).items()):
        yield daily(name, a, h)


def primary():
    # Gunakan sampler lama persis, hanya ganti pembaca arsip dengan seri harian.
    with patch.object(base, "series", lambda _: series("base")):
        return base.sample()


def v2():
    old = primary()
    new = expand.select(old, series("v2"), expand.QUOTA, ("dev", "test"), 8, 180315)
    expand.check_disjoint(old + new)
    return [(old, lab.RESEARCH), (new, expand.REF)]


def other():
    q, n, seed = hold.PANELS["314"]
    cases = expand.select([], series("holdout314"), q, ("test",), n, seed)
    return [(cases, hold.REF)]


def questions(cohorts, split):
    if split not in ("dev", "test") or tuple(base.RULES[k] for k in IDS) != RULES:
        raise ValueError("Split atau urutan tipe berbeda")
    for cases, ref in cohorts:
        submission = lab.read(ref / "pilot.json")
        packet = lab.packet(cases, "pilot")
        answers = submission["answers"]
        if (
            submission["role"] != "pilot"
            or submission["batch"] != packet["batch"]
            or answers.keys() != packet["cases"].keys()
        ):
            raise ValueError(f"Paket OHLC tidak cocok {ref.name}")
        for c in cases:
            if c.split != split or not set(IDS).issubset(c.ask):
                continue
            key = lab.code(c, "pilot")
            text = answers[key]
            if len(text) != len(c.ask) or set(text) - set("01?"):
                raise ValueError("Label pilot rusak")
            labels = {base.RULES[k]: {"0": 0, "1": 1, "?": -1}[text[c.ask.index(k)]] for k in IDS}
            yield key, c, labels


def chart(day, x):
    if x.shape != (base.WIDTH, 4):
        raise ValueError("Ukuran OHLC salah")
    bars = [
        Candle(midnight(day) + (i + 1 - len(x)) * DAY, *map(float, row), None)
        for i, row in enumerate(x)
    ]
    return transport(bars, DAY)
