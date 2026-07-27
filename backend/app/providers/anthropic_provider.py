"""Anthropic Messages API provider (reference implementation).

Uses forced tool-use to obtain structured JSON reliably. Every failure mode
is translated into a typed app error so the API layer can return a clean,
specific message. The API key is read from settings and never logged.
"""

from __future__ import annotations

from typing import List

from ..errors import (
    InvalidAPIKeyError,
    MissingAPIKeyError,
    ProviderOutageError,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from ..prompts import SYSTEM_PROMPT, build_user_prompt
from .base import ANSWER_SCHEMA, AnswerDraft, Candidate, LLMProvider

_TOOL_NAME = "submit_answer"


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str) -> None:
        if not api_key or not api_key.strip():
            raise MissingAPIKeyError()
        self._api_key = api_key

    def draft_answer(
        self,
        question: str,
        candidates: List[Candidate],
        *,
        model: str,
        max_tokens: int,
        timeout: float,
    ) -> AnswerDraft:
        # Imported lazily so the package imports even if the SDK is absent,
        # and so tests can run without the dependency installed.
        import anthropic

        client = anthropic.Anthropic(api_key=self._api_key, timeout=timeout, max_retries=1)

        try:
            response = client.messages.create(
                model=model,
                max_tokens=max_tokens,
                system=SYSTEM_PROMPT,
                tools=[
                    {
                        "name": _TOOL_NAME,
                        "description": "Submit the drafted answer for the question.",
                        "input_schema": ANSWER_SCHEMA,
                    }
                ],
                tool_choice={"type": "tool", "name": _TOOL_NAME},
                messages=[{"role": "user", "content": build_user_prompt(question, candidates)}],
            )
        except anthropic.AuthenticationError:
            raise InvalidAPIKeyError()
        except anthropic.RateLimitError:
            raise ProviderRateLimitError()
        except anthropic.APITimeoutError:
            raise ProviderTimeoutError()
        except anthropic.APIConnectionError:
            raise ProviderOutageError()
        except anthropic.APIStatusError as exc:
            status = getattr(exc, "status_code", 500)
            if status == 401 or status == 403:
                raise InvalidAPIKeyError()
            if status == 429:
                raise ProviderRateLimitError()
            if status >= 500:
                raise ProviderOutageError()
            # 4xx we didn't anticipate (e.g. bad model name): surface generically.
            raise ProviderOutageError(
                "The AI provider rejected the request. Check AI_MODEL and try again."
            )

        return _parse_response(response)


def _parse_response(response: object) -> AnswerDraft:
    """Extract and validate the forced tool call. Raise on anything unexpected."""
    tool_input = None
    for block in getattr(response, "content", []) or []:
        if getattr(block, "type", None) == "tool_use" and getattr(block, "name", "") == _TOOL_NAME:
            tool_input = getattr(block, "input", None)
            break

    if not isinstance(tool_input, dict):
        raise ProviderOutputError()

    answer = tool_input.get("answer")
    confidence = tool_input.get("confidence")
    if not isinstance(answer, str) or not answer.strip():
        raise ProviderOutputError()
    if confidence not in ("high", "medium", "low"):
        raise ProviderOutputError()

    raw_ids = tool_input.get("used_source_ids", []) or []
    used_ids: List[int] = []
    if isinstance(raw_ids, list):
        for value in raw_ids:
            try:
                used_ids.append(int(value))
            except (TypeError, ValueError):
                continue

    rationale = tool_input.get("rationale", "")
    if not isinstance(rationale, str):
        rationale = ""

    return AnswerDraft(
        answer=answer.strip(),
        confidence=confidence,
        used_source_ids=used_ids,
        rationale=rationale.strip(),
    )
