"""Provider-agnostic interface for drafting answers.

To add a new AI provider you implement ONE method: `draft_answer`. Everything
else (retrieval, persistence, confidence post-processing, error mapping) is
shared and provider-independent. See anthropic_provider.py for the reference
implementation and mock_provider.py for the offline/demo implementation.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import List


@dataclass
class Candidate:
    """A library entry retrieved as context for an incoming question."""

    id: int
    question: str
    answer: str
    category: str
    score: float


@dataclass
class AnswerDraft:
    """The structured result a provider must return for one question."""

    answer: str
    confidence: str  # "high" | "medium" | "low"
    used_source_ids: List[int] = field(default_factory=list)
    rationale: str = ""


# JSON schema the model is asked to fill. Shared by every real provider so the
# structured-output contract is identical regardless of vendor.
ANSWER_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "answer": {
            "type": "string",
            "description": "The drafted answer to the incoming question, written "
            "in the voice of the answer library. Concise and factual.",
        },
        "confidence": {
            "type": "string",
            "enum": ["high", "medium", "low"],
            "description": "high = library directly covers this; medium = adapted "
            "from partially-relevant entries; low = little/no support, needs a human.",
        },
        "used_source_ids": {
            "type": "array",
            "items": {"type": "integer"},
            "description": "IDs of the library entries actually used. Empty if none applied.",
        },
        "rationale": {
            "type": "string",
            "description": "One short sentence on how the answer was derived.",
        },
    },
    "required": ["answer", "confidence", "used_source_ids", "rationale"],
}


class LLMProvider(abc.ABC):
    """Abstract AI provider. Implement `draft_answer` for a new vendor."""

    name: str = "base"

    @abc.abstractmethod
    def draft_answer(
        self,
        question: str,
        candidates: List[Candidate],
        *,
        model: str,
        max_tokens: int,
        timeout: float,
    ) -> AnswerDraft:
        """Return a structured draft for `question`, grounded in `candidates`.

        Implementations must raise one of the typed errors in app.errors on
        failure (missing/invalid key, rate limit, timeout, outage, malformed
        output) so the API can return a clean, specific message.
        """
        raise NotImplementedError
