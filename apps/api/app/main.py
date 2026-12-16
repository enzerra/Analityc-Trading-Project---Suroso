import logging
from contextlib import asynccontextmanager
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter
from urllib.parse import urlencode
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app import access, aggregator, comparisons, market, onchain, results, runs, strategy
from app.config import ROOT, Settings
from app.depth import DepthFeed, workspace_depth
from app.errors import ApiError, Failure, forbidden, invalid, missing
from app.liquidations import FuturesFeed, liquidation_heatmap

logger = logging.getLogger("uvicorn.error")
MAX_BYTES = 65536


class InputGuard:
    """Enforce body limits even with HTTP chunked transfer and no Content-Length."""

    def __init__(self, app, origins):
        self.app = app
        self.origins = origins

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request = Request(scope, receive)
        if (
            request.url.path.startswith("/api/v1/market/")
            and request.url.path.rstrip("/") != "/api/v1/market/solana"
        ):
            return await invalid("coin_id").response()(scope, receive, send)
        if request.query_params and request.url.path.startswith("/api/"):
            if "coin_id" in request.query_params:
                return await invalid("coin_id").response()(scope, receive, send)
            path = request.url.path.rstrip("/")
            comparing = path == "/api/v1/comparisons" and set(request.query_params) == {"run_id"}
            live_params = {
                "/api/v1/aggregator/chart": {"date", "provider"},
                "/api/v1/aggregator/recommendations": {"date", "horizon"},
            }
            accepts_params = request.method == "GET" and (
                set(request.query_params).issubset(live_params.get(path, ()))
                or path == "/api/v1/strategies"
                or comparing
                or path.startswith("/api/v1/market/")
                or path.endswith("/matches")
            )
            if not accepts_params or (
                not comparing
                and len(request.query_params.multi_items()) != len(request.query_params)
            ):
                return await invalid("query").response()(scope, receive, send)
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return await self.app(scope, receive, send)
        origin = request.headers.get("origin")
        if origin and origin not in self.origins and origin != str(request.base_url).rstrip("/"):
            return await forbidden().response()(scope, receive, send)
        if (
            request.headers.get("content-type", "").split(";")[0].strip().lower()
            != "application/json"
        ):
            error = ApiError(415, "JSON_REQUIRED", "Use application/json.")
            return await error.response()(scope, receive, send)
        content = bytearray()
        async for chunk in request.stream():
            if len(content) + len(chunk) > MAX_BYTES:
                error = ApiError(413, "PAYLOAD_TOO_LARGE", "The payload limit is 64 KiB.")
                return await error.response()(scope, receive, send)
            content.extend(chunk)
        consumed = False

        async def replay():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(content), "more_body": False}

        await self.app(scope, replay, send)


