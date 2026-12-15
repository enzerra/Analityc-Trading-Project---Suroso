"""Closed-window fixtures. Synthetic examples never enter reported validation counts."""

import json
from dataclasses import replace
from datetime import timedelta

import pytest

from dataset.sources import DAY, Candle, midnight
from focus3 import shape_review as review
from focus3.retest_shape import NAME, classify, first_touch
from focus3.shape_metrics import RETEST, archive_scores, metrics, paired
from recognition316.core import Decision
from scripts.blind316 import RULES, digest


def chart(end=review.FRESH):
    base = midnight(end) - 37 * DAY
    bars = [Candle(base + j * DAY, 100, 101, 99, 100, None) for j in range(38)]
    for i in (12, 26):
        bars[i] = replace(bars[i], high=105)
    bars[34] = replace(bars[34], open=101, high=110, low=100, close=108)
    for i in (35, 36):
        bars[i] = replace(bars[i], open=108, high=110, low=106, close=108)
    bars[37] = replace(bars[37], open=108, high=109, low=104.9, close=107)
    return bars


def guess(bars, state="CONFIRMED"):
    return Decision(state, "fixture", tuple(bars[j].time for j in (12, 26, 34)), 104.5, 0.5)


def test_retest_requires_first_contact_and_close_above_same_boundary():
    bars = chart()
    z = first_touch(bars, guess(bars))
    assert z.state == "CONFIRMED"
    top = z.line + z.width
    # One 6-point swing in 14 days. Blend mean true range and median range equally.
    assert top == pytest.approx(105 + 0.2 * (2 + 2 / 14))
    bars[36] = replace(bars[36], low=top)
    assert first_touch(bars, guess(bars)).state == "REJECTED"
    bars = chart()
    bars[-1] = replace(bars[-1], close=top)
    assert first_touch(bars, guess(bars)).state == "REJECTED"
    bars[-1] = replace(bars[-1], low=103.99, close=108)
    assert first_touch(bars, guess(bars)).state == "REJECTED"


def test_near_retest_requires_strong_wick_and_recovery():
    bars = chart()
    bars[-1] = replace(bars[-1], low=105.35)
    assert first_touch(bars, guess(bars, "FORMING")).state == "CONFIRMED"
    bars[-1] = replace(bars[-1], open=105.4)
    assert first_touch(bars, guess(bars, "FORMING")).state == "REJECTED"
    bars[-1] = replace(bars[-1], open=108, low=106)
    assert first_touch(bars, guess(bars, "FORMING")).state == "FORMING"


def test_reject_revised_duplicate_open_or_missing_bars():
    bars = chart()
    end = bars[-1].time + DAY
    _, z = classify(bars, asof=end)
    assert z.state == "CONFIRMED"
    with pytest.raises(ValueError):
        classify(bars, asof=end - 1)
    with pytest.raises(ValueError):
        classify(bars[:10] + bars[11:], asof=end)
    with pytest.raises(ValueError):
        classify(bars[:10] + bars[9:-1], asof=end)
    with pytest.raises(ValueError, match="Historical"):
        review.proposal(chart(review.FIRST - timedelta(days=1)), end, "v")


def test_thresholds_per_rule_before_rounding_and_without_true_negative_inflation():
    def measure(tp, fp, fn):
        return metrics("test", "candidate", RETEST, tp, fp, fn, 10000)

    assert measure(68, 12, 17)["thresholds"] == "meets"
    assert measure(4, 0, 1)["thresholds"] == "meets"
    assert measure(84999, 15001, 0)["thresholds"] == "below"
    assert measure(7, 1, 2)["thresholds"] == "below"
    assert measure(0, 0, 0)["thresholds"] == "no_positives"
    assert measure(0, 0, 1)["precision"] is None
    assert measure(0, 0, 1)["recall"] == 0
    row = paired("test", "v", RETEST, {"d": -1}, {"d": 1})
    assert row["excluded_hits"] == row["unknown"] == 1
    assert row["thresholds"] != "meets" and row["fp"] == 0
    with pytest.raises(ValueError):
        paired("test", "v", RETEST, {"d": 1}, {})


def test_frozen_archive_has_all_rules_separate_from_sol_and_no_micro():
    rows = list(archive_scores())
    for group in ("multicoin_challenge", "multicoin_random"):
        assert [r["pattern"] for r in rows if r["panel"] == group] == list(RULES)
    outcomes = {r["panel"]: r["thresholds"] for r in rows if r["pattern"] == RETEST}
    assert outcomes == {
        "multicoin_challenge": "meets",
        "multicoin_random": "no_positives",
        "sol_coinbase_stage1": "below",
    }


def form(packet, person):
    return {
        "source": "human",
        "reviewer": person,
        "packet_sha256": digest(packet),
        "answers": [
            {
                "id": 1,
                "pattern": k,
                "status": "valid" if k == RETEST else "invalid",
                "pivots": [13, 27, 35] if k == RETEST else [],
                "start": 1,
                "reason": "fixture " + person,
            }
            for k in RULES
        ],
    }


def test_two_blind_forms_and_immutable_consensus(tmp_path):
    bars = chart()
    packet, state = review.proposal(bars, bars[-1].time + DAY, review.verify_lock())
    review.prepare(tmp_path, packet, state)
    for p in "AB":
        html = (tmp_path / f"{p}.html").read_text(encoding="utf8")
        assert "/*PACKET*/" not in html and str(review.FRESH) not in html and NAME not in html
    a, b = [tmp_path / f"jawaban-{p}.json" for p in "AB"]
    left = form(packet, "A")
    left["answers"].pop()
    a.write_text(json.dumps(left))
    with pytest.raises(ValueError, match="18"):
        review.ballots(tmp_path, packet)
    a.write_text(json.dumps(form(packet, "A")))
    assert review.ballots(tmp_path, packet) is None
    right = form(packet, "B")
    right["answers"][0]["status"] = "uncertain"
    b.write_text(json.dumps(right))
    labels = review.ballots(tmp_path, packet)
    assert labels[RETEST] == 1 and RULES[0] not in labels
    right["answers"][0]["status"] = "invalid"
    b.write_text(json.dumps(right))
    with pytest.raises(ValueError, match="frozen"):
        review.ballots(tmp_path, packet)
    with pytest.raises(ValueError, match="frozen"):
        review.prepare(tmp_path, packet, state | {"candidate": not state["candidate"]})


def test_early_dates_and_unreviewed_days_never_pass(tmp_path):
    early = chart(review.FIRST)
    packet, _ = review.proposal(early, early[-1].time + DAY, "x")
    assert packet[0]["cohort"] == "context_overlap"
    bars = chart()
    end = bars[-1].time + DAY
    folder = tmp_path / str(review.FRESH)
    results = review.forward(bars, tmp_path, end)
    new = next(r for r in results if r["version"] == NAME and r["panel"] == "fresh")
    assert new["independent_result"] == "pending" and new["awaiting"] == 1
    packet, _ = review.proposal(bars, end, review.verify_lock())
    for p in "AB":
        (folder / f"jawaban-{p}.json").write_text(json.dumps(form(packet, p)))
    results = review.forward(bars, tmp_path, end)
    new = next(r for r in results if r["version"] == NAME and r["panel"] == "fresh")
    assert new["independent_result"] == "meets" and new["tp"] == 1
    assert all(
        r["independent_result"] == "diagnostic" for r in results if r["panel"] == "context_overlap"
    )
    results = review.forward(bars, tmp_path, end + DAY)
    assert all(r["independent_result"] == "pending" for r in results if r["panel"] == "fresh")
