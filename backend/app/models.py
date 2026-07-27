"""SQLAlchemy ORM models.

Three tables:
  * library_entries   — the reusable answer library (prior Q&A pairs).
  * questionnaires     — a batch of questions submitted together.
  * question_items     — one incoming question + its drafted answer + review state.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LibraryEntry(Base):
    __tablename__ = "library_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(120), default="General", nullable=False)
    tags: Mapped[str] = mapped_column(String(500), default="", nullable=False)  # comma-separated
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class Questionnaire(Base):
    __tablename__ = "questionnaires"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    items: Mapped[List["QuestionItem"]] = relationship(
        back_populates="questionnaire",
        cascade="all, delete-orphan",
        order_by="QuestionItem.position",
    )


class QuestionItem(Base):
    __tablename__ = "question_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    questionnaire_id: Mapped[int] = mapped_column(
        ForeignKey("questionnaires.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int] = mapped_column(Integer, default=0)
    question: Mapped[str] = mapped_column(Text, nullable=False)

    # AI-produced draft
    draft_answer: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[str] = mapped_column(String(10), default="low")  # high|medium|low
    rationale: Mapped[str] = mapped_column(Text, default="")
    source_ids: Mapped[str] = mapped_column(String(200), default="")  # comma-separated entry ids
    retrieval_score: Mapped[float] = mapped_column(Float, default=0.0)

    # Human review state
    final_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="needs_review")  # needs_review|approved

    questionnaire: Mapped["Questionnaire"] = relationship(back_populates="items")
