"""Match the locked study event by event over the HTTP and PostgreSQL path.

Opt-in. Fixtures only, even when an external API key is configured.
"""

import json
import os
from datetime import date
from pathlib import Path
from uuid import UUID

import pytest
from test_strategy import ROOT
from test_validation import HOLDOUT, LABELS, fetch_matches, request_run

from app.runs import replay
from review.report import v3_reference
from review.study import CHECKSUM


@pytest.mark.live
@pytest.mark.parametrize(
    "folder,start,end,checksum,panels",
    [
        ("BACKSKETCH_REVIEW_DIR", "2020-04-10", "2021-12-31", CHECKSUM, [("T41", 2020, 2021)]),
        (
            "BACKSKETCH_OHLC_DIR",
            "2022-01-01",
            "2025-12-31",
            LABELS["dataset_hash"],
            [("2022-2024", 2022, 2024), ("2025", 2025, 2025)],
        ),
        (
            "BACKSKETCH_HOLDOUT_DIR",
            "2026-01-01",
            "2026-11-30",
            HOLDOUT["dataset_hash"],
            [("2026", 2026, 2026)],
        ),
    ],
)
def test_v3_history(client, db, folder, start, end, checksum, panels):
    if not os.getenv(folder):
        pytest.skip(f"Missing private input {folder}")
    raw = [
        r
        for f in sorted(Path(os.environ[folder]).glob("ohlc_*.json"))
        for r in json.loads(f.read_text())
    ]
    assert raw
    state = client.app.state
    state.settings.matching_engine_version = "3.0.0"
    state.settings.algorithm = "dtw"
    state.fetch = lambda *_: raw
    client.get("/api/v1/coins").raise_for_status()
    series = client.get("/api/v1/market/solana", params={"start": start, "end": end})
    assert series.raise_for_status().json()["dataset_hash"] == checksum
    state.fetch = lambda *_: pytest.fail("unexpected external call")
    catalog = client.get(ROOT).raise_for_status().json()["items"]
    reference = v3_reference()
    for panel, left, right in panels:
        observed = {}
        for strategy in catalog:
            saved = request_run(
                client,
                strategy["id"],
                start_date=max(start, f"{left}-01-01"),
                end_date=min(end, f"{right}-12-31"),
            )
            assert saved["engine_version"] == "3.0.0"
            matches = fetch_matches(client, saved)
            replayed, summary, warnings, counts = replay(db, UUID(saved["id"]))
            assert summary.model_dump(mode="json") == saved["summary"]
            assert warnings == saved["warnings"]
            assert {d: c.model_dump() for d, c in counts.items()} == saved["counts"]
            by_date = {(m.direction, m.confirmation_date): m for m in replayed}
            assert len(matches) == len(by_date) == len(replayed)
            for match in matches:
                rule = strategy["patterns"][match["direction"]]["rule_type"]
                day = date.fromisoformat(match["confirmation_date"])
                event = by_date[(match["direction"], day)]
                assert event.model_dump(mode="json", exclude={"id"}) == {
                    k: v for k, v in match.items() if k != "id"
                }
                if rule.startswith("double"):
                    assert len(event.evidence.pivots) == 3
                    assert all(p.date < p.confirmed_on <= day for p in event.evidence.pivots)
                change = event.return_pct
                assert (rule, day) not in observed
                observed[rule, day] = (
                    ""
                    if change is None
                    else "up"
                    if change > 0
                    else "down"
                    if change < 0
                    else "flat"
                )
        assert observed == reference[panel]
        print(panel, len(observed), "events verified with D+14 and offline replay")
