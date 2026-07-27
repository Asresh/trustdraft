"""FastAPI dependencies that are convenient to override in tests."""

from __future__ import annotations

from .providers import LLMProvider, build_provider


def get_provider() -> LLMProvider:
    """Return the active AI provider. Overridden in tests to inject a fake."""
    return build_provider()
