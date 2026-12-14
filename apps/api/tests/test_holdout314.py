from collections import Counter

import numpy as np
import pytest

from dataset import expand18 as ex
from dataset import labels18 as lab
from dataset.sample18 import CUT, ROOT


def test_new_pairs_never_reuse_any_pilot_asset():
    from dataset import holdout314 as h

    for symbol in ("SOL", "BTC", "ROSE"):
        with pytest.raises(ValueError, match="pilot"):
            list(h.series({symbol: "test"}))


def test_confirmation_panel_excludes_all_prior_assets():
    from dataset import holdout314 as h

    with pytest.raises(ValueError, match="pilot"):
        list(h.series({"ABT": "test"}, round_id="315"))
    if not (ROOT / ".local/holdout315").is_dir():
        pytest.skip("No private archive")
    cases = h.sample("315")
    ex.check_disjoint(cases)
    assert len(cases) == 224 and len({c.asset for c in cases}) == 40
    assert sum(len(c.ask) for c in cases) == 960
    assert not {c.asset for c in cases}.intersection(lab.read(h.REF / "inputs.json"))
    assert all(c.split == "test" for c in cases)


def test_new_batch_has_only_unseen_disjoint_held_out_windows():
    if not (ROOT / ".local/holdout314").is_dir():
        pytest.skip("No private archive")
    from dataset import holdout314 as h

    cases = h.sample()
    ex.check_disjoint(cases)
    assert len(cases) == 336
    assert len({c.asset for c in cases if c.family is None}) == 48
    assert all(c.split == "test" and c.day >= CUT for c in cases)
    assert Counter(c.family for c in cases) == {
        None: 48,
        0: 32,
        1: 48,
        2: 16,
        3: 24,
        4: 24,
        5: 48,
        6: 48,
        7: 24,
        8: 24,
    }
    assert len(np.unique(np.stack([c.x for c in cases]), axis=0)) == 336
    y, _ = lab.pilot(cases, h.REF / "pilot.json")
    assert (y != -2).sum() == 1440
    assert ((y != -2).sum(axis=0) >= 64).all()
