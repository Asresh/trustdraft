"""Shared pytest fixtures.

Environment is configured BEFORE importing the app so import-time singletons
(settings, DB engine, rate limiter) pick up test values. Each test gets a
clean database and a reset rate limiter. The real AI provider is never called:
tests inject fakes via FastAPI dependency overrides.
"""

import os
import tempfile

# --- Configure environment before importing the application ---------------
_TMPDIR = tempfile.mkdtemp(prefix="trustdraft_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMPDIR}/test.db"
os.environ["ANTHROPIC_API_KEY"] = ""          # default: demo mode
os.environ["AI_PROVIDER"] = "anthropic"
os.environ["AI_MODEL"] = "claude-test-model"
os.environ["SEED_DEMO_DATA"] = "false"        # tests seed explicitly when needed
os.environ["RATE_LIMIT_DEFAULT"] = "1000/minute"
os.environ["RATE_LIMIT_ANSWER"] = "20/minute"

from typing import List  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.deps import get_provider  # noqa: E402
from app.main import app  # noqa: E402
from app.providers.base import AnswerDraft, Candidate, LLMProvider  # noqa: E402
from app.ratelimit import limiter  # noqa: E402
from app.seed import _load_demo_entries  # noqa: E402
from app.models import LibraryEntry  # noqa: E402


# --- Test doubles ----------------------------------------------------------
class EchoProvider(LLMProvider):
    """Deterministic provider: high-confidence answer citing the top candidate."""

    name = "echo"

    def draft_answer(self, question, candidates: List[Candidate], **kwargs) -> AnswerDraft:
        if candidates:
            return AnswerDraft(
                answer=f"Drafted: {candidates[0].answer}",
                confidence="high",
                used_source_ids=[candidates[0].id],
                rationale="test echo",
            )
        return AnswerDraft(answer="No context.", confidence="low", used_source_ids=[], rationale="")


class RaisingProvider(LLMProvider):
    """Provider that always raises a preset error — for failure-path tests."""

    name = "raising"

    def __init__(self, error: Exception):
        self._error = error

    def draft_answer(self, question, candidates, **kwargs):
        raise self._error


# --- Fixtures --------------------------------------------------------------
@pytest.fixture(autouse=True)
def _clean_state():
    """Fresh schema + reset limiter before every test; clear overrides after."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    try:
        limiter._storage.reset()
    except Exception:
        pass
    limiter.enabled = True
    get_settings.cache_clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    # NB: not entering the app lifespan (no auto-seed); state handled by fixtures.
    return TestClient(app)


def seed_library(count: int = None) -> int:
    """Insert demo library entries directly into the DB. Returns rows inserted."""
    entries = _load_demo_entries()
    if count is not None:
        entries = entries[:count]
    with SessionLocal() as db:
        for item in entries:
            db.add(
                LibraryEntry(
                    question=item["question"],
                    answer=item["answer"],
                    category=item.get("category", "General"),
                    tags=item.get("tags", ""),
                )
            )
        db.commit()
    return len(entries)


@pytest.fixture
def seeded():
    return seed_library()


def use_provider(provider: LLMProvider):
    """Override the AI provider dependency with a fake."""
    app.dependency_overrides[get_provider] = lambda: provider
