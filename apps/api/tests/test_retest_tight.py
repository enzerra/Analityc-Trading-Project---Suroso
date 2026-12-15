"""No synthetic fixture or test vote is a measured SOL outcome."""

import json
from dataclasses import replace
from datetime import timedelta

import pytest

from dataset.sources import DAY, Candle, midnight
from focus3 import retest_tight as detector
from focus3 import shape_review as review
from focus3 import tight_review
from recognition316.core import Decision
from scripts import retest_benchmark as bench
from scripts import retest_blind as blind
from scripts.blind316 import digest


def chart(compact=False, end=review.FRESH):
    start = midnight(end) - 37 * DAY
    bars = [Candle(start + i * DAY, 100, 101, 99, 100, None) for i in range(38)]
    bars[16] = replace(bars[16], high=105)
    k = 18 if compact else 26
    bars[k] = replace(bars[k], high=104.9)
    bars[36] = replace(bars[36], high=107, close=106)
    bars[37] = replace(bars[37], open=106, high=106.15, low=104.8, close=106 if compact else 105.27)
    return bars


def evaluate(bars):
    return detector.classify(bars, asof=bars[-1].time + DAY)


@pytest.mark.parametrize("compact", [True, False])
def test_first_day_recovery_has_a_fixed_zone_and_scale_invariance(compact):
    bars = chart(compact)
    prior, z = evaluate(bars)
    assert prior.state != "CONFIRMED" and z.state == "CONFIRMED"
    assert z.anchors == tuple(bars[i].time for i in (16, 18 if compact else 26, 36))
    assert z.line - z.width <= bars[-1].low < z.line + z.width < bars[-1].close
    changed = bars[:-1] + [replace(bars[-1], close=106.1)]
    assert detector.direct_touch(changed) == z
    scaled = [
        replace(c, open=c.open / 8, high=c.high / 8, low=c.low / 8, close=c.close / 8) for c in bars
    ]
    scaled_result = evaluate(scaled)[1]
    assert scaled_result.state == z.state and scaled_result.anchors == z.anchors
    assert scaled_result.line == pytest.approx(z.line / 8)
    assert scaled_result.width == pytest.approx(z.width / 8)


def test_direct_retest_rejects_boundary_weak_wick_deep_undershoot_and_second_touch():
    bars = chart()
    z = detector.direct_touch(bars)
    for changes in (
        {"close": z.line + z.width},
        {"low": 105.01},
        {"low": 104},
        {"open": 104.85},
        {"high": 109},
    ):
        d = replace(bars[-1], **changes)
        assert detector.direct_touch(bars[:-1] + [d]) is None
    second = bars[1:] + [replace(bars[-1], time=bars[-1].time + DAY)]
    assert evaluate(second)[1].state != "CONFIRMED"
    with pytest.raises(ValueError):
        detector.classify(bars, asof=bars[-1].time + DAY - 1)
    with pytest.raises(ValueError):
        evaluate(bars[:10] + bars[11:])


def test_compact_pair_needs_distinct_rejections_and_a_trough():
    for i, changes in (
        (18, {"open": 104.85}),
        (17, {"low": 104, "high": 104.6, "open": 104.1, "close": 104.2}),
        (37, {"close": 105.6}),
        (36, {"close": 105.2}),
    ):
        bars = chart(True)
        bars[i] = replace(bars[i], **changes)
        assert detector.direct_touch(bars) is None


def test_near_miss_needs_real_recovery_even_if_confirmed_by_earlier_rule():
    bars = chart()
    ref = Decision("CONFIRMED", "fixture", tuple(bars[i].time for i in (16, 26, 36)))
    bars[-1] = replace(bars[-1], low=105.1, close=105.4)
    assert detector.refine(bars, ref).state == "REJECTED"
    bars[-1] = replace(bars[-1], low=105, close=105.4)
    assert detector.refine(bars, ref) == ref


def test_offline_archive_rejects_mutated_prices_and_ignores_gaps(tmp_path, monkeypatch):
    bars = chart()
    d = str(review.FRESH)
    ref = {"fold": "bitstamp", "day": d, "id": 1, "stratum": "fixture"}
    packet = {"charts": [ref | {"hash": digest(review.prices(bars))}]}
    (tmp_path / "retest-expanded-labels.csv").write_text(
        f"venue,day,id,stratum,label\nbitstamp,{d},1,fixture,1\nbitstamp,2020-01-01,2,fixture,0\n"
    )
    packet["charts"].append(ref | {"day": "2020-01-01", "id": 2})
    (tmp_path / "stamp.json").write_text(json.dumps(packet))
    monkeypatch.setattr(bench, "OUT", tmp_path)
    assert bench.verified_labels("bitstamp", {d: bars}) == {d: 1}
    bars[0] = replace(bars[0], high=101.0001)
    with pytest.raises(ValueError, match="OHLC"):
        bench.verified_labels("bitstamp", {d: bars})


