from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_t02_defaults_and_rejections():
    from app.schemas import RunRequest

    payload = {
        "strategy_id": uuid4(),
        "coin_id": "solana",
        "directions": ["bullish"],
        "start_date": "2022-01-01",
        "end_date": "2025-12-31",
    }
    run = RunRequest(**payload)
    assert (run.horizon_days, run.similarity_threshold, run.min_move_pct) == (14, 85, 0)
    assert run.start_date == date(2022, 1, 1)
    for invalid in (
        {"coin_id": "btc"},
        {"currency": "eur"},
        {"timeframe": "1h"},
        {"horizon_days": 8},
        {"directions": ["bullish"] * 2},
        {"directions": []},
        {"similarity_threshold": 101},
        {"min_move_pct": -1},
        {"owner_id": 1},
        {"end_date": "2026-01-01"},
        {"end_date": "2021-12-31"},
        {"start_date": "1700000000"},
        {"start_date": "2022-01-01T00:00:00"},
    ):
        with pytest.raises(ValidationError):
            RunRequest(**(payload | invalid))


def test_t02_t03_guards():
    from app.main import app

    with TestClient(app, base_url="https://api.test") as c:
        url = "/api/v1/backtests"
        bad = c.post(url, json={}, headers={"Origin": "https://foreign.invalid"})
        assert bad.status_code == 403 and bad.json()["error"]["code"] == "FORBIDDEN"
        assert bad.headers["X-Request-ID"]
        assert c.post(url, json={"a": "x" * 65536}).status_code == 413
        assert c.post(url, content="text").status_code == 415
        assert c.get("/api/v1/coins?coin_id=bitcoin").status_code == 422
        assert c.get("/api/v1/market/bitcoin").json()["error"]["code"] == "UNSUPPORTED_ASSET"


def test_t03_sessions_and_t07_coins(client, db):
    from sqlalchemy import update

    from app.tables import sessions

    response = client.get("/api/v1/coins")
    assert response.status_code == 200
    assert response.json()["items"] == [
        {
            "coin_id": "solana",
            "symbol": "SOL",
            "name": "Solana",
            "currency": "usd",
            "resolution": "1d",
            "coverage": None,
        }
    ]
    cookie = client.cookies["bs_session"]
    assert (
        "HttpOnly" in response.headers["set-cookie"] and "Secure" in response.headers["set-cookie"]
    )
    client.get("/api/v1/coins")
    assert client.cookies["bs_session"] == cookie
    with db.begin() as conn:
        from datetime import UTC, datetime

        conn.execute(update(sessions).values(expires_at=datetime(2020, 1, 1, tzinfo=UTC)))
    client.get("/api/v1/coins")
    assert client.cookies["bs_session"] != cookie
    with TestClient(client.app, base_url="https://api.test") as other:
        other.get("/api/v1/coins")
        assert other.cookies["bs_session"] != client.cookies["bs_session"]


def test_t30_t38_migration_roundtrip(db):
    from alembic.config import Config
    from sqlalchemy import func, select

    from alembic import command
    from app.tables import patterns, strategies

    with db.begin() as conn:
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = conn
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
        command.upgrade(cfg, "head")
        assert conn.scalar(select(func.count()).select_from(strategies)) == 9
        assert conn.scalar(select(func.count()).select_from(patterns)) == 18


def test_t31_allowed_origin_and_logs(client, caplog):
    import logging

    caplog.set_level(logging.INFO)
    url = "/api/v1/coins"
    r = client.get(url, headers={"Origin": "http://localhost:3000"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert r.headers["access-control-allow-credentials"] == "true"
    assert (
        "access-control-allow-origin"
        not in client.get(url, headers={"Origin": "https://bad.invalid"}).headers
    )
    cookie = client.cookies["bs_session"]
    assert cookie not in r.text and cookie not in caplog.text
