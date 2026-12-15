import pytest


def test_bitfinex_converts_close_and_rejects_duplicates():
    from focus3.transfer import read
    from recognition316.inputs import DAY, NOW

    row = [(NOW - DAY) * 1000, 2, 3, 4, 1, 5]
    assert read([[NOW * 1000, 2, 3, 4, 1, 5], row])[0].close == 3
    assert len(read([[NOW * 1000, 2, 3, 4, 1, 5], row])) == 1
    with pytest.raises(ValueError):
        read([row, row])
    with pytest.raises(ValueError):
        read([[row[0] + 1, *row[1:]]])


def test_transfer_packet():
    from focus3.transfer import cache, sample

    if not cache.exists():
        pytest.skip("local data")
    rows = sample()
    assert len(rows) == len({r["day"] for r in rows}) == 240
    assert all(len(r["bars"]) == 38 for r in rows)


def test_support_can_reclaim_a_swept_low_only_when_closes_hold():
    from dataset.sources import DAY, Candle
    from focus3.finalist import latest as prior
    from focus3.recovery import latest

    def setup(close):
        p = {25: (100, 101, 96, 99), 35: (99, 100, 94.7, close), 38: (97, 99, 96, 98.9)}
        return [Candle(i * DAY, *p.get(i, (100, 101, 99, 100)), 1) for i in range(1, 39)]

    b = setup(98)
    assert prior(b, asof=39 * DAY)[4].state == "REJECTED"
    result = latest(b, asof=39 * DAY)
    assert result[4].state == "CONFIRMED" and result[4].anchors[0] == 25 * DAY
    assert latest(setup(95), asof=39 * DAY)[4].state == "REJECTED"
    assert latest(b[:31] + b[32:], asof=39 * DAY)[4].state == "REJECTED"
    with pytest.raises(ValueError):
        latest(b, asof=38 * DAY)
    for k in (5, 8):
        assert result[k] == prior(b, asof=39 * DAY)[k]


def test_votes_reject_duplicates_and_missing_cases(tmp_path):
    from focus3.crosscheck import ballots

    path = tmp_path / "P.tsv"
    header = "id\ts\tt\tnote\n"
    row = "1\tY:7\tN\tclear\n"
    for body in (row, row * 240):
        path.write_text(header + body)
        with pytest.raises(ValueError):
            ballots(path)
    path.write_text(header + "".join(f"{i}\tN\tN\tflat\n" for i in range(1, 241)))
    assert len(ballots(path)) == 240


def test_transfer_browser_labels_and_controls():
    from focus3.viewer import render

    html = render([{"details": [{"fold": "bitfinex", "id": 1}]}])
    assert 'value="bitfinex"' in html and "Bitfinex" in html
    assert '"Support Bounce","Bullish Retest"' in html
    assert "Putaran 3" in html and "Tahap 1" not in html
    assert '["all","random","support","return"]' in html


def test_support_regression_on_opened_development_panel():
    from collections import Counter

    from focus3.packet import DAY, LOCAL3, OUT, day, history, load_csv
    from focus3.recovery import latest

    if not (LOCAL3 / "raw").exists():
        pytest.skip("requires daily archive")
    rows = history()
    windows = {day(c.time): rows[i - 37 : i + 1] for i, c in enumerate(rows) if i >= 37}
    counts = Counter()
    for r in load_csv(OUT / "last-decisions.csv"):
        if r["rule"] != "support_bounce" or r["label"] == "-1":
            continue
        b = windows[r["day"]]
        detected = latest(b, asof=b[-1].time + DAY)[4].state == "CONFIRMED"
        counts[int(r["label"]), detected] += 1
    assert counts[1, True] == 29 and counts[1, False] == 3 and counts[0, True] == 1


def test_next_venue_dates_do_not_repeat():
    from focus3.stamp import files, sample
    from focus3.transfer import sample as first

    if not all(p.exists() for p in files):
        pytest.skip("local data")
    data = sample()
    assert len({r["day"] for r in data}) == 144
    assert not {r["day"] for r in data} & {r["day"] for r in first()}


def test_first_contact_uses_actual_peak_after_shallow_near_miss():
    from dataset.sources import DAY, Candle
    from focus3.pair import latest
    from focus3.recovery import latest as prior

    def case(low):
        p = {
            12: (100, 105, 99, 100),
            22: (100, 105, 99, 100),
            32: (100, 109, 99, 108),
            33: (108, 109, low, 108),
            38: (108, 109, 104.9, 107),
        }
        return [
            Candle(i * DAY, *p.get(i, (108, 109, 107, 108) if i > 32 else (100, 101, 99, 100)), 1)
            for i in range(1, 39)
        ]

    b = case(105.23)
    assert prior(b, asof=39 * DAY)[8].state == "REJECTED"
    assert latest(b, asof=39 * DAY)[8].state == "CONFIRMED"
    assert latest(case(105), asof=39 * DAY)[8].state == "REJECTED"
    assert latest(b[:30] + b[31:], asof=39 * DAY)[8].state == "REJECTED"


def test_stamp_dashboard_and_voter_size(tmp_path):
    from focus3.crosscheck import ballots
    from focus3.viewer import render

    doc = render([{"details": [{"fold": "bitstamp", "id": 1}]}])
    assert 'value="bitstamp"' in doc and "Bitstamp" in doc and "144 grafik" in doc
    assert "Bitfinex" not in doc
    p = tmp_path / "U.tsv"
    p.write_text("id\ts\tt\tnote\n" + "".join(f"{i}\tN\tN\tflat\n" for i in range(1, 145)))
    assert len(ballots(p, 144)) == 144


def test_retest_dataset_has_no_machine_features_or_duplicate_days():
    from focus3.retest_data import labels

    data = list(labels())
    assert len(data) == len({r["venue_day"] for r in data}) == 2166
    assert sum(r["label"] == "1" for r in data) == 16
    assert all(not k.startswith(("old", "new", "round")) for k in data[0])
