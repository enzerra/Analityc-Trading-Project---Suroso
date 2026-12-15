from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import base58
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from eth_keys import keys
from eth_utils import keccak
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import access
from app.config import Settings
from app.main import create_app

AUTH = "/api/v1/auth/"


@pytest.fixture
def secure(db):
    settings = Settings(auth_required=True, judge_code_hash=access.hash_code("ABC123"))
    with TestClient(create_app(settings, db), base_url="https://api.test") as client:
        yield client


def test_gate_judge_isolation_and_logout(secure, db):
    for path in ("/workspace/", "/workspace/index.html", "/workspace"):
        res = secure.get(path + "?preset=triangle", follow_redirects=False)
        assert res.status_code == 303 and "preset" in res.headers["location"]
    for path in ("/api/v1/coins", "/api/v1/aggregator/chart", "/workspace/liquidations.json"):
        assert secure.get(path).status_code == 401
    assert (
        secure.post(
            AUTH + "judge", json={"code": "ABC123"}, headers={"Origin": "https://other.test"}
        ).status_code
        == 403
    )
    res = secure.post(AUTH + "judge", json={"code": "abc 123"})
    assert res.json()["method"] == "judge"
    assert "HttpOnly" in res.headers["set-cookie"] and "Secure" in res.headers["set-cookie"]
    old = secure.cookies["xm_session"]
    assert secure.get("/workspace/").status_code == secure.get("/api/v1/coins").status_code == 200
    assert secure.post(AUTH + "logout", json={}).status_code == 200
    secure.cookies.set("xm_session", old, domain="api.test", path="/")
    assert secure.get("/api/v1/coins").status_code == 401
    assert secure.post(AUTH + "judge", json={"code": "ABC123"}).is_success
    with db.connect() as conn:
        assert conn.scalar(text("select count(*) from demo_sessions")) == 2


def test_judge_throttled(secure):
    for _ in range(5):
        assert secure.post(AUTH + "judge", json={"code": "BAD100"}).status_code == 401
    assert secure.post(AUTH + "judge", json={"code": "ABC123"}).status_code == 429


@pytest.mark.parametrize("chain", ["solana", "ethereum"])
def test_wallet_auth_is_bound_and_single_use(secure, chain, db):
    if chain == "solana":
        key = ed25519.Ed25519PrivateKey.generate()
        account = base58.b58encode(key.public_key().public_bytes_raw()).decode()
    else:
        key = keys.PrivateKey(b"\xab" * 32)
        account = key.public_key.to_checksum_address()
    for valid in (False, True, True):
        res = secure.post(AUTH + "challenge", json={"chain": chain, "address": account})
        msg = res.json()["message"].encode()
        assert b"api.test wants you to sign in" in msg
        if not valid:
            msg += b"invalid"
        if chain == "solana":
            sig = key.sign(msg)
        else:
            sig = key.sign_msg_hash(
                keccak(b"\x19Ethereum Signed Message:\n" + str(len(msg)).encode() + msg)
            ).to_bytes()
            sig = sig[:-1] + bytes([sig[-1] + 27])
        data = {"signature": "0x" + sig.hex()}
        token = secure.cookies["xm_challenge"]
        assert secure.post(AUTH + "wallet", json=data).status_code == (200 if valid else 401)
        secure.cookies.set("xm_challenge", token, domain="api.test", path="/")
        assert secure.post(AUTH + "wallet", json=data).status_code == 401
    with db.connect() as conn:
        assert conn.scalar(text("select count(*) from demo_sessions")) == 1


def test_privy_exchange(secure, monkeypatch):
    key = ec.generate_private_key(ec.SECP256R1())
    monkeypatch.setattr(
        jwt.PyJWKClient,
        "get_signing_key_from_jwt",
        lambda self, t: SimpleNamespace(key=key.public_key()),
    )
    now = datetime.now(UTC)
    claims = {
        "sub": "did:privy:test",
        "iss": "privy.io",
        "aud": secure.app.state.settings.privy_app_id,
        "iat": now,
        "exp": now + timedelta(minutes=10),
        "sid": "session",
    }
    for extra in (
        {"aud": "other"},
        {"iss": "other"},
        {"sub": "other"},
        {"exp": now - timedelta(minutes=1)},
        {},
    ):
        token = jwt.encode(claims | extra, key, algorithm="ES256")
        assert secure.post(AUTH + "privy", json={"token": token}).status_code == (
            401 if extra else 200
        )
    assert secure.get(AUTH + "session").json()["method"] == "privy"


def test_native_solana_bind_challenge_and_account(secure, db):
    private = ed25519.Ed25519PrivateKey.generate()
    address = base58.b58encode(private.public_key().public_bytes_raw()).decode()
    other = base58.b58encode(bytes(32)).decode()
    for case in ("wrong address", "changed domain", "expired", "valid"):
        challenge = secure.post(AUTH + "challenge", json={"chain": "solana"})
        assert challenge.status_code == 200
        fields = challenge.json()["sign_in"]
        assert fields["domain"] == "api.test" and fields["uri"] == "https://api.test"
        assert fields["issuedAt"].endswith("Z") and fields["expirationTime"].endswith("Z")
        message = (
            f"{fields['domain']} wants you to sign in with your Solana account:\n"
            f"{address}\n\n{fields['statement']}\n\nURI: {fields['uri']}\nVersion: 1\n"
            f"Chain ID: mainnet\nNonce: {fields['nonce']}\nIssued At: {fields['issuedAt']}\n"
            f"Expiration Time: {fields['expirationTime']}"
        )
        if case == "changed domain":
            message = message.replace("api.test", "other.test")
        if case == "expired":
            with db.begin() as conn:
                conn.execute(
                    text("UPDATE login_challenges SET expires_at=now()-interval '1 minute'")
                )
        proof = {
            "signature": "0x" + private.sign(message.encode()).hex(),
            "address": other if case == "wrong address" else address,
        }
        res = secure.post(AUTH + "wallet", json=proof)
        assert res.status_code == (200 if case == "valid" else 401)
        assert secure.post(AUTH + "wallet", json=proof).status_code == 401
    assert secure.post(AUTH + "challenge", json={"chain": "ethereum"}).status_code == 422
    assert secure.get(AUTH + "session").json()["method"] == "solana"
