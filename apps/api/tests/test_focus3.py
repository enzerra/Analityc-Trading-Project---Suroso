from collections import Counter

import pytest


def test_daily_packet_is_fresh_contiguous_and_separated():
    from focus3.packet import ROOT, excluded, sample

    if not (ROOT / ".local/focus3/raw").exists():
        pytest.skip("local data")
    rows = sample()
    assert Counter(r["fold"] for r in rows) == {
        "dev": 90,
        "validation": 106,
        "test": 150,
        "extension": 14,
    }
    assert len({r["day"] for r in rows}) == 360
    assert not {r["day"] for r in rows} & excluded()
    assert all(len(r["bars"]) == 38 for r in rows)
    assert sorted(r["day"] for r in rows if r["fold"] == "extension") == [
        f"2026-12-{i:02d}" for i in range(1, 15)
    ]
    assert min(r["day"] for r in rows if r["fold"] == "test") >= "2025-02-07"
    assert max(r["day"] for r in rows if r["fold"] == "test") < "2026-10-25"


def test_overlapping_price_revision_blocks_extension():
    from dataclasses import replace

    from dataset.sources import DAY, Candle
    from focus3.packet import extend

    rows = [Candle(i * DAY, 10, 12, 9, 11, 1) for i in range(5)]
    assert extend(rows[:3], rows[1:]) == rows
    for bad in (rows[1:3] + rows[4:], [replace(rows[1], low=7), *rows[2:]]):
        with pytest.raises(ValueError):
            extend(rows[:3], bad)


def make_rows(points, n=38, mirror=False):
    from dataset.sources import DAY, Candle

    rows = []
    for i in range(1, n + 1):
        o, h, l, c = points.get(i, (100, 101, 99, 100))
        if mirror:
            o, h, l, c = 220 - o, 220 - l, 220 - h, 220 - c
        rows.append(Candle(i * DAY, o, h, l, c, 100))
    return rows


@pytest.mark.parametrize("mirror", [True, False])
def test_touch_close_at_edge_and_shadowed_pivot(mirror):
    from focus3.engine import Response, respond

    k = 4 if mirror else 5

    def decide(changes):
        p = {31: (100, 105, 99, 100), 38: (100, 105.1, 99, 101)}
        return respond(make_rows(p | changes, mirror=mirror), k, Response()).state

    assert decide({}) == "CONFIRMED"
    assert decide({38: (100, 105.1, 99, 105)}) == "REJECTED"
    assert decide({35: (100, 108, 99, 100)}) == "REJECTED"
    assert decide({35: (100, 108, 99, 107)}) == "REJECTED"
    assert decide({38: (100, 104, 99, 101)}) == "REJECTED"


def test_close_margin_independent_of_touch_distance():
    from focus3.engine import Response, respond
    from stage1.engine import historical
    from stage1.fit import load_profile

    rows = make_rows({33: (100, 104, 99, 100), 38: (101, 104.1, 100.5, 103.57)})
    assert not any(e.k == 5 and e.state == "CONFIRMED" for e in historical(rows, load_profile()))
    assert respond(rows, 5, Response(recovery=0.12)).state == "CONFIRMED"


def test_retest_local_pair_survives_unrelated_older_break_and_expires():
    from focus3.engine import Retest, pullback

    p = {
        8: (100, 105, 99, 100),
        11: (100, 108, 100, 107),
        25: (100, 105.2, 99, 100),
        29: (100, 105.1, 99, 100),
        31: (101, 110, 100, 109),
    }
    away = (109, 110, 107, 109)
    held = (109, 110, 105.2, 108)
    p.update({i: away for i in range(32, 38)})

    def detect(p, n=38):
        return pullback(make_rows(p, n=n), Retest())

    z = detect(p | {38: held})
    assert z.state == "CONFIRMED"
    assert tuple(int(t / 86400) for t in z.anchors) == (25, 29, 31)
    assert detect(p | {35: held, 38: held}).state == "REJECTED"
    assert detect(p | {35: (109, 110, 100, 101), 38: held}).state == "REJECTED"
    assert detect(p | {38: away, 39: held}, 39).state == "REJECTED"
    assert detect(p | {38: (109, 110, 104, 104.5)}).state == "REJECTED"
    assert detect(p | {31: (101, 110, 100, 104), 32: held}, 32).state == "REJECTED"


