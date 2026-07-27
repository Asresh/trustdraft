"""Offline / demo provider — makes no network calls and costs nothing.

Used automatically when no API key is configured (demo mode) and in tests.
It reuses the closest library answer and derives a confidence level from
word-overlap between the incoming question and the best candidate, so the
demo behaves believably without an LLM.
"""

from __future__ import annotations

import re
import time
from typing import List, Set

from .base import AnswerDraft, Candidate, LLMProvider

_WORD_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> Set[str]:
    return set(_WORD_RE.findall(text.lower()))


def _overlap(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


class MockProvider(LLMProvider):
    name = "mock"

    def __init__(self, latency_ms: int = 0) -> None:
        self._latency_ms = max(0, latency_ms)

    def draft_answer(
        self,
        question: str,
        candidates: List[Candidate],
        *,
        model: str,
        max_tokens: int,
        timeout: float,
    ) -> AnswerDraft:
        if self._latency_ms:
            time.sleep(self._latency_ms / 1000.0)
        if not candidates:
            return AnswerDraft(
                answer=(
                    "[Needs a human answer] The answer library does not yet cover "
                    "this question. Add an approved response to the library, then "
                    "re-run to draft it automatically."
                ),
                confidence="low",
                used_source_ids=[],
                rationale="Demo mode: no relevant library entry was found.",
            )

        best = candidates[0]
        overlap = _overlap(question, best.question)
        if overlap >= 0.5:
            confidence = "high"
        elif overlap >= 0.2:
            confidence = "medium"
        else:
            confidence = "low"

        return AnswerDraft(
            answer=best.answer,
            confidence=confidence,
            used_source_ids=[best.id],
            rationale=(
                "Demo mode: reused the closest approved library answer "
                "(no live AI call was made)."
            ),
        )
