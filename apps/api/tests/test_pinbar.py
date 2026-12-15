"""Fixtures here exercise the protocol. They never enter either SOL report."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.config import ROOT
from app.engine.presets import METHOD_PROFILES, candle
from app.market import Bar
from focus3 import pin_review, pinbar
from focus3.pin_panel import OUT, fingerprint, pilot
from focus3.pinbar_v2 import NAME, VERSIONS, classify
from scripts import pinbar_v2 as study
from stage1.ballots import sha

UP, DOWN = pinbar.RULES


def daily(lower, upper, n=0, reverse=False):
    stamp = datetime(2024, 1, 1, tzinfo=UTC) + timedelta(days=n)
    opening, close = 100 + lower, 200 - upper
    if reverse:
        opening, close = close, opening
    return Bar(
        date=stamp.date(),
        close_at=stamp + timedelta(days=1),
        low=100,
        high=200,
        open=opening,
        close=close,
        price=close,
    )


@pytest.mark.parametrize(
    "long,short,first",
    [
        (65, 15, 0),
        (80, 16, 0),
        (70, 20, 1),
        (62.5, 17.5, 2),
        (80, 17, 2),
        (62.49, 17.5, None),
        (70, 20.01, None),
        (79.9, 17, None),
        (83, 14.01, None),
        (66, 0, None),
        (100, 0, None),
        (42, 42, None),
    ],
)
def test_thresholds_are_symmetric_and_do_not_depend_on_candle_color(long, short, first):
    for lower, upper, rule in [(long, short, UP), (short, long, DOWN)]:
        for reverse in (True, False):
            bar = daily(lower, upper, reverse=reverse)
            decisions = classify(bar, asof=bar.close_at)
            assert decisions == {
                key: rule if first is not None and i >= first else None
                for i, key in enumerate(VERSIONS)
            }
            for direction in pinbar.RULES:
                evidence = candle([bar], 0, direction, direction == UP, METHOD_PROFILES["3.1.5"])
                assert (evidence is not None) == (decisions["3.1.5"] == direction)


def test_data_quality_and_confirmation_time():
    b = daily(70, 20)
    flat = b.model_copy(update=dict.fromkeys(("open", "close", "high", "low", "price"), 100))
    assert not any(classify(flat, asof=b.close_at).values())
    for changes in ({"low": 0}, {"high": 150}, {"close": float("nan")}, {"open": float("inf")}):
        with pytest.raises(ValueError, match="OHLC"):
            classify(b.model_copy(update=changes), asof=b.close_at)
    for asof in [b.close_at - timedelta(seconds=1), b.close_at.replace(tzinfo=None)]:
        with pytest.raises(ValueError, match="completed"):
            classify(b, asof=asof)
    wrong_day = b.model_copy(update={"date": b.date - timedelta(days=1)})
    with pytest.raises(ValueError, match="completed"):
        classify(wrong_day, asof=b.close_at)
    with pytest.raises(ValueError, match="Repeated"):
        study.predict([b, b])


def test_scoring_never_pools_directions_sources_or_uncertain_signals():
    part = [daily(65, 15), daily(15, 65, 1), daily(70, 20, 2), daily(45, 40, 3)]
    pred = study.predict(part)
    labels = dict(zip(pred, [(1, 0), (0, 1), (-1, 0), (0, 1)], strict=True))

    def rows(source, labels, panel="bitstamp_test"):
        return [
            r for r in study.evaluate(panel, pred, labels, source=source) if r["version"] == NAME
        ]

    up, down = rows("human", labels)
    assert up["independent_result"] == "meets"
    assert (up["excluded_hits"], up["unknown"], up["fp"]) == (1, 1, 0)
    assert (down["precision"], down["recall"], down["f1"]) == (1, 0.5, 2 / 3)
    assert down["independent_result"] == "below"
    assert rows("ai", labels)[0]["independent_result"] == "diagnostic"
    assert rows("human", labels, "coingecko_dev")[0]["independent_result"] == "diagnostic"
    assert rows("human", None)[0]["independent_result"] == "pending"
    assert rows("human", dict.fromkeys(pred, (-1, -1)))[0]["independent_result"] == "no_positives"
    with pytest.raises(ValueError):
        rows("human", {})


def test_review_is_anonymous_complete_paired_and_frozen(tmp_path):
    part = [daily(70, 20), daily(20, 70, 1), daily(45, 40, 2)]
    pin_review.prepare(tmp_path, part)
    keys = set()
    for person, codes in [("A", "BS-"), ("B", "B-B")]:
        packet, lookup = pin_review.sheets(part, person)
        assert keys.isdisjoint(lookup)
        keys.update(lookup)
        assert all(set(c) == {"id", "shape"} for c in packet["cards"])
        html = (tmp_path / f"{person}.html").read_text("utf8")
        assert "/*PACKET*/" not in html and "2024-01" not in html and NAME not in html
        answers = dict(zip(lookup, codes, strict=True))
        raw = {
            "packet": packet["packet"],
            "source": "human",
            "reviewer": person,
            "answers": answers,
        }
        path = tmp_path / f"pin-{person}.json"
        for bad in [
            {"answers": {}},
            {"source": "ai"},
            {"packet": "wrong"},
            {"answers": dict.fromkeys(lookup, "X")},
        ]:
            path.write_text(json.dumps(raw | bad))
            with pytest.raises(ValueError):
                pin_review.read_review(tmp_path, part)
        path.write_text(json.dumps(raw))
        result = pin_review.read_review(tmp_path, part)
        if person == "A":
            assert result is None
        else:
            assert [result[b.date] for b in part] == [(1, 0), (0, -1), (-1, 0)]
        path.write_text(json.dumps(raw | {"answers": dict.fromkeys(lookup, "-")}))
        with pytest.raises(ValueError, match="frozen"):
            pin_review.read_review(tmp_path, part)
        path.unlink()
    with pytest.raises(ValueError, match="Duplicate"):
        pin_review.unique([("a", "B"), ("a", "S")])


def test_manifest_and_ai_label_integrity(tmp_path):
    for name in ("lock.json", "lock-v2.json"):
        for path, expected in json.loads((OUT / name).read_bytes())["files"].items():
            assert sha(ROOT / path) == expected, path
    assert sha(OUT / "test-v2-pilot.json") == (OUT / "test-v2-pilot.sha256").read_text().strip()
    part = [daily(70, 20), daily(20, 70, 1)]
    ballot = {"source": "ai", "reviewed": 2, "sample": fingerprint(part), "codes": {"B": [1]}}
    path = tmp_path / "trial.json"
    path.write_text(json.dumps(ballot))
    assert pilot(part, path)[part[1].date] == (0, 0)
    with pytest.raises(ValueError):
        pilot(part[::-1], path)
    for bad in [{"reviewed": 1}, {"codes": {"B": [1], "S": [1]}}, {"codes": {"S": [3]}}]:
        path.write_text(json.dumps(ballot | bad))
        with pytest.raises(ValueError):
            pilot(part, path)


def test_direction_strict_comparison_and_calendar_gaps():
    part = [
        daily(65, 15),
        daily(15, 65, 1),
        daily(65, 15, 2),
        daily(15, 65, 3),
        daily(40, 10, 7),
        daily(10, 70, 8),
        daily(65, 15, 9),
    ]
    pred = study.predict(part)
    rows = study.directions("test", part, pred, part[0].date, part[-1].date)
    up, down = [r for r in rows if r["model"] == NAME and r["horizon"] == 7]
    assert (up["found"], up["correct"], up["evaluated"], up["unresolved"]) == (3, 1, 2, 1)
    assert (down["found"], down["correct"], down["evaluated"], down["unresolved"]) == (3, 1, 1, 2)
    assert up["baseline_days"] == down["baseline_days"] == 3
    assert up["baseline_correct"] == down["baseline_correct"] == 1
