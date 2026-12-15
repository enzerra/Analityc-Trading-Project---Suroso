import pytest

from dataset.sources import Candle

DAY = 86400
START = 1704067200


def bars(values):
    return [Candle(START + i * DAY, p, p + 1, p - 1, p, 1) for i, p in enumerate(values)]


def test_closed_grid_and_ohlc_are_mandatory():
    from recognition316.inputs import validate

    series = bars([100, 101, 102])
    assert validate(series, DAY, START + 2 * DAY) == series[:2]
    for bad in [
        [series[0]] * 2,
        series[::-1],
        [Candle(START, 5, 1, 2, 4, 1)],
        [Candle(START + 1, 3, 4, 1, 2, 1)],
        [Candle(START, 3, 4, 1, 2, -1)],
    ]:
        with pytest.raises(ValueError):
            validate(bad, DAY, START + 4 * DAY)


def test_original_engine_respects_gaps_and_mirrored_seed():
    from recognition316.inputs import original

    series = bars([100] * 12)
    series[-1] = Candle(series[-1].time, 100, 103, 85, 102, 1)
    assert list(original(series, DAY, [16])) == [(16, series[-1].time)]
    assert not original(series, DAY, [17])
    assert not original([series[i] for i in [0, 2, 4, 6, 11]], DAY, [0, 1])


def test_exact_matching_unknown_is_not_a_negative_and_repeats_are_reported():
    from recognition316.metrics import score

    r = score({1: 1, 2: 0, 3: 1, 4: -1}, [1, 1, 2, 4, 5])
    assert (r["tp"], r["fp"], r["fn"], r["tn"], r["n"]) == (1, 1, 1, 0, 3)
    assert r["duplicates"] == 1 and r["duplicate_rate"] == pytest.approx(1 / 3)
    assert r["delay_bars"] == 0 and r["precision"] == r["recall"] == r["f1"] == 0.5
    assert r["precision_low"] == pytest.approx(0.09453, abs=1e-4)
    assert r["fp_per30"] is None
    assert score({i: 0 for i in range(30)}, [1, 5], continuous=True)["fp_per30"] == 2
    empty = score({1: -1}, [1])
    assert empty["precision"] is empty["f1"] is empty["recall"] is None
    assert score({1: 1}, [2])["delay_bars"] is None


def test_diagnostics_explain_existing_rule_and_acceptance():
    from recognition316.diagnose import explain

    x = bars([100] * 38)
    why = explain(x, 16)
    assert not why["accepted"] and "body" in why["path"]
    x[-1] = Candle(x[-1].time, 100, 103, 85, 102, 1)
    yes = explain(x, 16)
    assert yes["accepted"] and "candle" in yes["path"]
    assert not explain(x, 0)["accepted"]


@pytest.mark.parametrize("mirror", [False, True])
def test_reversal_scales_have_distinct_direction_and_availability(mirror):
    import numpy as np

    from recognition316.core import Trial, frame

    for length in [10, 15, 20, 30, 45, 60, 90, 120]:
        p = [115, 110, 106, 101, 95, 100, 105, 101, 95.5, 99, 102, 104]
        x = np.interp(np.linspace(0, 11, length + 1), range(len(p)), p)
        x = list(x[:-1]) + [108]
        series = bars([220 - v if mirror else v for v in x])
        result = frame(series, Trial(), indices=[int(mirror)])[int(mirror)]
        assert result.state == "CONFIRMED", (length, result)
        assert all(t < series[-1].time for t in result.anchors)
        assert len(result.anchors) == 3


def test_stream_commits_only_closed_bars_never_edits_confirmations():
    from recognition316.stream import Scanner, replay

    seq = bars([118, 113, 109, 105, 100, 95, 100, 105, 99, 95, 100, 104, 108, 101, 90, 120])
    scanner = Scanner("SOL-USD", DAY)
    with pytest.raises(ValueError):
        scanner.push(seq[0], asof=seq[0].time + 1)
    for c in seq[:13]:
        scanner.push(c, asof=c.time + DAY)
    events = tuple(scanner.events)
    with pytest.raises(ValueError):
        scanner.push(seq[12], asof=seq[12].time + DAY)
    hits = [e for e in events if e.k == 0 and e.state == "CONFIRMED"]
    assert len(hits) == 1 and hits[0].at == seq[12].time + DAY
    assert any(e.state == "FORMING" and e.uid == hits[0].uid for e in events)
    for c in seq[13:]:
        scanner.push(c, asof=c.time + DAY)
    assert tuple(scanner.events[: len(events)]) == events
    assert scanner.events == replay(seq, DAY)
    # A gap invalidates an unconfirmed structure, never a confirmed one.
    gapped = replay(seq[:11] + seq[13:], DAY)
    assert any(
        e.state == "INVALIDATED" and e.k == 0 and e.reason == "gap in source" for e in gapped
    )
    assert sum(e.uid == hits[0].uid and e.state == "CONFIRMED" for e in scanner.events) == 1