def create_app(settings=None, db=None, *, aggregator_service=None):
    settings = settings or Settings()
    engine = (
        db
        if db is not None
        else create_engine(settings.db_url, pool_pre_ping=True, hide_parameters=True)
    )

    key = settings.coingecko_api_key
    chain = onchain.Feed(key.get_secret_value() if key else None, engine)
    live = aggregator.AggregatorRuntime(settings, aggregator_service, engine, chain)

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            await live.close()
            if db is None:
                engine.dispose()

    api = FastAPI(
        title="Xemem",
        version="1.0.0",
        lifespan=lifespan,
        responses={
            c: {"model": Failure} for c in (401, 403, 404, 409, 413, 415, 422, 429, 500, 502, 503)
        },
    )
    api.state.db = engine
    api.state.login_required = settings.auth_required or settings.vercel
    api.include_router(access.router)
    api.state.aggregator = live
    api.include_router(aggregator.router)
    api.state.session_cookie = "bs_session"
    api.state.settings = settings
    api.state.slots = BoundedSemaphore(settings.max_concurrent_runs)
    api.include_router(runs.router, prefix="/api/v1")
    api.include_router(comparisons.router, prefix="/api/v1")
    api.include_router(results.router, prefix="/api/v1")
    api.state.chain = chain
    api.include_router(onchain.router, prefix="/api/v1")
    api.state.fetch = market.CoinGecko(key.get_secret_value() if key else None)
    if key:
        live.primary = aggregator.LivePrices(engine, key.get_secret_value(), state=api.state)
    api.include_router(strategy.router, prefix="/api/v1")
    api.include_router(market.router, prefix="/api/v1")

    api.state.futures = FuturesFeed()
    api.get("/workspace/liquidations.json", include_in_schema=False)(liquidation_heatmap)
    api.state.depth = DepthFeed(key)
    api.get("/workspace/depth.json", include_in_schema=False)(workspace_depth)

    # Keep the session cookie first-party. Never expose tests or the project root.
    web = ROOT / "apps" / "web" / "dist"

    @api.get("/workspace", include_in_schema=False)
    @api.get("/workspace/", include_in_schema=False)
    @api.get("/workspace/index.html", include_in_schema=False)
    async def workspace(request: Request):
        user = await run_in_threadpool(access.lookup, request) if api.state.login_required else None
        if api.state.login_required and not user:
            target = "/workspace/" + ("?" + request.url.query if request.url.query else "")
            return RedirectResponse("/?" + urlencode({"login": "1", "next": target}), 303)
        if request.url.path == "/workspace":
            return RedirectResponse(request.url.replace(path="/workspace/"))
        path = (
            web / "workspace/index.html"
            if web.is_dir()
            else Path(__file__).with_name("workspace.html")
        )
        if user:
            scope = access.digest("storage:" + user.owner_id)[:24]
            html = await run_in_threadpool(path.read_text, encoding="utf-8")
            return HTMLResponse(
                html.replace("<head>", f'<head><meta name="xemem-user" content="{scope}">', 1)
            )
        return FileResponse(path)

    if web.is_dir():
        # Only public scripts and styles. The HTML is served by the protected route above.
        @api.get("/workspace/{file}", include_in_schema=False)
        async def workspace_file(file: str):
            if file not in {
                p.name
                for p in (web / "workspace").iterdir()
                if p.suffix in (".js", ".css", ".json")
            }:
                raise missing()
            return FileResponse(web / "workspace" / file)

        api.mount("/assets", StaticFiles(directory=web / "assets"))

        @api.get("/", include_in_schema=False)
        @api.get("/index.html", include_in_schema=False)
        @api.get("/universe.js", include_in_schema=False)
        @api.get("/style.css", include_in_schema=False)
        async def landing(request: Request):
            return FileResponse(web / (request.url.path.split("/")[-1] or "index.html"))

    @api.exception_handler(ApiError)
    async def api_error(request, exc):
        return exc.response()

    @api.exception_handler(HTTPException)
    async def http_error(request, exc):
        if exc.status_code == 404:
            return missing().response()
        return ApiError(exc.status_code, "HTTP_ERROR", "Unsupported request.").response()

    @api.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        fields = [e["loc"][-1] for e in exc.errors() if e["loc"]]
        return invalid(
            "coin_id" if "coin_id" in fields else str(next(iter(fields), "body"))
        ).response()

    if api.state.login_required:
        api.add_middleware(access.LoginGuard)
    api.add_middleware(InputGuard, origins=settings.origins)

    @api.middleware("http")
    async def protect(request: Request, call_next):
        rid = str(uuid4())
        request.state.request_id = rid
        start = perf_counter()
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001 - sanitize all unhandled API errors
            logger.error("request=%s failure=%s", rid, type(exc).__name__)
            response = ApiError(500, "INTERNAL_ERROR", "Internal error.").response()
        response.headers.update(
            {
                "X-Request-ID": rid,
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
            }
        )
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        logger.info(
            "request=%s status=%d duration_ms=%.1f",
            rid,
            response.status_code,
            (perf_counter() - start) * 1000,
        )
        return response

    api.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Content-Type", "Idempotency-Key"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    return api


def workspace_settings():
    settings = Settings()
    # Keep explicit deployments and the API factory's research defaults intact.
    if (
        "matching_engine_version" not in settings.model_fields_set
        and (ROOT / "apps/web/dist").is_dir()
    ):
        settings.matching_engine_version = "3.1.5"
    return settings


app = create_app(workspace_settings())
