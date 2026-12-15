"""Fixture kausal dan uji kesetaraan filter sebelum menjalankan pasar."""

from dataclasses import replace
from datetime import timedelta

import pytest

from ..hs06.detector import HS, IH
from ..hs07 import detector as prior
from ..hs07.calibrate import locked
from ..synthetic import VALIDATION, bars, cases
from .detector import WEIGHTS, Profile, Quality, choose, efficiency, prepare, scan, select

ENGINE, CLOCK = locked()
Y = [10, 11, 12, 13, 14, 16, 13, 20, 13, 16]
CFG = Profile("balanced", 50)


def run(x, wide=False):
    return scan(x, ENGINE, CLOCK, CFG, asof=x[-1].close_at, wide=wide)


def pool(x, wide=False):
    return list(prepare(x, ENGINE, CLOCK, asof=x[-1].close_at, wide=wide))


def test_components_and_bounds():
    assert efficiency([2, 3, 4], 0, 2) == 1 and efficiency([2, 2, 2], 0, 2) == 0
    assert efficiency([2, 4, 3, 6], 0, 3) == pytest.approx(4 / 6)
    for name, weights in WEIGHTS.items():
        assert sum(weights) == 100
        for z in (0, 0.25, 1):
            assert Quality(*([z] * 6)).score(Profile(name, 0)) == 100 * z
    x = bars(Y + [10])
    r, d, options = pool(x)[-1]
    assert r == HS and d == x[-1].date and len(options) == 1
    a = options[0]
    assert len(a.accepted) > 1
    assert a.components.duration == a.components.clean == 1
    assert (
        a.components.support
        == len(
            set(prior.base.SCALES).intersection(
                dict(prior.base.day_options(x, ENGINE[0], ENGINE[2]))[HS].levels[a.anchors]
            )
        )
        / 3
    )


def test_tie_quality_gate_and_head_lock():
    x = bars(Y + [10])
    _, d, opts = pool(x)[-1]
    a = replace(opts[0], components=Quality(*([0.5] * 6)))
    b = replace(
        a,
        shape=replace(
            a.shape,
            swing=replace(
                a.shape.swing, anchors=(a.anchors[0] - timedelta(days=1), *a.anchors[1:])
            ),
        ),
    )
    for choices in ((a, b), (b, a)):
        assert choose(choices, CFG, set()).chosen == a
    better = replace(b, components=Quality(*([0.9] * 6)))
    assert choose((a, better), CFG, set()).chosen == better
    assert choose((a, replace(better, accepted=())), CFG, set()).chosen == a
    assert not choose((a,), replace(CFG, threshold=51), set()).chosen
    events = list(
        select(
            [
                (HS, d, (a,)),
                (HS, d + timedelta(days=1), (better,)),
                (IH, d + timedelta(days=2), (better,)),
            ],
            CFG,
        )
    )
    assert [v.chosen for _, _, v in events] == [a, None, better]


@pytest.mark.parametrize("r", [HS, IH])
def test_mirror_lag_and_prefix(r):
    y = Y + [12.9, 10]
    if r == IH:
        y = [40 - t for t in y]
    x = bars(y)
    expected = [(r, x[-1].date, tuple(b.date for b in x[5:10]))]
    for wide in (True, False):
        assert not run(x[:-1], wide)
        assert run(x, wide) == expected == run(bars([v * 2 + 5 for v in y]), wide)
        assert not run(x[:7] + x[8:], wide)
        opts = pool(x, wide)[-1][-1]
        assert opts[0].timing == "follow" and opts[0].shape.swing.lag == 1
        for tail in ([9, 14, 15], [30, 10] * 21):
            z = run(bars(y + tail), wide)
            assert [e for e in z if e[1] <= x[-1].date] == expected
            assert len(z) == len({(t, a[2]) for t, _, a in z})


def test_unclosed_data_and_gap():
    x = bars(Y + [10])
    d = x[-1].close_at
    for seq, at in (
        (x, d - timedelta(seconds=1)),
        (x, d.replace(tzinfo=None)),
        (x + x[-1:], d),
        (x[::-1], d),
        ([x[0].model_copy(update={"low": 0})], d),
    ):
        with pytest.raises(ValueError):
            scan(seq, ENGINE, CLOCK, CFG, asof=at)


def test_synthetic_control_and_no_extra_permission():
    for rule, kind, _, _, values in cases(VALIDATION, count=2):
        x = bars(values)
        t = x[-1].close_at
        source = prior.retimed(prior.evidence(x, ENGINE, asof=t), CLOCK)
        expected = set()
        for r, d, frame in source:
            gate = ENGINE[1].ordinary if r == HS else ENGINE[1].inverse
            for v in (*frame.legacy, *frame.additions.values()):
                if v.passes(gate):
                    expected.add((r, d, v.anchors))
        eligible = {(r, d, v.anchors) for r, d, p in pool(x) for v in p if v.accepted}
        expanded = {(r, d, v.anchors) for r, d, p in pool(x, True) for v in p if v.accepted}
        assert eligible == expected and eligible <= expanded
        assert set(run(x)) <= eligible
        if kind in ("unbroken", "early", "flat", "wrong_trend"):
            assert not any((r, d) == (rule, x[-1].date) for r, d, _ in run(x))
