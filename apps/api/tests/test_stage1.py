from collections import Counter

import pytest


def test_stratified_new_charts_have_no_old_endpoints_or_cross_fold_overlap():
    from stage1.panels import ROOT, prior, sample

    if not (ROOT / ".local/recognition316/baseline.csv").is_file():
        pytest.skip("local data")
    old = prior()
    rows = sample()
    assert len(old) == 180 and len({x["day"] for x in rows}) == 180
    assert {x["day"] for x in rows}.isdisjoint({x["day"] for x in old})
    for fold in ("dev", "validation", "test"):
        group = [r for r in rows if r["fold"] == fold]
        assert Counter(x["stratum"] for x in group) == {
            "random": 30,
            "upper": 10,
            "lower": 10,
            "return": 10,
        }
        assert all(len(x["bars"]) == 38 for x in group)
    assert all(x["day"][:4] in {"2025", "2026"} for x in rows if x["fold"] == "test")


def test_votes_and_uncertainty():
    from stage1.panels import agree, parse

    assert parse("Y:2,12", 2) == (1, [2, 12])
    assert parse("?:14", 0) == (-1, [14])
    assert agree(1, 0) == agree(-1, 0) == agree(-1, -1) == -1
    assert agree(1, 1) == 1 and agree(0, 0) == 0
    for code in ("Y", "Y:2", "Y:0,1", "Y:3,38", "Y:10,10"):
        with pytest.raises(ValueError):
            parse(code, 2)


def fixture(mirror=False):
    from dataset.sources import Candle

    def row(i, x):
        o, h, l, c = x
        if mirror:
            o, h, l, c = 220 - o, 220 - l, 220 - h, 220 - c
        return Candle(1704067200 + 86400 * i, o, h, l, c, 100)

    def make(last, extra=()):
        x = [(100, 101, 99, 100)] * 30
        x[10] = (101, 105, 99, 100)
        x[21] = (101, 105.2, 99, 100)
        return [row(i, b) for i, b in enumerate([*x, last, *extra])]

    return make


@pytest.mark.parametrize("mirror", [False, True])
def test_two_touches_wick_only_recovery_and_first_break(mirror):
    from stage1.engine import PROFILE, historical

    make = fixture(mirror)
    for last, expected in [
        ((101, 105.5, 100, 101), 5 - int(mirror)),
        ((101, 109, 100, 108), 6 + int(mirror)),
    ]:
        x = make(last)
        events = historical(x, PROFILE)
        hits = [e for e in events if e.state == "CONFIRMED"]
        assert [e.k for e in hits] == [expected]
        e = hits[0]
        assert e.at == x[-1].time + 86400 and e.first_seen <= e.at
        assert e.line == pytest.approx(114.9 if mirror else 105.1)
        assert e.anchors[:2] == (x[10].time, x[21].time)


def test_retest_first_contact_only_and_frozen_width():
    from stage1.engine import historical

    make = fixture()
    after = (107, 109, 106, 108)
    held = (108, 109, 105.2, 108)
    failed = (108, 109, 104, 104.6)
    for extra, n in [
        ([held, held], 1),
        ([failed, held], 0),
        ([after] * 6 + [held], 1),
        ([after] * 7 + [held], 0),
    ]:
        events = historical(make((100, 109, 99, 108), extra))
        hits = [e for e in events if e.k == 8 and e.state == "CONFIRMED"]
        assert len(hits) == n
        if n:
            b = next(e for e in events if e.k == 6 and e.state == "CONFIRMED")
            assert hits[0].width == b.width and hits[0].line == b.line
            assert hits[0].anchors[-1] == b.at - 86400


def test_replay_no_future_no_gaps_no_duplicate():
    from stage1.engine import Live, historical

    seq = fixture()((100, 109, 99, 108), [(107, 109, 106, 108)] * 2 + [(108, 109, 105.2, 108)])
    s = Live()
    with pytest.raises(ValueError):
        s.push(seq[0], asof=seq[0].time)
    for c in seq:
        s.push(c, asof=c.time + 86400)
    assert s.events == historical(seq)
    with pytest.raises(ValueError):
        s.push(c, asof=c.time + 86400)
    assert not any(e.k == 8 and e.state == "CONFIRMED" for e in historical(seq[:32] + seq[33:]))
    assert any(e.k == 8 and e.state == "INVALIDATED" for e in historical(seq[:32] + seq[33:]))
    assert historical(seq[:-1]) == [e for e in s.events if e.at <= seq[-1].time]
    assert len({(e.uid, e.state) for e in s.events}) == len(s.events)


def test_pivot_needs_right_neighbours_and_flat_ranges_are_not_levels():
    from dataclasses import replace

    from stage1.engine import PROFILE, turns

    seq = fixture()((100, 109, 99, 108))
    x = seq[:11]
    assert not turns(x, -1, PROFILE[5])
    assert turns(seq[:12], -1, PROFILE[5])[0].radius == 1
    assert turns(seq[:16], -1, PROFILE[5])[0].radius == 5
    assert not turns([replace(c, high=110) for c in seq], -1, PROFILE[5])


def test_ballots_enforce_independence_and_all_five_rules():
    from scripts.blind316 import digest
    from stage1.ballots import human_vote, read_tsv

    demo = [{"id": 1, "day": "2023-01-01", "cohort": "main"}]
    vote = {
        "id": 1,
        "pattern": "support_bounce",
        "start": 20,
        "pivots": [23],
        "reason": "test",
        "status": "valid",
    }
    form = {"reviewer": "A", "source": "human", "packet_sha256": digest(demo), "answers": [vote]}
    assert human_vote(demo, form)["source"] == "human"
    for updated in (
        form | {"source": "ai", "reviewer": "pilot"},
        form | {"answers": [vote | {"pattern": "bearish_retest"}]},
        form | {"answers": [vote | {"pivots": [38]}]},
    ):
        with pytest.raises(ValueError):
            human_vote(demo, updated)
    raw = b"id\ts\tr\tup\tdown\ttest\tnote\n1\tY:6\tN\t?\tN\tN\tok\n"
    assert read_tsv(raw, 5, 1)[1][4][0] == 1
    with pytest.raises(ValueError):
        read_tsv(raw, 5, 2)


