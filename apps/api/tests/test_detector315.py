"""Reject malformed patterns without discarding valid formations in the opposite direction."""

from uuid import UUID

import pytest
from test_engine_v2 import bars, pattern
from test_methods_api import catalog, seed, submit
from test_presets import sample, scan

from app.engine.matching import scan as match
from app.engine.presets import METHOD_PROFILES
from app.runs import replay


@pytest.fixture(params=[False, True])
def mirror(request):
    return request.param


def check(k, rows, mirror):
    return scan(k, rows, mirror, preset=METHOD_PROFILES["3.1.5"])[0]


def test_line_must_bound_the_whole_triangle_including_large_wicks(mirror):
    rows = sample(3)
    assert check(3, rows, mirror)
    rows[27] = (100, 102, 89, 100)
    assert not check(3, rows, mirror)


def test_repeated_visits_must_be_comparable_in_duration(mirror):
    rows = sample(4)
    assert check(4, rows, mirror)
    rows[15], rows[21] = rows[21], rows[15]
    rows[20], rows[23] = rows[23], rows[20]
    assert not check(4, rows, mirror)


def test_support_rejects_a_recent_deep_excursion_below_the_zone(mirror):
    rows = sample(0)
    rows[-2] = (100, 102, 86, 100)
    assert not check(0, rows, mirror)
    rows[-2] = (100, 102, 90, 100)
    assert check(0, rows, mirror)
    rows[23] = (100, 102, 80, 100)
    assert not check(0, rows, mirror)


def test_neckline_cannot_have_one_disproportionate_shoulder(mirror):
    def candidates(right):
        values = [125, 120, 115, 110, 105, 95, 100, 85, 100, right, 104]
        source = bars([210 - x if mirror else x for x in values])
        p = pattern("head_shoulders" if mirror else "inverse_head_shoulders")
        return match(source, p, 85, "dtw", preset=METHOD_PROFILES["3.1.5"])[0]

    assert candidates(95)
    assert not candidates(97.4)


def test_conservative_snapshot_survives_replay(client, db):
    seed(client)
    data = submit(client, catalog(client, "3.1.5"), 2)
    assert data["config"]["rule_profile"]["revision"] == "ohlc-6"
    catalog(client, "3.1.4")
    assert replay(db, UUID(data["id"]))[1].model_dump() == data["summary"]
