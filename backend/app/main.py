"""FastAPI application entry point.

Wires together CORS, rate limiting, typed error handlers, database init +
demo seeding, and the API routers (all under the /api prefix).
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from . import __version__
from .config import get_settings
from .db import SessionLocal, init_db
from .errors import AppError, app_error_handler, unhandled_error_handler
from .ratelimit import limiter
from .routers import health, library, questionnaire
from .seed import seed_if_empty

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("trustdraft")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    settings = get_settings()
    with SessionLocal() as db:
        seeded = seed_if_empty(db)
    logger.info(
        "TrustDraft %s started | provider=%s model=%s demo_mode=%s seeded=%d",
        __version__,
        settings.effective_provider,
        settings.ai_model,
        settings.demo_mode,
        seeded,
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="TrustDraft API",
        version=__version__,
        description="BYOK security-questionnaire auto-responder.",
        lifespan=lifespan,
    )

    # Rate limiting
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Error handlers — clients never see a stack trace.
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(
            status_code=429,
            content={
                "error": {
                    "code": "rate_limited",
                    "message": "Too many requests. Please slow down and try again shortly.",
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Summarise pydantic errors into a single readable message.
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(p) for p in first.get("loc", []) if p != "body")
        msg = first.get("msg", "Invalid request.")
        detail = f"{loc}: {msg}" if loc else msg
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "message": detail}},
        )

    # Routes
    app.include_router(health.router, prefix="/api")
    app.include_router(library.router, prefix="/api")
    app.include_router(questionnaire.router, prefix="/api")

    @app.get("/", tags=["health"])
    @limiter.exempt
    def root():
        return {"name": "TrustDraft API", "version": __version__, "docs": "/docs"}

    return app


app = create_app()