def test_selection_excludes_cutoff_and_crossing_windows():
    from recognition316.fit import choose, period

    assert period("2025-12-31") == 2025
    assert period("2025-02-06") is None and period("2025-02-07") == 2025
    assert period("2026-06-13") is None
    assert choose([{"f1": 0.8, "fp": 2}, {"f1": 0.8, "fp": 1}, {"f1": None, "fp": 0}]) == 1


def test_decision_causality_under_future_mutation_and_gaps():
    from random import Random

    from recognition316.core import Trial
    from recognition316.stream import Scanner, replay

    rng = Random(316)
    seq = bars([100 + rng.random() * 22 for _ in range(250)])
    seq = seq[:36] + seq[38:]
    profile = {k: Trial(window=15 if k == 8 else 120) for k in range(18)}
    cutoff = seq[190].time + DAY
    original = replay(seq, DAY, config=profile)
    changed = seq[:191] + [Candle(c.time, 50, 60, 40, 55, 10) for c in seq[191:]]
    expected = [e for e in original if e.at <= cutoff]
    assert replay(changed, DAY, config=profile, asof=cutoff) == expected
    assert [e for e in replay(changed, DAY, config=profile) if e.at <= cutoff] == expected
    s = Scanner("SOL-USD", DAY, profile)
    for c in seq:
        s.push(c, asof=c.time + DAY)
    assert s.events == original
    assert all(max(e.anchors) < e.at and e.first_seen <= e.at for e in original)
    assert len({(e.uid, e.state) for e in original}) == len(original)


def test_period_carries_early_formations_and_records_incomplete_span():
    from recognition316.history import coverage, regimes

    seq = bars([100] * 33)
    end = seq[-1].time + DAY
    stats = coverage(seq[:8] + seq[9:], DAY, end, 30)
    assert stats["observed"] == 29 and stats["missing"] == 1 and stats["warmup"] == 3
    assert coverage(seq, DAY, end, 365)["complete"] == 0
    assert "sideways" in regimes(seq, DAY)[seq[-1].time]


def test_paired_review_keeps_same_denominator_and_skips_unknown():
    from recognition316.evaluate import compare

    rows = [
        {
            "rule": "double_top",
            "asset": "SOL",
            "date": "2026-11-" + str(10 + i),
            "label": y,
            "baseline": b,
            "candidate": c,
        }
        for i, (y, b, c) in enumerate([(1, 0, 1), (-1, 1, 0), (0, 0, 1)])
    ]
    metrics, wide = compare("pilot", rows, continuous=True)
    item = next(x for x in wide if x["rule"] == "double_top")
    assert item["n"] == 2 and item["old_fn"] == 1 and item["new_fp"] == 1
    assert all(r["fp_per30"] is None for r in metrics)
    with pytest.raises(ValueError):
        compare("duplicated", rows + rows)


@pytest.mark.parametrize("k", range(18))
def test_closed_positive_and_flat_negative_for_each_frozen_rule(k):
    from recognition316.fit import load_profile
    from recognition316.stream import replay
    from tests.test_presets import sample

    if k < 4:
        prices = (
            [115, 111, 106, 101, 95, 100, 105, 100, 95, 100, 104, 109]
            if k < 2
            else [117, 115, 110, 106, 100, 104, 109, 100, 90, 98, 109, 104, 101, 105, 110]
        )
        x = [(p, p + 1, p - 1, p) for p in prices]
    else:
        x = sample(k // 2 - 2)
        if k in (14, 15):
            x[-4] = x[-3] = (104, 106, 102, 104)
    if k % 2:
        x = [(240 - o, 240 - l, 240 - h, 240 - c) for o, h, l, c in x]
    rows = [Candle(START + i * DAY, *v, 1) for i, v in enumerate(x)]

    def last(seq):
        return [
            e
            for e in replay(seq, DAY, indices=[k], config=load_profile())
            if e.at == seq[-1].time + DAY and e.state == "CONFIRMED"
        ]

    assert len(last(rows)) == 1
    assert not last(bars([100] * len(x)))


def test_paired_change_keeps_clusters_and_handles_empty_denominator():
    from recognition316.additional import delta

    sample = [
        {"asset": s, "date": "2024-06-10", "label": 1, "baseline": 0, "candidate": 1}
        for s in ("X", "Y")
    ]
    change = delta(sample)
    assert change["diff"] == change["low"] == change["high"] == 1
    assert delta([])["diff"] is None


def test_consensus_missing_votes_excluded_and_ai_refused():
    from recognition316.human import relabel

    data = [
        {"date": "2026-11-01", "rule": k, "label": "1", "baseline": "0", "candidate": "1"}
        for k in ("a", "b")
    ]
    vote = {"day": "2026-11-01", "pattern": "a", "status": "invalid"}
    review = {"source": "human", "reviewer": "consensus", "labels": [vote]}
    assert [r["label"] for r in relabel(data, review)] == [0, -1]
    with pytest.raises(ValueError):
        relabel(data, review | {"source": "ai"})