def test_daily_csv_discards_mixed_buckets_zero_volume_and_last_incomplete_day(tmp_path):
    file = tmp_path / "daily.csv"
    start = midnight(review.FIRST) - 5 * DAY
    file.write_text(
        "attribution\nunix,symbol,open,high,low,close,Volume SOL\n"
        + "".join(
            f"{(start + i * DAY + delta) * 1000},SOL/USD,9,10,8,9,{int(i != 2)}\n"
            for i, delta in ((4, 0), (3, 0), (2, 0), (1, 3600), (1, 0), (0, 0))
        )
    )
    assert [c.time for c in bench.exchange_rows(file)] == [start, start + 3 * DAY]


def prepare(folder, bars):
    packet, state = review.proposal(bars, bars[-1].time + DAY, review.verify_lock())
    review.prepare(folder, packet, state)
    return packet


def test_seal_v2_before_review_and_block_backfill(tmp_path):
    bars = chart()
    folder = tmp_path / str(review.FRESH)
    prepare(folder, bars)
    end = bars[-1].time + DAY
    answer = folder / "jawaban-A.json"
    answer.write_text("{}")
    with pytest.raises(ValueError, match="after review"):
        tight_review.forward(bars, tmp_path, end)
    early = chart(end=review.FIRST - timedelta(days=1))
    with pytest.raises(ValueError, match="backfill"):
        tight_review.predict(folder, early, "fresh", "x")


def test_fresh_panel_requires_complete_dates_and_matching_blind_ballots(tmp_path):
    bars = chart()
    folder = tmp_path / str(review.FRESH)
    packet = prepare(folder, bars)
    end = bars[-1].time + DAY
    old, fresh = tight_review.forward(bars, tmp_path, end)
    assert old["independent_result"] == "diagnostic"
    assert fresh["awaiting"] == 1 and fresh["independent_result"] == "pending"
    for p in "AB":
        answers = [
            {
                "id": 1,
                "pattern": k,
                "status": "valid" if k == "bullish_retest" else "invalid",
                "pivots": [17, 27, 37] if k == "bullish_retest" else [],
                "start": 1,
                "reason": "fixture " + p,
            }
            for k in review.RULES
        ]
        raw = {
            "source": "human",
            "reviewer": p,
            "packet_sha256": digest(packet),
            "answers": answers,
        }
        (folder / f"jawaban-{p}.json").write_text(json.dumps(raw))
    fresh = tight_review.forward(bars, tmp_path, end)[1]
    assert fresh["tp"] == 1 and fresh["independent_result"] == "meets"
    assert tight_review.forward(bars, tmp_path, end + DAY)[1]["independent_result"] == "pending"
    with pytest.raises(ValueError, match="frozen"):
        tight_review.predict(folder, bars, "fresh", "other-lock")


def test_retrospective_blind_votes_cannot_promote_or_reveal_predictions(tmp_path):
    bars = chart(end=review.FIRST - timedelta(days=1))
    packet = [
        {
            "day": "2026-12-14",
            "cohort": "bitfinex",
            "bars": review.prices(bars),
            "signals": dict(zip(blind.VERSIONS, (False, True), strict=True)),
        }
    ]
    blind.prepare(tmp_path, packet)
    for p in "AB":
        html = (tmp_path / f"{p}.html").read_text(encoding="utf8")
        assert not any(s in html for s in ("2026-12-14", "bitfinex", detector.NAME, "/*PACKET*/"))
        assert '"patterns": ["bullish_retest"]' in html
        raw = {
            "source": "human",
            "reviewer": p,
            "packet_sha256": digest(packet),
            "answers": [
                {
                    "id": 1,
                    "pattern": "bullish_retest",
                    "status": "valid",
                    "pivots": [17, 27, 37],
                    "start": 1,
                    "reason": "fixture " + p,
                }
            ],
        }
        (tmp_path / f"jawaban-{p}.json").write_text(json.dumps(raw))
        if p == "A":
            assert not blind.score(tmp_path, packet)
    prior, new = blind.score(tmp_path, packet)
    assert prior["fn"] == new["tp"] == 1
    assert new["thresholds"] == "meets" and new["independent_result"] == "diagnostic"
