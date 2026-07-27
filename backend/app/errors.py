"""Typed application errors and their HTTP mapping.

Goals:
  * Users always get a clear, actionable message — never a raw stack trace.
  * The provider's failure modes (missing key, bad key, rate limit, timeout,
    outage, malformed output) each map to a distinct, sensible HTTP status.
  * The API key is never echoed back in any error payload.
"""

from __future__ import annotations

import logging

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("trustdraft")


class AppError(Exception):
    """Base class for all expected, user-facing errors."""

    status_code: int = 500
    code: str = "internal_error"
    message: str = "Something went wrong. Please try again."

    def __init__(self, message: str | None = None) -> None:
        if message:
            self.message = message
        super().__init__(self.message)


class MissingAPIKeyError(AppError):
    status_code = 503
    code = "missing_api_key"
    message = (
        "No AI API key is configured on the server. Set ANTHROPIC_API_KEY in "
        "your .env file, or run in demo mode with the key left blank."
    )


class InvalidAPIKeyError(AppError):
    status_code = 502
    code = "invalid_api_key"
    message = (
        "The AI provider rejected the configured API key. Check that "
        "ANTHROPIC_API_KEY is correct and active."
    )


class ProviderRateLimitError(AppError):
    status_code = 429
    code = "provider_rate_limited"
    message = (
        "The AI provider is rate-limiting requests right now. "
        "Please wait a moment and try again."
    )


class ProviderTimeoutError(AppError):
    status_code = 504
    code = "provider_timeout"
    message = "The AI provider took too long to respond. Please try again."


class ProviderOutageError(AppError):
    status_code = 502
    code = "provider_unavailable"
    message = (
        "The AI provider is currently unavailable. This is usually temporary — "
        "please try again shortly."
    )


class ProviderOutputError(AppError):
    status_code = 502
    code = "malformed_model_output"
    message = (
        "The AI returned a response we could not understand. "
        "Please retry; if it persists, try a different model."
    )


class ResourceNotFoundError(AppError):
    status_code = 404
    code = "not_found"
    message = "The requested resource was not found."


class ValidationError(AppError):
    status_code = 422
    code = "validation_error"
    message = "The request was invalid."


def _error_body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    # Log server-side with detail; return only the safe message to the client.
    logger.warning("AppError [%s] on %s: %s", exc.code, request.url.path, exc.message)
    return JSONResponse(status_code=exc.status_code, content=_error_body(exc.code, exc.message))


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # Anything uncaught: log the traceback server-side, return a generic message.
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content=_error_body("internal_error", "An unexpected server error occurred."),
    )
