from copy import deepcopy

import pytest
from test_methods_api import catalog, seed

from scripts.methods_demo import collect


def test_blind_review_joins_by_rule_and_day_and_checks_actual_prices(client):
    from scripts.validate_samples import validate

    seed(client)
    args = ("2025-01-01", "2025-02-19", [7, 14], ["bullish"], ["retest", "pin-bar"], 0)
    before = collect(client, *args)
    catalog(client, "3.1.1")
    after = collect(client, *args)
    results = validate(before, after)
    assert len(results) == 3
    assert all(s["keep"] and s["bars"][-1]["date"] == s["date"] for s in results)
    assert all("outcome" not in s and "evaluation_price" not in s for s in results)

    corrupted = deepcopy(before)
    corrupted["reports"][0]["items"][0]["matches"][0]["evidence"]["zone"]["upper"] += 1
    with pytest.raises(ValueError):
        validate(corrupted, after)

    inconsistent = deepcopy(after)
    inconsistent["reports"][1]["items"][0]["matches"].clear()
    with pytest.raises(ValueError):
        validate(before, inconsistent)

    mismatched = deepcopy(after)
    mismatched["bars"][0]["low"] += 1
    with pytest.raises(ValueError):
        validate(before, mismatched)

    # The middle pin bar isn't part of the first/last review packet.
    missing = deepcopy(after)
    matches = missing["reports"][0]["items"][1]["matches"]
    assert len(matches) == 3
    matches.remove(sorted(matches, key=lambda m: m["confirmation_date"])[1])
    with pytest.raises(ValueError):
        validate(before, missing)
