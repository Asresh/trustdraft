"""Unit tests for providers: mock behaviour, Anthropic parsing + error mapping.

No real network calls: the Anthropic SDK client is monkeypatched to raise
chosen exceptions or return canned responses.
"""

from types import SimpleNamespace

import anthropic
import pytest

from app.errors import (
    InvalidAPIKeyError,
    MissingAPIKeyError,
    ProviderOutageError,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.base import Candidate
from app.providers.mock_provider import MockProvider

CANDS = [Candidate(id=1, question="Do you enforce MFA?", answer="Yes, MFA is enforced.", category="Access", score=9.0)]


# ---------------------------- MockProvider -------------------------------
def test_mock_no_candidates_is_low_confidence():
    draft = MockProvider().draft_answer("anything", [], model="m", max_tokens=10, timeout=1)
    assert draft.confidence == "low"
    assert draft.used_source_ids == []
    assert "human" in draft.answer.lower()


def test_mock_high_overlap_high_confidence():
    draft = MockProvider().draft_answer(
        "Do you enforce MFA?", CANDS, model="m", max_tokens=10, timeout=1
    )
    assert draft.confidence == "high"
    assert draft.used_source_ids == [1]
    assert draft.answer == "Yes, MFA is enforced."


def test_mock_low_overlap_lower_confidence():
    draft = MockProvider().draft_answer(
        "Describe your carbon offset program", CANDS, model="m", max_tokens=10, timeout=1
    )
    assert draft.confidence in ("low", "medium")


# ------------------------ Anthropic error mapping ------------------------
def _bare(cls, **attrs):
    """Instantiate an exception without running its __init__ (SDK ones need a request)."""
    exc = cls.__new__(cls)
    for k, v in attrs.items():
        setattr(exc, k, v)
    return exc


def _patch_create(monkeypatch, *, raises=None, returns=None):
    def _create(**kwargs):
        if raises is not None:
            raise raises
        return returns

    fake_client = SimpleNamespace(messages=SimpleNamespace(create=_create))
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: fake_client)


def test_missing_key_raises_before_call():
    with pytest.raises(MissingAPIKeyError):
        AnthropicProvider(api_key="")


@pytest.mark.parametrize(
    "exc, expected",
    [
        (_bare(anthropic.AuthenticationError), InvalidAPIKeyError),
        (_bare(anthropic.RateLimitError), ProviderRateLimitError),
        (_bare(anthropic.APITimeoutError), ProviderTimeoutError),
        (_bare(anthropic.APIConnectionError), ProviderOutageError),
        (_bare(anthropic.APIStatusError, status_code=401), InvalidAPIKeyError),
        (_bare(anthropic.APIStatusError, status_code=429), ProviderRateLimitError),
        (_bare(anthropic.APIStatusError, status_code=503), ProviderOutageError),
        (_bare(anthropic.APIStatusError, status_code=400), ProviderOutageError),
    ],
)
def test_error_mapping(monkeypatch, exc, expected):
    _patch_create(monkeypatch, raises=exc)
    provider = AnthropicProvider(api_key="sk-test")
    with pytest.raises(expected):
        provider.draft_answer("q", CANDS, model="m", max_tokens=10, timeout=1)


# ------------------------ Anthropic response parsing ---------------------
def _resp(blocks):
    return SimpleNamespace(content=blocks)


def _tool_block(inp):
    return SimpleNamespace(type="tool_use", name="submit_answer", input=inp)


def test_parse_valid_tool_use(monkeypatch):
    good = _resp([_tool_block({
        "answer": "Yes, we do.", "confidence": "high",
        "used_source_ids": [1, "2", "bad"], "rationale": "grounded",
    })])
    _patch_create(monkeypatch, returns=good)
    draft = AnthropicProvider(api_key="sk-test").draft_answer("q", CANDS, model="m", max_tokens=10, timeout=1)
    assert draft.answer == "Yes, we do."
    assert draft.confidence == "high"
    assert draft.used_source_ids == [1, 2]  # coerced ints, junk dropped


def test_parse_missing_tool_use_is_malformed(monkeypatch):
    _patch_create(monkeypatch, returns=_resp([SimpleNamespace(type="text", text="hi")]))
    with pytest.raises(ProviderOutputError):
        AnthropicProvider(api_key="sk-test").draft_answer("q", CANDS, model="m", max_tokens=10, timeout=1)


def test_parse_bad_confidence_is_malformed(monkeypatch):
    _patch_create(monkeypatch, returns=_resp([_tool_block({
        "answer": "x", "confidence": "super-high", "used_source_ids": [], "rationale": "",
    })]))
    with pytest.raises(ProviderOutputError):
        AnthropicProvider(api_key="sk-test").draft_answer("q", CANDS, model="m", max_tokens=10, timeout=1)


def test_parse_empty_answer_is_malformed(monkeypatch):
    _patch_create(monkeypatch, returns=_resp([_tool_block({
        "answer": "   ", "confidence": "high", "used_source_ids": [], "rationale": "",
    })]))
    with pytest.raises(ProviderOutputError):
        AnthropicProvider(api_key="sk-test").draft_answer("q", CANDS, model="m", max_tokens=10, timeout=1)
