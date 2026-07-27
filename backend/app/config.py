"""Application configuration, loaded from environment / .env.

Every tunable knob lives here so behaviour can change via environment
variables without editing code. The API key is read here and *never*
returned to clients (see routers/health.py for the safe boolean view).
"""

from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- AI provider ---
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    ai_provider: str = Field(default="anthropic", alias="AI_PROVIDER")
    ai_model: str = Field(default="claude-sonnet-5", alias="AI_MODEL")

    # --- Cost controls ---
    ai_max_output_tokens: int = Field(default=700, alias="AI_MAX_OUTPUT_TOKENS")
    max_questions_per_request: int = Field(default=50, alias="MAX_QUESTIONS_PER_REQUEST")
    retrieval_top_k: int = Field(default=5, alias="RETRIEVAL_TOP_K")
    ai_request_timeout: float = Field(default=60.0, alias="AI_REQUEST_TIMEOUT")

    # --- Server ---
    cors_origins: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="CORS_ORIGINS",
    )
    database_url: str = Field(default="sqlite:///./data/trustdraft.db", alias="DATABASE_URL")
    seed_demo_data: bool = Field(default=True, alias="SEED_DEMO_DATA")
    rate_limit_default: str = Field(default="120/minute", alias="RATE_LIMIT_DEFAULT")
    rate_limit_answer: str = Field(default="20/minute", alias="RATE_LIMIT_ANSWER")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Accept a comma-separated string from the environment."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def demo_mode(self) -> bool:
        """Demo mode = no real provider calls (no key, or provider forced to mock)."""
        return self.ai_provider.lower() == "mock" or not self.anthropic_api_key.strip()

    @property
    def effective_provider(self) -> str:
        """The provider actually used once demo-mode fallback is applied."""
        return "mock" if self.demo_mode else self.ai_provider.lower()


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton (import this everywhere)."""
    return Settings()
