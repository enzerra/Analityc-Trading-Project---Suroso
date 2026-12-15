from datetime import date

import pytest


def test_readers_validate_all_charts_and_do_not_turn_disagreement_into_negative(tmp_path):
    from focus3.shadow_zones import ballots

    file = tmp_path / "a.tsv"
    file.write_text("id\ts\tr\tnote\n1\tY:29\tN\tFloor\n2\t?\tN\tFlat\n", encoding="utf8")
    assert ballots(file, 2)[2]["s"] == "?"
    with pytest.raises(ValueError):
        ballots(file, 3)
    file.write_text("id\ts\tr\tnote\n1\tY:38\tN\tWrong anchor\n", encoding="utf8")
    with pytest.raises(ValueError):
        ballots(file, 1)


def test_live_panel_has_only_closed_date():
    from dataset.sources import DAY, Candle, midnight
    from focus3.shadow_zones import live_panel

    t = midnight(date(2026, 12, 14))
    data = [Candle(t + (i - 37) * DAY, 10, 11, 9, 10, 1) for i in range(39)]
    assert live_panel(data, asof=t + DAY)["day"] == "2026-12-14"
    with pytest.raises(ValueError):
        live_panel(data[:35] + data[36:], asof=t + DAY)