def test_close_and_gap_contract():
    from focus3.engine import Response, Retest, latest

    params = {4: Response(), 5: Response(), 8: Retest()}
    rows = make_rows({31: (100, 105, 99, 100), 38: (100, 105.1, 99, 101)})
    assert latest(rows, params, asof=39 * 86400)[5].state == "CONFIRMED"
    assert latest(rows[:20] + rows[21:], params, asof=39 * 86400)[5].state == "REJECTED"
    with pytest.raises(ValueError):
        latest(rows, params, asof=38 * 86400)
    with pytest.raises(ValueError):
        latest(rows + [rows[-1]], params, asof=39 * 86400)


def test_retest_keeps_near_close_and_avoids_secondary_level():
    from focus3.engine import Retest, pullback

    row = make_rows(
        {
            21: (100, 105, 99, 100),
            32: (100, 105.2, 99, 100),
            37: (100, 109, 100, 108),
            38: (106, 107, 105.15, 105.48),
        }
    )
    assert pullback(row, Retest()).state == "CONFIRMED"


def test_raters_route_by_id_and_never_infer_disputed_labels():
    from focus3.study import consensus, reviewers

    assert [reviewers(i) for i in (1, 120, 121, 240, 241, 360)] == [
        "XY",
        "XY",
        "XZ",
        "XZ",
        "YZ",
        "YZ",
    ]
    assert consensus("Y:12,32,37", "Y:15,30,36", 8)[0] == 1
    for b in ("?", "N", "?:12,15"):
        assert consensus("Y:12,32,37", b, 8)[0] == -1
    with pytest.raises(ValueError):
        consensus("Y:12,32", "N", 8)
    with pytest.raises(ValueError):
        consensus("Y:38", "Y:15", 5)
    with pytest.raises(ValueError):
        reviewers(361)


def test_screen_only_development_and_validation():
    from focus3.study import passed, select

    assert not passed({"precision": 1, "recall": 0.79, "f1": 0.88})
    assert not passed({"precision": None, "recall": 0, "f1": 0})
    assert passed({"precision": 0.85, "recall": 0.80, "f1": 0.82})
    with pytest.raises(ValueError, match="development"):
        select([{"fold": v} for v in ("dev", "validation", "test", "extension")], [])
    with pytest.raises(ValueError, match="retune"):
        select([{"fold": "dev"}, {"fold": "validation"}], [{"fold": "challenge"}])


def test_primary_gate_is_per_rule_and_does_not_count_uncertain_hits():
    from focus3.evaluate import summarize

    def cell(i, y, old, new):
        return {
            "day": f"2025-02-{i:02d}",
            "rule": "support_bounce",
            "fold": "test",
            "stratum": "random",
            "label": y,
            "old": old,
            "new": new,
            "old_aligned": 0,
            "new_aligned": 0,
        }

    rows = [cell(1, 1, 0, 1), cell(2, -1, 0, 1), cell(3, 0, 0, 1), cell(4, 0, 0, 0)]
    group = next(
        r
        for r in summarize(rows)
        if r["engine"] == "focus3" and r["subset"] == "all" and r["rule"] == "support_bounce"
    )
    assert (
        group["tp"],
        group["fp"],
        group["tn"],
        group["unknown"],
        group["excluded_detections"],
    ) == (1, 1, 1, 1, 1)
    assert group["precision"] == 0.5 and group["recall"] == 1 and not group["target"]


def test_first_contact_stream_parity_and_future_mutation():
    from dataclasses import replace

    from focus3.engine import Response, Retest
    from focus3.evaluate import replay

    rows = make_rows(
        {
            21: (100, 105, 99, 100),
            32: (100, 105.2, 99, 100),
            37: (100, 109, 100, 108),
            38: (106, 107, 105.15, 105.48),
        },
        n=39,
    )
    params = {4: Response(), 5: Response(), 8: Retest()}
    before = replay(rows, params)
    revised = replay(rows[:-1] + [replace(rows[-1], high=125)], params)
    assert (8, 38 * 86400) in before
    assert {k: z for k, z in before.items() if k[1] < 39 * 86400} == {
        k: z for k, z in revised.items() if k[1] < 39 * 86400
    }
    assert not any(k == 8 for k, d in replay(rows[:35] + rows[36:], params))


