"""Reconcile the frozen 3.1.2 omission review with 3.1.3 on identical daily bars."""

import argparse
import csv
import json
from pathlib import Path

from scripts.methods_demo import TEMPLATE, require
from scripts.omission_reference import FAMILIES, search
from scripts.validate_all import fixed_index

DOCS = Path(__file__).resolve().parents[3] / "docs"


def parameters(item):
    config = dict(item["config"])
    if "rule_profile" in config:
        config["rule_profile"] = {
            k: v for k, v in config["rule_profile"].items() if k != "revision"
        }
    return item["rules"], config


def rejected_evidence(rule, bars, ref):
    """Draw the proposed pivots for the three excluded cases without inventing a detection."""
    kinds = {
        "double_bottom": ["close"] * 3,
        "ascending_triangle": ["low", "high"] * 2,
        "triple_top": ["high", "low"] * 2 + ["high"],
    }[rule]
    pivots = [
        {"date": bars[i]["date"], "price": bars[i][field]}
        for i, field in zip(ref["indices"], kinds, strict=True)
    ]
    ev = {"pivots": pivots, "neckline": []}
    if "zone" in ref:
        lo, hi = ref["zone"]
        ev.update(rule=rule, zone={"lower": lo, "upper": hi, "center": (lo + hi) / 2})
    if rule.endswith("triangle"):
        for p, kind in zip(pivots, ["trough", "peak"] * 2, strict=True):
            p["kind"] = kind
    else:
        level = min(p["price"] for p in pivots[1::2])
        ev["neckline"] = [
            {"date": day, "price": level} for day in (pivots[1]["date"], bars[-1]["date"])
        ]
    return ev


def audit_cases(before, after, votes):
    require(
        before["hash"] == after["hash"] and before["bars"] == after["bars"], "Data harga berbeda"
    )
    horizons = [r["horizon"] for r in before["reports"]]
    require(sorted(horizons) == [7, 14, 30], "Horizon tidak lengkap")
    for a, b in zip(before["reports"], after["reports"], strict=True):
        require(
            a["horizon"] == b["horizon"]
            and a["dataset_hash"] == b["dataset_hash"] == before["hash"]
            and [parameters(it) for it in a["items"]] == [parameters(it) for it in b["items"]]
            and [tuple(it["rules"][side] for side in ("bullish", "bearish")) for it in a["items"]]
            == [f[:2] for f in FAMILIES],
            "Parameter pengujian berbeda",
        )
    old = fixed_index(before, "3.1.2")
    current = fixed_index(after, "3.1.3")
    require(old.keys() <= current.keys(), "Ada sinyal lama yang hilang")
    for key, m in old.items():
        require(
            all(
                m[k] == current[key][k]
                for k in ("direction", "score", "evidence", "start_date", "confirmation_price")
            ),
            f"Bukti lama berubah {key}",
        )
    bars = before["bars"]
    raw, streak = search(bars)
    refs = {(rule, bars[i]["date"]): (i, ref) for (rule, i), ref in raw.items()}
    require(old.keys() <= refs.keys(), "Pencarian pembanding melewatkan sinyal awal")
    reviews = {(v["aturan"], v["tanggal"]): v for v in votes}
    require(
        len(reviews) == len(votes) and reviews.keys() == refs.keys() - old.keys(),
        "Daftar tinjauan tidak lengkap atau ganda",
    )
    accepted = {k for k, v in reviews.items() if v["penilaian"] == "valid"}
    require(
        accepted == current.keys() - old.keys(), "Deteksi baru berbeda dari penilaian, tinjau ulang"
    )
    samples = []
    for key, v in reviews.items():
        rule, day = key
        i, ref = refs[key]
        require(
            v["penilaian"] in ("valid", "ragu", "tolak") and int(v["nomor"]) == len(samples) + 1,
            "Penilaian tidak dikenal",
        )
        if key in accepted:
            ev = current[key]["evidence"]
            require(
                [p["date"] for p in ev["pivots"]] == [bars[j]["date"] for j in ref["indices"]],
                f"Pivot berubah {key}",
            )
            if "zone" in ref:
                require(
                    all(
                        abs(ev["zone"][k] - p) < 1e-8
                        for k, p in zip(("lower", "upper"), ref["zone"], strict=True)
                    ),
                    f"Zona berubah {key}",
                )
            if "breakout" in ref:
                require(
                    ev["breakout_date"] == bars[ref["breakout"]]["date"],
                    f"Tanggal tembus berbeda {key}",
                )
        else:
            ev = rejected_evidence(rule, bars[: i + 1], ref)
        samples.append(
            {
                "rule": rule,
                "date": day,
                "status": v["penilaian"],
                "note": v["catatan"],
                "keep": key in accepted,
                "bars": bars[max(0, i - 40) : i + 1],
                "evidence": ev,
            }
        )
    counts = []
    for bull, bear, days in FAMILIES:
        eligible = sum(n > days for n in streak)
        for rule in [bull, bear]:
            prior = sum(r == rule for r, _ in old)
            new = sum(r == rule for r, _ in current)
            candidates = sum(r == rule for r, _ in reviews)
            counts.append(
                [
                    rule,
                    eligible,
                    prior,
                    eligible - prior,
                    candidates,
                    new - prior,
                    candidates - (new - prior),
                    new,
                ]
            )
    return {
        "hash": before["hash"],
        "versions": ["3.1.2", "3.1.3"],
        "horizons": horizons,
        "omissions": counts,
        "samples": samples,
    }


def write_report(output, report):
    output.mkdir(parents=True, exist_ok=True)
    with (output / "hasil-fn.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "aturan",
                "hari_layak",
                "awal",
                "tanpa_sinyal",
                "kandidat",
                "dipulihkan",
                "disisihkan",
                "akhir",
            ]
        )
        writer.writerows(report["omissions"])
    payload = json.dumps(report, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    template = TEMPLATE.read_text(encoding="utf8")
    script = TEMPLATE.with_name("Validasi.js").read_text(encoding="utf8")
    path = output / "False-Negative.html"
    path.write_text(
        template.replace("// PAGE_LOGIC", script).replace("<!--PAYLOAD-->", payload),
        encoding="utf8",
    )
    print(path.resolve())
    print("Total", [sum(col) for col in list(zip(*report["omissions"], strict=True))[1:]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("updated", type=Path)
    parser.add_argument("--history", type=Path)
    args = parser.parse_args()
    with (DOCS / "audit-fn-312.csv").open(encoding="utf-8-sig") as f:
        report = audit_cases(
            json.loads((args.original / "audit.json").read_bytes()),
            json.loads((args.updated / "audit.json").read_bytes()),
            list(csv.DictReader(f)),
        )
    if args.history:
        from scripts.audit_legacy import compare_labels

        report["legacy"], missed = compare_labels(args.history, args.original, report["hash"])
        report["samples"].extend(missed)
    write_report(args.original, report)
