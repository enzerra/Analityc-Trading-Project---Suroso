"""Test the browser against the real API and an isolated PostgreSQL schema."""

import os
import socket
import subprocess
from datetime import UTC, datetime
from threading import Thread
from time import monotonic, sleep

import pytest
import uvicorn
from fastapi.testclient import TestClient

from app.config import ROOT, Settings
from app.main import create_app
from app.market import days
from app.schemas import DAY


def test_frontend_routes():
    with TestClient(create_app()) as client:
        assert "Open workspace" in client.get("/").text
        html = client.get("/workspace/index.html?pattern=double&view=compare")
        assert 'name="backsketch-api" content="/api/v1"' in html.text
        for path in (
            "/index.html",
            "/style.css",
            "/universe.js",
            "/assets/mark.svg",
            "/workspace/",
            "/workspace/api.js",
            "/workspace/scan-worker.js",
        ):
            assert client.get(path).status_code == 200
        for path in ("/.env", "/tests/browser.cjs", "/workspace/%2e%2e/%2e%2e/tests/browser.cjs"):
            assert client.get(path).status_code == 404
        assert client.get("/api/v1/coins?pattern=double").status_code == 422


def test_empty_cache_without_provider(db):
    with TestClient(create_app(Settings(coingecko_api_key=None), db)) as client:
        coins = client.get("/api/v1/coins")
        assert coins.headers["X-BackSketch-Market"] == "unconfigured"
        assert coins.json()["items"][0]["coverage"] is None
        assert client.get("/api/v1/strategies").status_code == 200


def fixture_prices(start, end, deadline):
    # A synthetic 10-day cycle. Never touch the provider or the regular market cache.
    bars = []
    for day in days(start, end):
        p = 90 + 4 * abs((day.toordinal() % 10) - 5)
        close = datetime.combine(day + DAY, datetime.min.time(), UTC)
        bars.append([int(close.timestamp() * 1000), p, p + 1, p - 1, p])
    return bars


@pytest.mark.skipif(os.getenv("BACKSKETCH_BROWSER") != "1", reason="Requires Playwright")
def test_browser(db):
    api = create_app(Settings(coingecko_api_key=None, matching_engine_version="3.1.5"), db)
    api.state.fetch = fixture_prices
    stamp = datetime.now(UTC)
    api.state.depth.read = lambda: {
        "pair": "SOL/USD",
        "source": "coingecko",
        "fetched_at": stamp,
        "markets": [
            {"id": "qa", "exchange": "QA", "up": 210, "down": 300, "last": 99, "timestamp": stamp}
        ],
    }
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(api, log_level="warning"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            limit = monotonic() + 10
            while not server.started:
                assert thread.is_alive() and monotonic() < limit
                sleep(0.05)
            subprocess.run(
                ["node", "tests/integration.cjs", url],
                cwd=ROOT / "apps" / "web",
                timeout=150,
                check=True,
            )
        finally:
            server.should_exit = True
            thread.join(timeout=10)
