"""Skor konsensus pada daftar kasus anonim yang telah dikunci koordinator."""

import argparse
import csv
import json
from pathlib import Path

from .detector import RULES
from .study import scores


def votes(rows):
    result = {}
    reviewers = set()
    for r in rows:
        key = r["case_id"].strip(), r["rule"]
        reviewer = r["reviewer"].strip()
        if not reviewer or key in result or not key[0] or key[1] not in RULES:
            raise ValueError("Identitas, aturan, atau kasus tidak valid")
        reviewers.add(reviewer)
        label = r["label"]
        if label not in ("Y", "N", "?"):
            raise ValueError("Label harus Y / N / ?")
        if label == "Y":
            points = [int(r[f"p{i}"]) for i in range(1, 6)]
            if sorted(set(points)) != points or points[0] < 1 or points[-1] >= 38:
                raise ValueError("Periksa kelima titik sebelum D")
        result[key] = label
    if len(reviewers) != 1:
        raise ValueError("Perlu tepat satu penilai per berkas")
    return reviewers.pop(), result


def grade(a, b, decisions):
    aid, left = votes(a)
    bid, right = votes(b)
    predictions = {}
    for r in decisions:
        key = r["case_id"].strip(), r["rule"]
        if key in predictions or r["detected"] not in ("0", "1"):
            raise ValueError("Prediksi tidak valid atau ganda")
        predictions[key] = int(r["detected"])
    expected = {(i, r) for i, _ in predictions for r in RULES}
    if (
        aid == bid
        or not expected
        or not left.keys() == right.keys() == predictions.keys() == expected
    ):
        raise ValueError("Butuh dua penilai dan cakupan lengkap untuk dua pola")
    out = []
    for rule in RULES:
        keys = [k for k in predictions if k[1] == rule]
        agreed = [k for k in keys if left[k] == right[k] != "?"]
        uncertain = sum("?" in (left[k], right[k]) for k in keys)
        metrics = scores([(int(left[k] == "Y"), predictions[k]) for k in agreed])
        out.append(
            {
                "rule": rule,
                "reviewed": len(keys),
                "agreed": len(agreed),
                "unsure": uncertain,
                "disagree": len(keys) - len(agreed) - uncertain,
                **metrics,
                "independence": "Perlu audit sumber dan periode secara terpisah.",
            }
        )
    return out


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", nargs=3, type=Path, help="label A, label B, prediksi")
    print(json.dumps(grade(*(read(p) for p in cli.parse_args().files)), indent=2))
