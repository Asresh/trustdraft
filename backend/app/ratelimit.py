"""Shared slowapi limiter.

Kept in its own module so routers and main.py import the same instance
without a circular dependency.
"""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from .config import get_settings

_settings = get_settings()

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[_settings.rate_limit_default],
    headers_enabled=True,
)

# Per-route limit for the expensive AI-answering endpoint.
ANSWER_RATE_LIMIT = _settings.rate_limit_answer
