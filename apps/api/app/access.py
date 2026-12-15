"""Exchange verified logins for revocable, opaque Xemem sessions."""

import hashlib
import hmac
import re
import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from typing import Literal

import base58
import jwt
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from eth_keys import keys
from eth_keys.exceptions import BadSignature, ValidationError
from eth_utils import is_address, keccak, to_checksum_address
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from app.errors import ApiError, invalid

router = APIRouter(prefix="/api/v1/auth", tags=["Access"])
SESSION = "xm_session"
CHALLENGE = "xm_challenge"


class Status(BaseModel):
    required: bool
    authenticated: bool
    method: str | None
    app_id: str


class Judge(BaseModel):
    code: SecretStr = Field(max_length=16)


class PrivyLogin(BaseModel):
    token: SecretStr = Field(max_length=8192)


class Account(BaseModel):
    chain: Literal["ethereum", "solana"]
    address: str | None = Field(default=None, min_length=1, max_length=64)
    chain_id: int = Field(default=1, ge=1, le=2**53 - 1)


class Challenge(BaseModel):
    message: str
    sign_in: dict[str, str] | None = None


class Proof(BaseModel):
    address: str | None = Field(default=None, min_length=32, max_length=44)
    signature: str = Field(pattern=r"^0x[0-9a-fA-F]{128,130}$")


def denied():
    return ApiError(401, "LOGIN_FAILED", "Invalid or expired login.")


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def lookup(request):
    token = request.cookies.get(SESSION, "")
    if len(token) != 43:
        return None
    with request.app.state.db.connect() as db:
        return db.execute(
            text("""
            SELECT owner_id, method FROM login_sessions
            WHERE token_hash=:key AND expires_at>now()
        """),
            {"key": digest(token)},
        ).first()


