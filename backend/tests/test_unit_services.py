"""Unit tests for the orchestration service (AI provider faked)."""

from app.db import SessionLocal
from app.models import LibraryEntry
from app.providers.base import AnswerDraft, Candidate, LLMProvider
from app.services import create_questionnaire, draft_for_question, export_csv, parse_questions
from tests.conftest import EchoProvider, seed_library


# ------------------------------ parse_questions ---------------------------
def test_parse_questions_strips_numbering_and_blanks():
    raw = "1. First question?\n\n2) Second question?\n- Third\n   \nQ4: Fourth"
    assert parse_questions(raw) == ["First question?", "Second question?", "Third", "Fourth"]


def test_parse_questions_empty():
    assert parse_questions("   \n\n  ") == []


# --------------------------- draft_for_question ----------------------------
def test_draft_filters_invalid_source_ids():
    from app.config import get_settings

    entries = [
        LibraryEntry(question="Do you enforce MFA?", answer="Yes.", category="A", tags="mfa"),
    ]
    entries[0].id = 1

    class BadSourceProvider(LLMProvider):
        def draft_answer(self, question, candidates, **kwargs):
            # claims source 999 which was never a candidate
            return AnswerDraft(answer="x", confidence="high", used_source_ids=[1, 999], rationale="")

    draft, score, sources = draft_for_question("MFA?", entries, BadSourceProvider(), get_settings())
    assert sources == [1]  # 999 filtered out


def test_confidence_downgraded_when_no_candidates():
    from app.config import get_settings

    class OverconfidentProvider(LLMProvider):
        def draft_answer(self, question, candidates, **kwargs):
            return AnswerDraft(answer="made up", confidence="high", used_source_ids=[], rationale="")

    # empty library -> no candidates -> "high" must be forced down to "low"
    draft, score, sources = draft_for_question("anything", [], OverconfidentProvider(), get_settings())
    assert draft.confidence == "low"


# --------------------------- create_questionnaire --------------------------
def test_create_questionnaire_persists_items():
    from app.config import get_settings

    seed_library(count=10)
    with SessionLocal() as db:
        q = create_questionnaire(
            db, "Test Q", ["Do you enforce MFA?", "Is data encrypted at rest?"],
            EchoProvider(), get_settings(),
        )
        assert q.id is not None
        assert len(q.items) == 2
        assert all(i.draft_answer.startswith("Drafted:") for i in q.items)
        assert q.items[0].position == 0 and q.items[1].position == 1


def test_export_csv_uses_final_answer_when_present():
    from app.config import get_settings

    seed_library(count=5)
    with SessionLocal() as db:
        q = create_questionnaire(db, "Q", ["Do you enforce MFA?"], EchoProvider(), get_settings())
        q.items[0].final_answer = "EDITED FINAL"
        db.commit()
        csv_text = export_csv(q)
    assert "EDITED FINAL" in csv_text
    assert "Question" in csv_text  # header row present
