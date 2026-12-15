import pytest

from dataset.sources import DAY, Candle


def scenario(gap=1.25, prior_low=106):
    points = {
        13: (100, 105, 99, 101),
        27: (100, 105 - gap, 99, 101),
        35: (101, 110, 100, 108),
        36: (108, 110, prior_low, 108),
        37: (108, 110, 106, 108),
        38: (108, 109, 104.9, 107),
    }
    return [Candle(i * DAY, *points.get(i, (100, 101, 99, 100)), 1) for i in range(1, 39)]


def test_tolerance_accepts_defended_pair_but_not_much_wider_peaks():
    from focus3.pair import latest as old
    from focus3.retest_width import latest

    b = scenario()
    assert old(b, asof=39 * DAY)[8].state != "CONFIRMED"
    assert latest(b, asof=39 * DAY)[8].anchors == (13 * DAY, 27 * DAY, 35 * DAY)
    assert latest(scenario(2.5), asof=39 * DAY)[8].state != "CONFIRMED"
    assert latest(scenario(prior_low=105), asof=39 * DAY)[8].state != "CONFIRMED"
    assert latest(b[:31] + b[32:], asof=39 * DAY)[8].state != "CONFIRMED"


def test_blind_ballot_requires_all_dates_and_a_recent_break(tmp_path):
    from focus3.retest_check import ballot

    file = tmp_path / "vote.tsv"
    file.write_text("id\tt\tnote\n1\tY:3,16,32\tRediscovered level\n2\tN\tFlat\n", encoding="utf8")
    assert ballot(file, 2)[1][0] == "Y:3,16,32"
    with pytest.raises(ValueError):
        ballot(file, 3)
    file.write_text("id\tt\tnote\n1\tY:3,16,30\tOld break\n", encoding="utf8")
    with pytest.raises(ValueError):
        ballot(file, 1)


def test_retest_with_a_peak_on_the_eve_of_breakout():
    from dataclasses import replace

    from focus3.retest_eve import latest
    from focus3.retest_panel import cache, sample
    from stage1.ballots import candles

    if not cache.exists():
        pytest.skip("requires frozen Kraken data")
    window = candles(sample()[23])
    end = window[-1].time + DAY
    assert latest(window, asof=end)[8].anchors == tuple(window[i - 1].time for i in (32, 36, 37))
    assert latest(window[:-1] + [replace(window[-1], close=68.7)], asof=end)[8].state != "CONFIRMED"
    assert latest(window[:-6] + window[-5:], asof=end)[8].state != "CONFIRMED"
