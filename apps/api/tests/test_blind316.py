"""Contracts for independent cut-off review, unrelated to detector predictions."""

from datetime import date, timedelta

import numpy as np
import pytest

from scripts import blind316 as blind


@pytest.fixture
def packet(tmp_path):
    # Synthetic monotonic prices expose accidental indexing one day after D.
    days = [date(2026, 5, 10) + timedelta(i) for i in range(206)]
    prices = np.arange(1, len(days) + 1)
    file = tmp_path / "bars.npz"
    np.savez(
        file,
        close_at=[f"{d}T00:00:00Z" for d in days],
        open=prices,
        high=prices + 2,
        low=prices,
        close=prices + 1,
        volume=prices,
    )
    return blind.sample(file)


def test_packet_ends_on_d_and_shares_no_candles_between_cohorts(packet):
    assert len(packet) == 60
    assert len({row["day"] for row in packet}) == 60
    for row in packet:
        assert len(row["bars"]) == 38
        last = (date.fromisoformat(row["day"]) - date(2026, 5, 9)).days + 1
        assert row["bars"][-1] == [last, last + 2, last, last + 1]
    assert all("2026-06-15" <= row["day"] <= "2026-09-24" for row in packet[:30])
    assert [row["day"] for row in packet[30:]] == [f"2026-11-{d:02}" for d in range(1, 31)]


def test_rendered_chart_responds_to_wick_only_change(packet):
    row = packet[-1]
    original = blind.chart(row["bars"])
    row["bars"][-1][1] *= 2
    assert original != blind.chart(row["bars"])


@pytest.fixture
def form(packet):
    return {
        "packet_sha256": blind.digest(packet),
        "source": "human",
        "reviewer": "A",
        "answers": [
            {
                "id": 60,
                "pattern": "double_top",
                "status": "valid",
                "start": 21,
                "pivots": [22, 29, 34],
                "reason": "Two peaks, intervening low broken",
            },
            {
                "id": 59,
                "pattern": "double_top",
                "status": "uncertain",
                "start": 20,
                "pivots": [],
                "reason": "Borderline",
            },
        ],
    }


def test_preserves_uncertain_and_skipped_without_imputing_negatives(packet, form):
    positive, unsure = blind.decode(packet, form)["labels"]
    assert positive["start"] == "2026-11-13"
    assert positive["pivots"] == ["2026-11-14", "2026-11-21", "2026-11-26"]
    assert positive["confirmed_at"] == "2026-12-01T00:00:00Z"
    assert positive["end"] == positive["day"] == "2026-11-30"
    assert unsure["status"] == "uncertain"
    assert unsure["confirmed_at"] is None


@pytest.mark.parametrize(
    "field, value",
    [
        ("start", 23),
        ("pivots", []),
        ("pivots", [24, 39]),
        ("reason", " "),
        ("id", 0),
        ("pattern", "any"),
        ("status", "blank"),
    ],
)
def test_rejects_malformed_or_future_marks(packet, form, field, value):
    form["answers"][0][field] = value
    with pytest.raises(ValueError):
        blind.decode(packet, form)


def test_rejects_duplicate_answers_and_changed_packet(packet, form):
    form["answers"].append(form["answers"][0])
    with pytest.raises(ValueError):
        blind.decode(packet, form)
    form["answers"].pop()
    packet[0]["bars"][0][1] += 1
    with pytest.raises(ValueError):
        blind.decode(packet, form)


def test_consensus_requires_distinct_humans_and_two_definite_votes(packet, form):
    a = blind.decode(packet, form)
    b = blind.decode(packet, form | {"reviewer": "B"})
    assert len(blind.consensus(a, b)["labels"]) == 1
    for other in [a, b | {"source": "ai"}, b | {"source": "automatic"}]:
        with pytest.raises(ValueError):
            blind.consensus(a, other)
    b["labels"][0]["status"] = "invalid"
    assert not blind.consensus(a, b)["labels"]


def test_pilot_requires_each_answer_explicit_and_mapped_to_correct_pattern(packet):
    votes = [["-" * 18] for _ in packet]
    votes[-1] = ["-" * 14 + "+-?-", "37 38|Engulfed", "38|Small"]
    ballot = {
        "source": "ai",
        "reviewer": "pilot",
        "packet_sha256": blind.digest(packet),
        "votes": votes,
    }
    labels = blind.pilot(packet, ballot)["labels"]
    assert len(labels) == 1080
    assert labels[-4]["pattern"] == "bullish_engulfing"
    assert labels[-4]["pivots"] == ["2026-11-29", "2026-11-30"]
    assert labels[-2]["status"] == "uncertain"
    votes[0] = ["-" * 17]
    with pytest.raises(ValueError):
        blind.pilot(packet, ballot)


def test_human_packet_omits_dates_and_other_labels(packet):
    first = packet[:1]
    view = blind.human_packet(first, "A")
    assert view["reviewer"] == "A"
    assert view["packet_sha256"] == blind.digest(first)
    assert len(view["charts"]) == 1
    assert set(view) == {"reviewer", "packet_sha256", "charts", "patterns"}
    assert first[0]["day"] not in str(view)
    assert len(view["patterns"]) == 18


def test_freeze_is_idempotent_but_never_overwrites(tmp_path):
    file = tmp_path / "test.json"
    checksum = blind.freeze(file, {"a": 1})
    assert blind.freeze(file, {"a": 1}) == checksum
    with pytest.raises(ValueError):
        blind.freeze(file, {"a": 2})
