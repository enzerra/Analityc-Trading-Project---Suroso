"""Local side-by-side demo. Isolates version 3.1 sessions and templates from port 8100."""

import json
from datetime import UTC, date, datetime

from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command
from app.config import ROOT, Settings
from app.main import create_app
from app.market import MarketSeries, coverage, parse

T35 = "0ea8d7b3462b09f2cc634be7c1c2b026168a4b38e0fde2ba54e4ed6c4f082567"


def frozen_source(folder, live):
    files = sorted(folder.glob("ohlc_*.json"))
    if not files:
        return live
    start, end = date(2022, 1, 1), date(2025, 12, 31)
    raw = [row for f in files for row in json.loads(f.read_bytes())]
    bars = parse(raw, start, end)
    snapshot = MarketSeries(
        coverage=coverage(start, end, [b.date for b in bars]),
        bars=bars,
        fetched_at=datetime.now(UTC),
        dataset_hash="",
        warnings=[],
    )
    if snapshot.checksum() != T35:
        raise ValueError("Unexpected T35 snapshot")

    def fetch(left, right, deadline):
        if start <= left <= right <= end:
            return raw
        return live(left, right, deadline)

    return fetch


def create():
    settings = Settings(matching_engine_version="3.1.5", algorithm="dtw")
    db = create_engine(
        settings.db_url,
        connect_args={"options": "-csearch_path=backsketch_methods"},
        pool_pre_ping=True,
        hide_parameters=True,
    )
    with db.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS backsketch_methods"))
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        command.check(cfg)
    api = create_app(settings, db)
    # A browser shares cookies between both loopback ports.
    api.state.session_cookie = "bs_methods_session"
    api.state.fetch = frozen_source(ROOT / ".local/history/T35", api.state.fetch)
    return api
