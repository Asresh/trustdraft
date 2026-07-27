"""Prompt construction shared by all real (LLM-backed) providers.

Keeping this here means every provider sends the same instructions, so
swapping vendors doesn't silently change answer quality or format.
"""

from __future__ import annotations

from typing import List

from .providers.base import Candidate

SYSTEM_PROMPT = (
    "You are a security-questionnaire response assistant for a software vendor. "
    "You draft answers to inbound security, privacy, and compliance questions "
    "(SIG, CAIQ, vendor assessments) by reusing and adapting the company's "
    "approved answer library.\n\n"
    "Rules:\n"
    "1. Ground every answer in the provided library entries. Do NOT invent "
    "facts, certifications, or controls that are not supported by them.\n"
    "2. If the library only partially covers the question, adapt the closest "
    "entries and set confidence to 'medium'.\n"
    "3. If the library does not meaningfully cover the question, set confidence "
    "to 'low', return a brief best-effort placeholder, and make clear a human "
    "must complete it. Never fabricate compliance claims to fill a gap.\n"
    "4. Match the concise, factual tone of the library. No marketing fluff.\n"
    "5. Report exactly which library entry IDs you used in used_source_ids."
)


def build_user_prompt(question: str, candidates: List[Candidate]) -> str:
    """Render the incoming question plus retrieved library context."""
    if candidates:
        lines = ["Here are the most relevant approved library entries:\n"]
        for c in candidates:
            lines.append(
                f"[Library entry id={c.id}] (category: {c.category})\n"
                f"Q: {c.question}\n"
                f"A: {c.answer}\n"
            )
        context = "\n".join(lines)
    else:
        context = (
            "No relevant library entries were found for this question. "
            "You must set confidence to 'low'."
        )

    return (
        f"{context}\n\n"
        "----------------------------------------\n"
        f"Incoming questionnaire question:\n{question}\n\n"
        "Draft the answer now, following all rules, and return it via the "
        "structured tool."
    )
