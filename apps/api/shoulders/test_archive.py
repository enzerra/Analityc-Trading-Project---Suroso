"""Check published inputs on every clone and the private Coinbase file when present."""

import json

import pytest

from app.config import ROOT

from .study import OUT, digest

PRIVATE = ".local/zec-to-sol/coinbase/metadata.json"


@pytest.mark.parametrize("version", ["hs03", "hs04", "hs05", "hs06"])
def test_published_archive(version):
    proof = json.loads((OUT / version / "proof.json").read_bytes())
    assert PRIVATE in proof["sources"]
    for path, expected in (proof["sources"] | proof["outputs"]).items():
        if path != PRIVATE:
            assert digest(ROOT / path) == expected, path


def test_coinbase_archive():
    hashes = {
        json.loads((OUT / version / "proof.json").read_bytes())["sources"][PRIVATE]
        for version in ("hs03", "hs04", "hs05", "hs06")
    }
    assert len(hashes) == 1
    path = ROOT / PRIVATE
    if not path.exists():
        pytest.skip(f"Arsip privat Coinbase belum tersedia di {PRIVATE}")
    assert hashes == {digest(path)}
