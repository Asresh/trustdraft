"""Pydantic request/response schemas + validation rules.

These are the contract for every endpoint. Field constraints here provide
input validation (length caps, non-empty, bounded list sizes) so malformed
requests are rejected with 422 before any business logic or AI call runs.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Confidence = Literal["high", "medium", "low"]
ItemStatus = Literal["needs_review", "approved"]

MAX_TEXT = 8000  # generous cap on any single question/answer field


# --------------------------------------------------------------------------
# Library
# --------------------------------------------------------------------------
class LibraryEntryBase(BaseModel):
    question: str = Field(..., min_length=1, max_length=MAX_TEXT)
    answer: str = Field(..., min_length=1, max_length=MAX_TEXT)
    category: str = Field(default="General", max_length=120)
    tags: str = Field(default="", max_length=500)

    @field_validator("question", "answer")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("must not be blank")
        return v.strip()


class LibraryEntryCreate(LibraryEntryBase):
    pass


class LibraryEntryUpdate(BaseModel):
    question: Optional[str] = Field(default=None, min_length=1, max_length=MAX_TEXT)
    answer: Optional[str] = Field(default=None, min_length=1, max_length=MAX_TEXT)
    category: Optional[str] = Field(default=None, max_length=120)
    tags: Optional[str] = Field(default=None, max_length=500)


class LibraryEntryOut(LibraryEntryBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class LibraryImport(BaseModel):
    entries: List[LibraryEntryCreate] = Field(..., min_length=1, max_length=1000)


# --------------------------------------------------------------------------
# Questionnaire
# --------------------------------------------------------------------------
class QuestionnaireCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    # Either a list of questions, or a raw text blob (one question per line).
    questions: Optional[List[str]] = Field(default=None, max_length=200)
    raw_text: Optional[str] = Field(default=None, max_length=100_000)

    @field_validator("name")
    @classmethod
    def _name_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name must not be blank")
        return v.strip()


class QuestionItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    position: int
    question: str
    draft_answer: str
    confidence: Confidence
    rationale: str
    source_ids: List[int]
    retrieval_score: float
    final_answer: Optional[str]
    status: ItemStatus

    @field_validator("source_ids", mode="before")
    @classmethod
    def _parse_source_ids(cls, v: object) -> object:
        # Stored as a comma-separated string in the DB; expose as a list.
        if isinstance(v, str):
            return [int(x) for x in v.split(",") if x.strip().isdigit()]
        return v


class QuestionItemUpdate(BaseModel):
    final_answer: Optional[str] = Field(default=None, max_length=MAX_TEXT)
    status: Optional[ItemStatus] = None


class QuestionnaireSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    created_at: datetime
    item_count: int = 0


class QuestionnaireOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    created_at: datetime
    items: List[QuestionItemOut]
    demo_mode: bool = False


# --------------------------------------------------------------------------
# Health
# --------------------------------------------------------------------------
class HealthOut(BaseModel):
    status: Literal["ok"] = "ok"
    provider: str
    model: str
    demo_mode: bool
    has_api_key: bool  # boolean ONLY — the key itself is never exposed
    library_size: int
