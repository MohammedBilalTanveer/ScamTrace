"""SCAMTRACE API application factory. Run: uvicorn app.main:app"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health
from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.container import Container, build_container
from app.core.errors import install_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware
from app.services import content_repo
from app.services.gemini_analyzer import ContextAnalyzer
from app.services.threat_intelligence import ThreatIntelProvider


def create_app(
    settings: Settings | None = None,
    llm: ContextAnalyzer | None = None,
    intel: ThreatIntelProvider | None = None,
    container: Container | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    # httpx logs full request URLs at INFO, which would include provider API keys.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    container = container or build_container(settings, llm=llm, intel=intel)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        content_repo.scenarios()  # validate static content at startup (fail fast)
        content_repo.radar()
        yield

    app = FastAPI(
        title="SCAMTRACE API", version=settings.app_version, lifespan=lifespan,
        docs_url=None if settings.app_env == "production" else "/docs",
        redoc_url=None, openapi_url=None if settings.app_env == "production" else "/openapi.json",
    )
    app.state.container = container
    install_error_handlers(app)

    # Order: the last added runs first. CORS must answer preflights, then request context wraps all.
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.origins, allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type"],
        expose_headers=["X-Request-ID", "Retry-After"], max_age=600,
    )
    app.add_middleware(RequestContextMiddleware, max_body_bytes=settings.max_body_bytes)

    app.include_router(health.router)
    app.include_router(api_router)
    return app


app = create_app()
