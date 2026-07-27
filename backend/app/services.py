"""Core orchestration: turn incoming questions into drafted answers.

Flow per question:  retrieve candidates (BM25)  ->  provider.draft_answer
->  validate/normalise  ->  persist as a QuestionItem.

The provider is injected so tests can pass a fake and business logic is
exercised without any network call.
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .models import LibraryEntry, Questionnaire, QuestionItem
from .providers.base import AnswerDraft, LLMProvider
from .retrieval import retrieve

logger = logging.getLogger("trustdraft")

# Strips list markers like "1.", "1)", "-", "*", "Q1:" from the start of a line.
_LIST_PREFIX = re.compile(r"^\s*(?:[-*•]|\(?\d+[.)]|Q\d*[:.)])\s*", re.IGNORECASE)


def parse_questions(raw_text: str) -> List[str]:
    """Split a pasted blob into one question per non-empty line."""
    questions: List[str] = []
    for line in raw_text.splitlines():
        cleaned = _LIST_PREFIX.sub("", line).strip()
        if cleaned:
            questions.append(cleaned)
    return questions


def _load_entries(db: Session) -> Sequence[LibraryEntry]:
    return db.scalars(select(LibraryEntry)).all()


def draft_for_question(
    question: str,
    entries: Sequence[LibraryEntry],
    provider: LLMProvider,
    settings: Settings,
) -> tuple[AnswerDraft, float, List[int]]:
    """Retrieve context and produce a single validated draft.

    Returns (draft, top_retrieval_score, valid_source_ids).
    """
    candidates = retrieve(entries, question, settings.retrieval_top_k)
    top_score = candidates[0].score if candidates else 0.0

    draft = provider.draft_answer(
        question,
        candidates,
        model=settings.ai_model,
        max_tokens=settings.ai_max_output_tokens,
        timeout=settings.ai_request_timeout,
    )

    # Normalise: only keep source ids that were actually offered as candidates.
    candidate_ids = {c.id for c in candidates}
    valid_sources = [sid for sid in draft.used_source_ids if sid in candidate_ids]

    # Safety net: no supporting library entry => confidence cannot be "high".
    if not candidates and draft.confidence == "high":
        draft.confidence = "low"

    return draft, top_score, valid_sources


def create_questionnaire(
    db: Session,
    name: str,
    questions: List[str],
    provider: LLMProvider,
    settings: Optional[Settings] = None,
) -> Questionnaire:
    """Draft answers for every question and persist the questionnaire."""
    settings = settings or get_settings()
    entries = _load_entries(db)

    questionnaire = Questionnaire(name=name)
    db.add(questionnaire)
    db.flush()  # assign questionnaire.id

    for position, question in enumerate(questions):
        draft, top_score, sources = draft_for_question(question, entries, provider, settings)
        db.add(
            QuestionItem(
                questionnaire_id=questionnaire.id,
                position=position,
                question=question,
                draft_answer=draft.answer,
                confidence=draft.confidence,
                rationale=draft.rationale,
                source_ids=",".join(str(s) for s in sources),
                retrieval_score=top_score,
                status="needs_review",
            )
        )

    db.commit()
    db.refresh(questionnaire)
    return questionnaire


def export_csv(questionnaire: Questionnaire) -> str:
    """Render a questionnaire's items as CSV (question, answer, confidence, status)."""
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["#", "Question", "Answer", "Confidence", "Status", "Rationale"])
    for item in questionnaire.items:
        answer = item.final_answer if item.final_answer else item.draft_answer
        writer.writerow(
            [
                item.position + 1,
                item.question,
                answer,
                item.confidence,
                item.status,
                item.rationale,
            ]
        )
    return buffer.getvalue()
