from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.v1.router import router as v1_router
from app.config.settings import AppEnv, Settings, get_settings
from app.core.exceptions.errors import install_error_handlers
from app.core.telemetry.logging import configure_logging
from app.core.telemetry.middleware import HEADER, RequestContextMiddleware
from app.database import build_engine
from app.schemas.errors import ApiError


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    engine = (
        build_engine(settings.database_url.get_secret_value()) if settings.database_url else None
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if engine:
            engine.dispose()

    public_docs = settings.app_env is not AppEnv.PRODUCTION
    app = FastAPI(
        title="Vaidya AI API",
        version=__version__,
        description="Intelligence backed by evidence. Research and educational use only.",
        lifespan=lifespan,
        openapi_url="/api/v1/openapi.json" if public_docs else None,
        docs_url="/api/v1/docs" if public_docs else None,
        redoc_url=None,
        responses={"default": {"model": ApiError, "description": "Error envelope"}},
    )
    app.state.settings = settings
    app.state.db_engine = engine
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=[
            "Content-Type",
            "Idempotency-Key",
            "If-Match",
            "Last-Event-ID",
            "X-CSRF-Token",
            HEADER,
        ],
        expose_headers=["ETag", "Retry-After", HEADER],
    )
    app.add_middleware(RequestContextMiddleware)
    install_error_handlers(app)
    app.include_router(v1_router)
    return app


app = create_app()
