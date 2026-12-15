import csv
from datetime import timedelta

import pytest

from scripts.shoulders_sol import report
from shoulders.detector import RULES
from shoulders.synthetic import bars


@pytest.mark.parametrize("rule", RULES)
def test_sol_export_preserves_hs08_confirmation_and_anchors(tmp_path, rule):
    values = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16, 12.9, 10]
    x = bars(values if rule == RULES[0] else [40 - v for v in values])
    path = tmp_path / "sol.csv"
    at = x[-1].close_at
    assert report(x[:-1], at, path) == {}
    assert len(path.read_text().splitlines()) == 1
    assert report(x, at, path) == {rule: 1}
    with path.open() as stream:
        (row,) = csv.DictReader(stream)
    assert row["pattern"] == rule
    assert row["date_utc"] == str(x[-1].date)
    assert row["available_at"] == at.isoformat()
    assert [row[f"p{i}"] for i in range(1, 6)] == [str(b.date) for b in x[5:10]]
    with pytest.raises(ValueError):
        report(x, at - timedelta(seconds=1), path)
