"""Standalone, loopback-only Coinbase demo sharing the workspace ranking implementation."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.aggregator import AggregatorRuntime, router
from app.config import Settings
from app.errors import ApiError

ASSETS = Path(__file__).with_name("aggregator_ui")


def create():
    runtime = AggregatorRuntime(Settings(vercel=False), None, None, None)

    @asynccontextmanager
    async def lifespan(app):
        try:
            yield
        finally:
            await runtime.close()

    api = FastAPI(title="Xemem Aggregator", lifespan=lifespan)
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    api.state.aggregator = runtime
    api.include_router(router)
    api.mount("/assets", StaticFiles(directory=ASSETS))

    @api.exception_handler(ApiError)
    async def error(_request, exc):
        return exc.response()

    @api.get("/", include_in_schema=False)
    async def index():
        return FileResponse(ASSETS / "index.html")

    return api