def test_strong_recovery_on_pivot_itself_is_real_reaction():
    from focus3.engine import Response, respond

    bars = make_rows(
        {36: (99, 101, 96, 100.5), 37: (100, 101, 96.2, 96.7), 38: (96.7, 98, 95.9, 97.6)}
    )
    assert respond(bars, 4, Response()).state == "CONFIRMED"


def test_retest_requires_breakout_above_all_intervening_closes():
    from focus3.engine import Retest, pullback

    rows = make_rows(
        {
            18: (100, 105, 99, 100),
            24: (100, 109, 99, 107),
            33: (100, 105.1, 99, 100),
            37: (100, 108, 99, 107),
            38: (107, 108, 105, 106),
        }
    )
    assert pullback(rows, Retest()).state == "REJECTED"


def test_additional_retest_packet_cannot_repeat_a_previous_day():
    from focus3.extra import extra
    from focus3.packet import LOCAL3, checked, excluded

    if not (LOCAL3 / "raw").exists():
        pytest.skip("local history")
    data = extra()
    assert len({x["day"] for x in data}) == 180
    assert not {x["day"] for x in data} & (excluded() | {x["day"] for x in checked()})
    assert Counter(x["fold"] for x in data) == {"retune": 100, "challenge": 80}
    assert all(
        x["day"] < "2025" if x["fold"] == "retune" else "2025-02-07" <= x["day"] < "2026-10-25"
        for x in data
    )


def test_retest_break_must_close_above_entire_locked_zone():
    from focus3.engine import Retest, pullback

    b = make_rows(
        {
            22: (100, 105, 99, 100),
            32: (100, 105, 99, 100),
            37: (100, 106, 99, 105.4),
            38: (106, 108, 105, 107),
        }
    )
    assert pullback(b, Retest(margin=0.10, pad=0.25)).state == "REJECTED"


def test_recent_ceiling_suppresses_minor_retest_only_when_enabled():
    from focus3.engine import Retest, pullback

    b = make_rows(
        {
            18: (100, 113, 99, 100),
            24: (100, 105, 99, 100),
            32: (100, 105, 99, 100),
            37: (100, 109, 100, 108),
            38: (107, 108, 105, 106),
        }
    )
    assert pullback(b, Retest()).state == "CONFIRMED"
    assert pullback(b, Retest(ceiling=24)).state == "REJECTED"


def test_reviewer_pair_for_supplement_only_accepts_valid_ids():
    from focus3.study import reviewers

    assert reviewers(180, supplement=True) == "VW"
    with pytest.raises(ValueError):
        reviewers(181, supplement=True)


def test_focus_view_includes_all_six_panels_and_escapes_notes():
    from focus3.viewer import render

    data = [
        {"details": [{"fold": f, "id": i, "new_outcome": "FN", "reason": "</script><bad>"}]}
        for i, f in enumerate(("dev", "validation", "test", "extension", "retune", "challenge"))
    ]
    output = render(data)
    assert "</script><bad>" not in output
    assert all(f'value="{r["details"][0]["fold"]}"' in output for r in data)
    assert "3.1.5" not in output and "Tahap 1" in output


def test_tampered_profile_must_be_rejected(tmp_path, monkeypatch):
    import json

    from focus3 import study

    file = tmp_path / "profile.json"
    monkeypatch.setattr(study, "LOCK", file)
    file.write_bytes(
        json.dumps(
            {
                "inputs": study.fingerprints(),
                "rules": {
                    "support_bounce": None,
                    "resistance_rejection": None,
                    "bullish_retest": None,
                },
            }
        ).encode()
    )
    with pytest.raises(ValueError, match="profile"):
        study.locked()


