"""AI provider abstraction. Import `build_provider` to get the active one."""

from .base import AnswerDraft, Candidate, LLMProvider
from .factory import build_provider

__all__ = ["AnswerDraft", "Candidate", "LLMProvider", "build_provider"]
