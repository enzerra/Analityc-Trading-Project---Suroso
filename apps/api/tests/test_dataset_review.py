from datetime import date

import pytest


def test_packet_blinds_time_and_rejects_foreign_answers():
    from dataset.annotation import answers, packet

    charts = {date(2024, 1, day): [0.5] * 17 for day in range(1, 6)}
    a = packet(charts, "demo", "A")
    b = packet(charts, "demo", "B")
    assert not set(a["cases"]) & set(b["cases"])
    assert "2024-01" not in str(a)
    code = next(iter(a["cases"]))
    saved = {"reviewer": "A", "batch": a["batch"], "answers": {code: "DB"}}
    assert list(answers(saved, charts, "demo", "A").values()).count("DB") == 1
    assert list(answers(saved, charts, "demo", "A").values()).count("?") == 4
    with pytest.raises(ValueError):
        answers(saved, charts, "demo", "B")
    with pytest.raises(ValueError):
        answers(saved | {"answers": {code: "bad"}}, charts, "demo", "A")
    with pytest.raises(ValueError):
        answers(saved | {"answers": {next(iter(b["cases"])): "NONE"}}, charts, "demo", "A")


def test_partial_consensus_keeps_only_same_explicit_labels():
    from dataset.annotation import combine, packet
    from review.panel import blind

    charts = {date(2024, 1, i): [0.25] * 17 for i in range(1, 6)}
    files = []
    for role, labels in (("A", ["DB", "NONE", "HS", "?"]), ("B", ["DB", "NONE", "DT", "IH", "DB"])):
        panel = packet(charts, "demo", role)
        codes = {day: id for id, day in blind(charts, "demo", role).items()}
        files.append(
            {
                "reviewer": role,
                "batch": panel["batch"],
                "answers": {codes[d]: label for d, label in zip(charts, labels, strict=False)},
            }
        )
    merged = combine(charts, "demo", *files)
    assert merged.tolist() == [[1, 0, 0, 0], [0, 0, 0, 0], [-1] * 4, [-1] * 4, [-1] * 4]