def test_replication_uses_all_eligible_days_without_reusing_labels():
    from focus3.packet import LOCAL3, OUT, excluded, load_csv
    from focus3.replication import sample

    if not (LOCAL3 / "raw").exists():
        pytest.skip("local data")
    data = sample()
    blocked = excluded() | {r["day"] for r in load_csv(OUT / "decisions.csv")}
    assert len(data) == len({r["day"] for r in data}) == 519
    assert not {r["day"] for r in data} & blocked
    assert Counter(r["fold"] for r in data) == {"coinbase": 175, "coingecko": 344}
    assert all(
        r["day"] < "2021-06-18" if r["fold"] == "coingecko" else r["day"] >= "2025" for r in data
    )


def test_second_round_full_body_recovery_at_major_peak():
    from focus3.engine import Response, respond
    from focus3.revised import reaction

    bars = make_rows({28: (100, 105, 99, 100), 38: (105, 105, 99, 100)})
    assert respond(bars, 5, Response()).state == "REJECTED"
    assert reaction(bars, 5).state == "CONFIRMED"
    assert (
        reaction(make_rows({28: (100, 105, 99, 100), 38: (106, 106, 99, 100)}), 5).state
        == "REJECTED"
    )


def test_second_round_local_peak_needs_clear_contact():
    from focus3.revised import reaction

    # A lower relative peak between two higher walls can be a poor reference.
    b = make_rows(
        {
            30: (100, 109, 99, 100),
            32: (100, 106, 99, 100),
            34: (100, 109, 99, 100),
            38: (102, 105.5, 99, 101),
        }
    )
    assert reaction(b, 5).state == "REJECTED"


def test_second_round_pair_keeps_previous_contact_and_rejects_failed_close():
    from focus3.revised import retest

    p = {
        21: (100, 105, 99, 100),
        31: (100, 105.2, 99, 100),
        36: (100, 109, 99, 108),
        37: (108, 110, 107, 108),
        38: (108, 109, 105.45, 107),
    }
    assert retest(make_rows(p)).state == "CONFIRMED"
    assert retest(make_rows(p | {37: (108, 109, 105.15, 107)})).state == "REJECTED"
    assert retest(make_rows(p | {38: (108, 109, 104, 104)})).state == "REJECTED"


def test_weak_local_reaction_is_filtered_even_near_an_older_level():
    from focus3.revised import reaction

    b = make_rows(
        {
            17: (100, 105, 99, 100),
            30: (100, 107, 99, 100),
            34: (100, 105, 99, 100),
            36: (100, 106, 99, 100),
            38: (100, 105, 99, 102),
        }
    )
    assert reaction(b, 5).state == "REJECTED"


def test_trend_below_prior_range_does_not_turn_minor_pair_into_retest():
    from focus3.revised import retest

    b = make_rows(
        {
            18: (100, 116, 99, 100),
            21: (100, 105, 99, 100),
            31: (100, 105.2, 99, 100),
            37: (100, 109, 100, 108),
            38: (108, 109, 105.45, 107),
        }
    )
    assert retest(b).state == "REJECTED"


def test_retest_can_clear_isolated_earlier_wick_but_not_a_previous_close():
    from focus3.revised import retest

    p = {
        15: (100, 105, 99, 100),
        22: (100, 106.6, 99, 100),
        31: (100, 105.1, 99, 100),
        37: (100, 109, 100, 108),
        38: (108, 109, 105.2, 107),
    }
    assert retest(make_rows(p)).state == "CONFIRMED"
    assert retest(make_rows(p | {22: (100, 106.6, 99, 106)})).state == "REJECTED"


def test_next_replay_binds_all_ids_and_does_not_revise_the_past():
    from dataclasses import replace

    from focus3.verify import raters, stream

    assert [raters(i) for i in (1, 173, 174, 346, 347, 519)] == ["JK", "JK", "JL", "JL", "KL", "KL"]
    with pytest.raises(ValueError):
        raters(520)
    b = make_rows(
        {
            21: (100, 105, 99, 100),
            31: (100, 105.2, 99, 100),
            36: (100, 109, 99, 108),
            37: (108, 110, 107, 108),
            38: (108, 109, 105.45, 107),
        },
        n=39,
    )
    a = stream(b)
    assert (8, 38 * 86400) in a
    assert a[8, 38 * 86400] == stream(b[:-1] + [replace(b[-1], high=160)])[8, 38 * 86400]
    assert not any(k == 8 for k, t in stream(b[:33] + b[34:]))