def test_ranking_uses_validation_not_aggregate():
    from stage1.fit import choose

    train = [{"positive": 3, "f1": 0.7, "fp": 0}, {"positive": 3, "f1": 0.8, "fp": 1}]
    assert choose(train, train[::-1]) == 0
    assert choose(train, [{"positive": 0}] * 2) == 1
    assert choose([{"positive": 0}] * 2, [{"positive": 0}] * 2) == 0


def test_unseen_test_rejected_by_fitting_and_profile_roundtrip():
    from stage1.engine import KEYS
    from stage1.fit import load_profile, select_profile

    with pytest.raises(ValueError):
        select_profile([{"fold": x} for x in ("dev", "validation", "test")])
    assert tuple(load_profile()) == KEYS


def test_pivot_matching_requires_distinct_hits_and_breakout():
    from stage1.evaluate import matches, verdict

    assert matches(6, [12, 19, 33], [13, 32])
    assert not matches(6, [12, 19, 33], [11, 13])
    assert matches(8, [8, 12, 34], [9, 12, 35])
    assert not matches(8, [8, 12, 34], [9, 12, 37])
    assert verdict(-1, True) == verdict(-1, False) == "?"
    assert verdict(1, False) == "FN" and verdict(0, True) == "FP"


def test_diagnostics_for_conflicts_and_gaps():
    from stage1.engine import PROFILE
    from stage1.history import check_stream, overlaps

    x = fixture()((100, 109, 99, 108), [(107, 109, 106, 108), (108, 109, 105.2, 108)])
    events, stats = check_stream(x, PROFILE)
    assert stats["gaps"] == 0 and sum(v.state == "CONFIRMED" for v in events) >= 2
    assert overlaps({4, 8}) == "aligned"
    assert overlaps({7, 8}) == "opposing"
    assert overlaps({7}) == "single"
    assert check_stream(x[:31] + x[32:], PROFILE)[1]["gaps"] == 1


def test_pairing_counts_shared_days_and_skips_uncertainty():
    from stage1.sensitivity import paired

    rows = [
        {"day": "2024-01-01", "label": 1, "new": 1, "old": 0},
        {"day": "2024-01-01", "label": -1, "new": 1, "old": 0},
        {"day": "2024-05-15", "label": 1, "new": 1, "old": 0},
    ]
    assert paired(rows) == (1.0, 1.0)
    assert paired(rows[:2]) == (None, None)


def test_partial_human_panel_excludes_missing_and_other_judges():
    from stage1.panels import NAMES
    from stage1.sensitivity import human_labels

    cells = [
        {"id": 1, "rule": name, "label": 1, "fold": "test", "day": "2025-03-20"} for name in NAMES
    ]

    def form(reviewer, status):
        return {
            "reviewer": reviewer,
            "source": "human",
            "packet_sha256": "same",
            "labels": [
                {
                    "id": 1,
                    "day": "2025-03-20",
                    "pattern": NAMES[0],
                    "status": status,
                    "cohort": "test",
                }
            ],
        }

    assert [
        r["label"] for r in human_labels(cells, form("A", "invalid"), form("B", "invalid"))
    ] == [0, -1, -1, -1, -1]
    assert [r["label"] for r in human_labels(cells, form("A", "valid"), form("B", "invalid"))] == [
        -1
    ] * 5
    with pytest.raises(ValueError):
        human_labels(cells, form("A", "valid"), form("A", "valid"))


def test_viewer_prevents_html_injection_and_handles_no_data():
    from stage1.viewer import render

    text = render([{"unsafe": "</script><b>foo"}], {})
    assert "</script><b>foo" not in text and "/*DATA*/" not in text
    with pytest.raises(ValueError):
        render([], {})


def test_frozen_profile_cannot_be_edited_after_scoring(tmp_path, monkeypatch):
    from stage1 import fit

    file = tmp_path / "profile.json"
    file.write_bytes(fit.LOCK.read_bytes().replace(b'"width":0.33', b'"width":0.34'))
    monkeypatch.setattr(fit, "LOCK", file)
    with pytest.raises(ValueError, match="profile"):
        fit.load_profile()


def test_frozen_ballots_match_decisions_and_replay():
    from recognition316.fit import load_csv
    from stage1.ballots import frozen, old_votes
    from stage1.panels import DIR, NAMES, agree

    previous = old_votes()
    assert len(previous) == 360
    ballots = {x: frozen(x, None) for x in "RSTU"}
    records = load_csv(DIR / "decisions.csv")
    context = load_csv(DIR / "context.csv")
    assert len(records) == len(context) == 1800
    assert len({(row["day"], row["rule"]) for row in records}) == 1800
    for r, c in zip(records, context, strict=True):
        k = NAMES.index(r["rule"]) + 4
        values = (
            previous[r["day"], k]
            if r["fold"] == "audit" and k < 6
            else [ballots[x][int(r["id"])][k] for x in r["reviewers"]]
        )
        assert int(r["label"]) == agree(values[0][0], values[1][0])
        assert all(r[key] == c[key] for key in ("day", "rule", "label", "old", "new"))
        for engine in ("old", "new"):
            assert c[engine] == c[engine + "_38"]
