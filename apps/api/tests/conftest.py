from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from alembic import command
from app.config import Settings
from app.main import create_app


@pytest.fixture(autouse=True)
def research_sessions(monkeypatch):
    # Existing offline research fixtures exercise anonymous demo session behavior.
    monkeypatch.setenv("AUTH_REQUIRED", "false")


@pytest.fixture
def db():
    settings = Settings()
    schema = "test_" + uuid4().hex
    admin = create_engine(settings.db_url)
    engine = create_engine(settings.db_url, connect_args={"options": f"-csearch_path={schema}"})
    with admin.begin() as conn:
        conn.execute(CreateSchema(schema))
    try:
        with engine.begin() as conn:
            cfg = Config("alembic.ini")
            cfg.attributes["connection"] = conn
            command.upgrade(cfg, "head")
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))
        admin.dispose()


def ohlc(day, price):
    close_at = datetime.combine(day + timedelta(days=1), datetime.min.time(), UTC)
    return [int(close_at.timestamp() * 1000), price, price + 1, price - 1, price]


@pytest.fixture
def bars():
    prices = [100, 90, 80, 90, 100, 101, 102, 103, 104, 105, 106, 110]
    return [ohlc(date(2025, 1, 1) + timedelta(days=i), p) for i, p in enumerate(prices)]


@pytest.fixture
def client(db, bars):
    app = create_app(Settings(coingecko_api_key=None), db)
    app.state.fetch = lambda start, end, deadline: bars
    with TestClient(app, base_url="https://api.test") as c:
        yield c