def test_replication_dashboard_must_identify_the_earlier_provider():
    from focus3.viewer import render

    output = render([{"details": [{"fold": "coingecko", "id": 2}]}])
    assert 'value="coingecko"' in output and 'value="coinbase"' in output
    assert "CoinGecko" in output and "Putaran 2" in output


def test_final_round_is_exhaustive_and_disjoint():
    from focus3.last import sample
    from focus3.packet import LOCAL3, OUT, excluded, load_csv

    if not (LOCAL3 / "raw").exists():
        pytest.skip("local data")
    blocked = excluded() | {
        r["day"] for f in ("decisions.csv", "replication-decisions.csv") for r in load_csv(OUT / f)
    }
    rows = sample()
    assert len(rows) == len({r["day"] for r in rows}) == 723
    assert not {r["day"] for r in rows} & blocked
    assert Counter(r["day"][:4] for r in rows) == {
        "2021": 73,
        "2022": 209,
        "2023": 202,
        "2024": 239,
    }


@pytest.mark.parametrize("mirror", [False, True])
def test_small_inside_bar_is_not_a_fresh_response(mirror):
    from focus3.finalist import latest
    from focus3.revised import latest as prior

    k = 4 if mirror else 5
    b = make_rows(
        {33: (100, 105, 99, 100), 37: (100, 104.95, 99, 103.9), 38: (103.9, 104.7, 103.8, 103.95)},
        mirror=mirror,
    )
    assert prior(b, asof=39 * 86400)[k].state == "CONFIRMED"
    assert latest(b, asof=39 * 86400)[k].state == "REJECTED"


def test_finalist_accepts_close_recovery_at_a_precise_local_pivot():
    from focus3.finalist import latest

    b = make_rows({33: (100, 107, 99, 100), 35: (100, 105, 99, 100), 38: (100, 105.08, 99, 102)})
    assert latest(b, asof=39 * 86400)[5].state == "CONFIRMED"
    with pytest.raises(ValueError):
        latest(b, asof=38 * 86400)


def test_final_no_cross_gap_recovery_or_retest_changes():
    from focus3.finalist import latest
    from focus3.revised import latest as prior

    p = {
        21: (100, 105, 99, 100),
        31: (100, 105.2, 99, 100),
        36: (100, 109, 99, 108),
        37: (108, 110, 107, 108),
        38: (108, 109, 105.45, 107),
    }
    b = make_rows(p)
    assert latest(b, asof=39 * 86400)[8] == prior(b, asof=39 * 86400)[8]
    assert all(z.state == "REJECTED" for z in latest(b[:30] + b[31:], asof=39 * 86400).values())


@pytest.mark.parametrize("mirror", [True, False])
def test_finalist_keeps_strong_reactions_and_discards_tiny_local_wicks(mirror):
    from focus3.finalist import latest

    def state(i, last):
        b = make_rows({i: (100, 107, 99, 100), 35: (100, 105, 99, 100), 38: last}, mirror=mirror)
        return latest(b, asof=39 * 86400)[4 if mirror else 5].state

    assert state(33, (104, 105.08, 103.3, 104.2)) == "REJECTED"
    assert state(32, (100, 104.58, 99, 100)) == "CONFIRMED"


def test_last_pairs_and_dashboard():
    from focus3.verify import raters
    from focus3.viewer import render

    assert [raters(i, final=True) for i in (1, 241, 242, 482, 483, 723)] == [
        "AB",
        "AB",
        "AC",
        "AC",
        "BC",
        "BC",
    ]
    for i in (0, 724):
        with pytest.raises(ValueError):
            raters(i, final=True)
    result = render([{"details": [{"fold": "final", "id": 1}]}])
    assert 'value="final"' in result and "Putaran 3" in result
    assert 'value="final"' not in render([{"details": [{"fold": "coinbase", "id": 1}]}])