class LoginGuard:
    """Authenticate only after basic request and origin validation."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope, receive)
            path = request.url.path
            protected = (
                path.startswith("/api/") and not path.startswith("/api/v1/auth/")
            ) or path in {"/workspace/liquidations.json", "/workspace/depth.json"}
            if protected:
                user = await run_in_threadpool(lookup, request)
                if not user:
                    return await denied().response()(scope, receive, send)
                request.state.authorized_owner = user.owner_id
        return await self.app(scope, receive, send)


def status(request, method=None):
    state = request.app.state
    return Status(
        required=state.login_required,
        authenticated=bool(method),
        method=method,
        app_id=state.settings.privy_app_id,
    )


@router.get("/session")
def session(request: Request) -> Status:
    current = lookup(request)
    return status(request, current.method if current else None)


def cookie(response, request, name, value, age):
    response.set_cookie(
        name,
        value,
        httponly=True,
        samesite="lax",
        max_age=age,
        secure=request.app.state.settings.vercel or request.url.scheme == "https",
    )


def revoke(db, request):
    db.execute(
        text("DELETE FROM login_sessions WHERE token_hash=:key"),
        {"key": digest(request.cookies.get(SESSION, ""))},
    )


@router.post("/logout")
def logout(request: Request, response: Response) -> Status:
    with request.app.state.db.begin() as db:
        revoke(db, request)
        db.execute(
            text("DELETE FROM login_challenges WHERE token_hash=:key"),
            {"key": digest(request.cookies.get(CHALLENGE, ""))},
        )
    response.delete_cookie(SESSION)
    response.delete_cookie(CHALLENGE)
    return status(request)


def issue(request, response, method, subject):
    token = secrets.token_urlsafe(32)
    owner = digest(f"xemem:{method}:{subject}")
    with request.app.state.db.begin() as db:
        revoke(db, request)
        db.execute(text("DELETE FROM login_sessions WHERE expires_at<=now()"))
        db.execute(
            text("""
            INSERT INTO demo_sessions(token_hash,expires_at) VALUES(:owner,now()+interval '1 day')
            ON CONFLICT(token_hash) DO UPDATE SET expires_at=EXCLUDED.expires_at
        """),
            {"owner": owner},
        )
        db.execute(
            text("""
            INSERT INTO login_sessions(token_hash,owner_id,method,expires_at)
            VALUES(:key,:owner,:method,now()+interval '1 day')
        """),
            {"key": digest(token), "owner": owner, "method": method},
        )
    cookie(response, request, SESSION, token, 86400)
    return status(request, method)


def limit(request, method, maximum):
    ip = request.client.host if request.client else "unknown"
    if request.app.state.settings.vercel:
        ip = request.headers.get("x-vercel-forwarded-for", ip).split(",")[0].strip()
    bucket = digest(method + ":" + ip)
    with request.app.state.db.begin() as db:
        db.execute(text("DELETE FROM login_attempts WHERE expires_at<=now()"))
        count = db.scalar(
            text("""
            INSERT INTO login_attempts(bucket, attempts, expires_at)
            VALUES(:bucket,1,now()+interval '1 minute')
            ON CONFLICT(bucket) DO UPDATE SET attempts=login_attempts.attempts+1
            RETURNING attempts
        """),
            {"bucket": bucket},
        )
    if count > maximum:
        raise ApiError(429, "LOGIN_LIMIT", "Try again in one minute.", retry_after=60)
    return bucket


def hash_code(code, salt=None):
    salt = salt or secrets.token_bytes(16)
    value = hashlib.scrypt(code.encode(), salt=salt, n=16384, r=8, p=1, dklen=32)
    return salt.hex() + ":" + value.hex()


@router.post("/judge")
def judge(data: Judge, request: Request, response: Response) -> Status:
    configured = request.app.state.settings.judge_code_hash
    if not configured:
        raise ApiError(503, "JUDGE_DISABLED", "Judge access is not configured.")
    bucket = limit(request, "judge", 5)
    raw = data.code.get_secret_value().strip()
    expected = configured.get_secret_value()
    if not re.fullmatch(r"[A-Za-z0-9]{3} ?[A-Za-z0-9]{3}", raw):
        raise denied()
    salt = bytes.fromhex(expected.split(":")[0])
    if not hmac.compare_digest(hash_code(raw.replace(" ", "").upper(), salt), expected):
        raise denied()
    with request.app.state.db.begin() as db:
        db.execute(text("DELETE FROM login_attempts WHERE bucket=:b"), {"b": bucket})
    return issue(request, response, "judge", secrets.token_hex(32))


@lru_cache(maxsize=4)
def keyset(app_id):
    return jwt.PyJWKClient(f"https://auth.privy.io/api/v1/apps/{app_id}/jwks.json", timeout=5)


@router.post("/privy")
def privy(data: PrivyLogin, request: Request, response: Response) -> Status:
    limit(request, "privy", 15)
    app_id = request.app.state.settings.privy_app_id
    token = data.token.get_secret_value()
    try:
        if jwt.get_unverified_header(token).get("alg") != "ES256":
            raise denied()
        key = keyset(app_id).get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["ES256"],
            audience=app_id,
            issuer="privy.io",
            options={"require": ["exp", "iat", "sub", "aud", "iss", "sid"]},
        )
    except jwt.PyJWKClientConnectionError as exc:
        raise ApiError(503, "PRIVY_OFFLINE", "Privy is temporarily unavailable.") from exc
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise denied() from exc
    if (
        not claims["sub"].startswith("did:privy:")
        or not claims["sid"]
        or "linked_accounts" in claims
    ):
        raise denied()
    return issue(request, response, "privy", app_id + ":" + claims["sub"])


@router.post("/challenge")
def challenge(data: Account, request: Request, response: Response) -> Challenge:
    limit(request, "wallet", 20)
    native = data.chain == "solana" and data.address is None
    address = data.address or ""
    if native:
        chain_id = "mainnet"
    elif data.chain == "solana":
        try:
            if len(base58.b58decode(address)) != 32:
                raise ValueError
        except ValueError as exc:
            raise invalid("address") from exc
        chain_id = "mainnet"
    else:
        if not is_address(address):
            raise invalid("address")
        address = to_checksum_address(address)
        chain_id = str(data.chain_id)
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=5)
    origin = str(request.base_url).rstrip("/")
    fields = {
        "domain": request.url.netloc,
        "statement": "Sign in to Xemem. No transaction or gas fees.",
        "uri": origin,
        "version": "1",
        "chainId": chain_id,
        "nonce": secrets.token_hex(16),
        "issuedAt": now.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "expirationTime": expires.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
    }
    # SIWS allows Phantom to choose the account in the sign-in prompt.
    # Persist every other byte of the expected message on the server.
    message = (
        f"{fields['domain']} wants you to sign in with your {data.chain.title()} account:\n"
        f"{address}\n\n{fields['statement']}\n\n"
        f"URI: {origin}\nVersion: 1\nChain ID: {chain_id}\nNonce: {fields['nonce']}\n"
        f"Issued At: {fields['issuedAt']}\nExpiration Time: {fields['expirationTime']}"
    )
    token = secrets.token_urlsafe(32)
    with request.app.state.db.begin() as db:
        db.execute(
            text("DELETE FROM login_challenges WHERE expires_at<=now() OR token_hash=:old"),
            {"old": digest(request.cookies.get(CHALLENGE, ""))},
        )
        db.execute(
            text("""
            INSERT INTO login_challenges(token_hash,origin,chain,address,message,expires_at)
            VALUES (:key,:origin,:chain,:address,:message,:expires)
        """),
            {
                "key": digest(token),
                "origin": origin,
                "chain": data.chain,
                "address": address,
                "message": message,
                "expires": expires,
            },
        )
    cookie(response, request, CHALLENGE, token, 300)
    return Challenge(message=message, sign_in=fields if native else None)


@router.post("/wallet")
def wallet(data: Proof, request: Request, response: Response) -> Status:
    with request.app.state.db.begin() as db:
        row = db.execute(
            text("""
            DELETE FROM login_challenges WHERE token_hash=:key AND expires_at>now()
            AND origin=:origin RETURNING chain,address,message
        """),
            {
                "key": digest(request.cookies.get(CHALLENGE, "")),
                "origin": str(request.base_url).rstrip("/"),
            },
        ).first()
    if not row:
        raise denied()
    response.delete_cookie(CHALLENGE)
    address = row.address
    msg = row.message.encode()
    if not address and row.chain == "solana":
        if not data.address or not re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", data.address):
            raise denied()
        address = data.address
        header, rest = msg.split(b"\n", 1)
        msg = header + b"\n" + address.encode() + rest
    elif data.address is not None:
        raise denied()
    try:
        sig = bytes.fromhex(data.signature[2:])
        if row.chain == "solana":
            key = Ed25519PublicKey.from_public_bytes(base58.b58decode(address))
            key.verify(sig, msg)
        else:
            if len(sig) != 65 or sig[-1] not in (0, 1, 27, 28):
                raise denied()
            signature = keys.Signature(signature_bytes=sig[:64] + bytes([sig[-1] % 27]))
            payload = b"\x19Ethereum Signed Message:\n" + str(len(msg)).encode() + msg
            recovered = signature.recover_public_key_from_msg_hash(keccak(payload))
            if recovered.to_checksum_address() != row.address:
                raise denied()
    except (ValueError, InvalidSignature, BadSignature, ValidationError) as exc:
        raise denied() from exc
    return issue(request, response, row.chain, address)
