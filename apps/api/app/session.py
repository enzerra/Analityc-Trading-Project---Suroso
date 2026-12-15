from datetime import UTC, datetime
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy import func, select

from app.errors import ApiError
from app.schemas import DAY
from app.tables import sessions


def lookup(request):
    if request.app.state.login_required:
        return getattr(request.state, "authorized_owner", None)
    token = request.cookies.get(request.app.state.session_cookie, "")
    if len(token) != 43:
        return None
    digest = sha256(token.encode()).hexdigest()
    with request.app.state.db.connect() as conn:
        return conn.scalar(
            select(sessions.c.token_hash).where(
                sessions.c.token_hash == digest, sessions.c.expires_at > func.now()
            )
        )


def begin_session(request: Request, response: Response):
    if lookup(request):
        return
    token = token_urlsafe(32)
    with request.app.state.db.begin() as conn:
        conn.execute(
            sessions.insert().values(
                token_hash=sha256(token.encode()).hexdigest(), expires_at=datetime.now(UTC) + DAY
            )
        )
    response.set_cookie(
        request.app.state.session_cookie,
        token,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        max_age=86400,
    )


def require_session(request: Request):
    owner = lookup(request)
    if owner is None:
        raise ApiError(401, "SESSION_REQUIRED", "Sign in to start a session.")
    return owner


Owner = Annotated[str, Depends(require_session)]
