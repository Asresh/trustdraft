"""Select the active provider from settings.

Demo mode (no key, or AI_PROVIDER=mock) -> MockProvider.
Otherwise construct the named provider. Add new providers to `_REGISTRY`.
"""

from __future__ import annotations

from ..config import Settings, get_settings
from .anthropic_provider import AnthropicProvider
from .base import LLMProvider
from .mock_provider import MockProvider


def build_provider(settings: Settings | None = None) -> LLMProvider:
    settings = settings or get_settings()

    if settings.demo_mode:
        return MockProvider(latency_ms=settings.mock_latency_ms)

    provider_name = settings.ai_provider.lower()
    if provider_name == "anthropic":
        return AnthropicProvider(api_key=settings.anthropic_api_key)
    if provider_name == "mock":
        return MockProvider(latency_ms=settings.mock_latency_ms)

    # Unknown provider name: fail safe into demo mode rather than crashing.
    return MockProvider(latency_ms=settings.mock_latency_ms)
