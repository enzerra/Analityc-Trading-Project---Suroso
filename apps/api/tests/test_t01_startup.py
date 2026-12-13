from importlib.util import find_spec

from fastapi.testclient import TestClient


def test_t01_openapi_without_credentials(monkeypatch):
    monkeypatch.delenv("COINGECKO_API_KEY", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert find_spec("app") is not None, "BackSketch API missing"
    from app.main import app

    with TestClient(app) as client:
        result = client.get("/openapi.json")
    assert result.status_code == 200
    assert result.json()["info"]["title"] == "BackSketch"
    assert result.json()["info"]["version"].startswith("1.")
