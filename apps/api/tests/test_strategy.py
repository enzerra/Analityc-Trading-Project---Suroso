from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi.testclient import TestClient

ROOT = "/api/v1/strategies"
PATTERN = {
    "expected_version": 0,
    "duration_days": 4,
    "points": [{"t": 0, "p": 100}, {"t": 2, "p": 80}, {"t": 4, "p": 100}],
    "prediction": {"direction": "up"},
    "source_start": "2024-01-01",
    "source_end": "2024-01-05",
}


def key():
    return {"Idempotency-Key": str(uuid4())}


def create(c, headers=None):
    c.get("/api/v1/coins")
    r = c.post(ROOT, headers=headers or key(), json={"name": " V "})
    assert r.status_code == 201, r.text
    return r.json()


def put(c, sid, direction="bullish", **opts):
    pred = {"direction": "up" if direction == "bullish" else "down"}
    return c.put(f"{ROOT}/{sid}/patterns/{direction}", json=PATTERN | {"prediction": pred} | opts)


def test_t10_create(client):
    headers = key()
    result = create(client, headers)
    assert result["name"] == "V"
    assert result["patterns"] == {"bullish": None, "bearish": None}
    put(client, result["id"])
    assert create(client, headers) == result
    assert client.post(ROOT, headers=headers, json={"name": "X"}).status_code == 409
    for name in (" ", "X" * 81):
        assert client.post(ROOT, headers=key(), json={"name": name}).status_code == 422


def test_t11_t12_versions(client):
    sid = create(client)["id"]
    first = put(client, sid).json()
    assert first["version"] == 1
    assert put(client, sid).json() == first
    assert put(client, sid, "bearish").json()["version"] == 1

    def modify(p):
        return put(
            client, sid, expected_version=1, points=PATTERN["points"][:2] + [{"t": 4, "p": p}]
        )

    with ThreadPoolExecutor(2) as pool:
        edits = list(pool.map(modify, [102, 104]))
    assert sorted(r.status_code for r in edits) == [200, 409]
    active = next(r.json() for r in edits if r.status_code == 200)
    assert active["version"] == 2 and active["pattern_id"] != first["pattern_id"]
    found = next(x for x in client.get(ROOT).json()["items"] if x["id"] == sid)
    assert found["patterns"]["bullish"] == active
    assert found["patterns"]["bearish"]["version"] == 1
    with TestClient(client.app, base_url="https://api.test") as other:
        assert other.get(ROOT).status_code == 401
        other.get("/api/v1/coins")
        assert all(x["id"] != sid for x in other.get(ROOT).json()["items"])
        assert put(other, sid).status_code == 403


def test_t11_invalid(client):
    sid = create(client)["id"]
    for opts in [
        {"points": [{"t": t, "p": 10} for t in (0, 2, 4)]},
        {"points": [{"t": t, "p": t + 1} for t in (0, 0, 4)]},
        {"points": [{"t": t, "p": t - 1} for t in (0, 2, 4)]},
        {"source_end": "2099-01-01", "source_start": "2098-12-28"},
        {"source_end": "2024-01-04"},
        {"rule_type": "double_top"},
        {"prediction": {"direction": "down"}},
    ]:
        assert put(client, sid, **opts).status_code == 422
    assert put(client, sid).json()["version"] == 1
