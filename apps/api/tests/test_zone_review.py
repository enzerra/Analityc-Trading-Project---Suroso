import pytest

from dataset.sources import Candle

START = 1704067200
DAY = 86400


def series(values, mirror):
    rows = []
    for n, (o, h, l, c) in enumerate(values):
        if mirror:
            o, h, l, c = 240 - o, 240 - l, 240 - h, 240 - c
        rows.append(Candle(START + n * DAY, o, h, l, c, 1))
    return rows


@pytest.mark.parametrize("mirror", [False, True])
@pytest.mark.parametrize("case", ["recent", "sweep", "flip"])
def test_recovery_requires_preexisting_level_and_direction(case, mirror):
    from recognition316.core import Trial, frame
    from recognition316.stream import Scanner, replay
    from recognition316.zones import ZoneTrial

    k = 4 + int(mirror)
    data = [(103, 104, 102, 103)] * 38
    if case == "recent":
        data[-3] = (102, 103, 100, 101)
        data[-2] = (102, 104, 101.1, 103)
        data[-1] = (101, 103, 100.1, 102.6)
    if case == "sweep":
        data[-8] = (102, 103, 100, 102)
        data[-1] = (101.4, 102, 99, 101.7)
    if case == "flip":
        data = [(96, 97, 95, 96)] * 38
        data[-12] = (97, 100, 96, 97)
        data[-4:] = [
            (98, 103, 97, 102),
            (102, 104, 101, 103),
            (103, 104, 102, 103),
            (101, 104, 100, 103),
        ]
    rows = series(data, mirror)
    opts = ZoneTrial(**{case: True})
    z = frame(rows, opts, [k])[k]
    assert frame(rows, Trial(), [k])[k].state != "CONFIRMED"
    assert z.state == "CONFIRMED" and case in z.reason
    assert z.anchors[0] < rows[-2].time and z.anchors[-1] == rows[-1].time
    assert z.line == pytest.approx(140 if mirror else 100)
    stream = Scanner("SOL-USD", DAY, opts, [k])
    for c in rows:
        stream.push(c, asof=c.time + DAY)
    assert replay(rows, DAY, config=opts, indices=[k]) == stream.events
    assert stream.events[-1].at == rows[-1].time + DAY
    data[-1] = (101, 103, 98, 99)
    assert frame(series(data, mirror), opts, [k])[k].state != "CONFIRMED"


def test_role_change_requires_clean_first_return():
    from recognition316.core import frame
    from recognition316.zones import ZoneTrial

    data = [(96, 97, 95, 96)] * 38
    data[-12] = (97, 100, 96, 97)
    data[-4:] = [
        (98, 103, 97, 102),
        (102, 104, 99.1, 101),
        (103, 104, 102, 103),
        (101, 104, 100, 103),
    ]
    assert frame(series(data, False), ZoneTrial(flip=True), [4])[4].state != "CONFIRMED"


def test_review_votes_are_disjoint_from_uncertainty():
    from recognition316.zone_review import agreement, read_vote

    assert [
        agreement(a, b) for a, b in [("Y", "Y"), ("N", "N"), ("N", "Y"), ("?", "?"), ("Y", "?")]
    ] == [1, 0, -1, -1, -1]
    assert read_vote("Y", "2,34", "ada pantulan")[1] == [2, 34]
    for pivots in ("-", "0", "38", "3,3"):
        with pytest.raises(ValueError):
            read_vote("Y", pivots, "bukti")


def test_panel_has_no_shared_candles_and_preserves_original_dates():
    from datetime import date

    from recognition316.zone_review import packet
    from scripts.blind316 import INPUT, sample

    if not INPUT.exists():
        pytest.skip("Private Coinbase snapshot is unavailable")
    data = packet()
    pilot = {r["day"] for r in data if r["source"] == "pilot"}
    other = {r["day"] for r in data if r["source"] == "additional"}
    assert len(pilot) == len(other) == 60
    assert pilot == {r["day"] for r in sample()}
    assert (date.fromisoformat(min(pilot)) - date.fromisoformat(max(other))).days >= 38
    assert "2026-03-05" not in other


def test_display_never_counts_ambiguous_and_keeps_each_ohlc_once():
    from recognition316.zone_view import group_charts, outcome

    assert outcome({"label": "-1", "flip": "1"}, "flip") == "?"
    assert outcome({"label": "1", "315": "0"}, "315") == "FN"
    assert outcome({"label": "0", "316": "1"}, "316") == "FP"
    demo = {
        "id": "7",
        "source": "pilot",
        "chart": "1",
        "date": "2026-09-01",
        "rule": "support_bounce",
    }
    with pytest.raises(ValueError):
        group_charts([demo, demo], [])


def test_zone_override_keeps_all_other_patterns_invariant():
    from random import Random

    from recognition316.fit import load_profile
    from recognition316.stream import replay
    from recognition316.zones import configured

    rng = Random(317)
    arr = [
        (v, v + 3, v - 3, v + rng.random()) for v in (100 + rng.randrange(0, 15) for _ in range(95))
    ]
    bars = series(arr, False)

    def others(cfg):
        return [e for e in replay(bars, DAY, config=cfg) if e.k not in (4, 5)]

    assert others(configured()) == others(load_profile())


@pytest.mark.parametrize("mirror", [True, False])
def test_reclaim_preserves_315_but_accepts_strong_return_after_wick(mirror):
    from recognition316.core import frame
    from recognition316.inputs import original
    from recognition316.reclaim import Reclaim

    k = 4 + int(mirror)
    data = [(103, 104, 102, 103)] * 38
    data[4] = (101, 103, 100, 102)
    data[-1] = (101.2, 102, 98.7, 101.6)
    good = series(data, mirror)
    assert (k, good[-1].time) not in original(good, DAY, [k])
    answer = frame(good, Reclaim(), [k])[k]
    assert answer.state == "CONFIRMED" and answer.anchors[0] == good[4].time
    assert answer.reason == "wick recovery"
    for last in [(101, 102, 98.4, 101.7), (99, 102, 98.7, 101.5), (101, 102, 98.7, 100.4)]:
        assert frame(series(data[:-1] + [last], mirror), Reclaim(), [k])[k].state != "CONFIRMED"
    data[-3] = (100, 102, 98, 99)
    assert frame(series(data, mirror), Reclaim(), [k])[k].state != "CONFIRMED"
    data[-3] = (103, 104, 102, 103)
    data[-5] = (100, 102, 99, 101)
    data[-1] = (100, 102, 99, 101)
    rows = series(data, mirror)
    assert (k, rows[-1].time) in original(rows, DAY, [k])
    assert frame(rows, Reclaim(), [k])[k].reason == "3.1.5"


def test_reviewer_pivots_outside_extrema_are_distinguished_from_weak_reaction():
    from recognition316.zone_diagnostics import evidence

    data = [(103, 104, 102, 103)] * 38
    data[-6] = (102, 103, 100, 102)
    data[-1] = (101, 102, 100, 100.2)
    rows = series(data, False)
    info = evidence(rows, 4, {33})
    assert info["common_pivots"] == "33"
    assert info["reason"] == "wick_or_close"
    assert evidence(rows, 4, {32})["reason"] == "no_matching_pivot"
