"""Questionnaire endpoints — the core AI-answering flow.

POST creates a questionnaire and drafts an answer for each question. The
route is rate-limited more tightly than the rest of the API because each
question can trigger an AI call.

NOTE: this module intentionally does NOT use `from __future__ import
annotations`. The AI-answering route is wrapped by slowapi's rate-limit
decorator, and FastAPI cannot resolve stringized (PEP 563) body annotations
through that wrapper — it would misread the request body as a query param.
Concrete annotations avoid the issue.
"""

from typing import List

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import get_provider
from ..errors import ResourceNotFoundError, ValidationError
from ..models import Questionnaire, QuestionItem
from ..providers import LLMProvider
from ..ratelimit import ANSWER_RATE_LIMIT, limiter
from ..schemas import (
    QuestionItemOut,
    QuestionItemUpdate,
    QuestionnaireCreate,
    QuestionnaireOut,
    QuestionnaireSummary,
)
from ..services import create_questionnaire, export_csv, parse_questions

router = APIRouter(prefix="/questionnaires", tags=["questionnaires"])


def _get_or_404(db: Session, questionnaire_id: int) -> Questionnaire:
    obj = db.get(Questionnaire, questionnaire_id)
    if obj is None:
        raise ResourceNotFoundError(f"Questionnaire {questionnaire_id} was not found.")
    return obj


@router.post("", response_model=QuestionnaireOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(ANSWER_RATE_LIMIT)
def create(
    payload: QuestionnaireCreate,
    request: Request,
    response: Response,  # required by slowapi to inject X-RateLimit-* headers
    db: Session = Depends(get_db),
    provider: LLMProvider = Depends(get_provider),
) -> QuestionnaireOut:
    settings = get_settings()

    # Resolve questions from either the explicit list or the raw-text blob.
    questions: List[str] = []
    if payload.questions:
        questions = [q.strip() for q in payload.questions if q and q.strip()]
    elif payload.raw_text:
        questions = parse_questions(payload.raw_text)

    if not questions:
        raise ValidationError("No questions were provided. Add at least one question.")
    if len(questions) > settings.max_questions_per_request:
        raise ValidationError(
            f"Too many questions ({len(questions)}). The limit is "
            f"{settings.max_questions_per_request} per submission."
        )

    questionnaire = create_questionnaire(db, payload.name, questions, provider, settings)
    out = QuestionnaireOut.model_validate(questionnaire)
    out.demo_mode = settings.demo_mode
    return out


@router.get("", response_model=List[QuestionnaireSummary])
@limiter.exempt
def list_questionnaires(db: Session = Depends(get_db)) -> List[QuestionnaireSummary]:
    rows = db.execute(
        select(Questionnaire, func.count(QuestionItem.id))
        .outerjoin(QuestionItem)
        .group_by(Questionnaire.id)
        .order_by(Questionnaire.created_at.desc())
    ).all()
    return [
        QuestionnaireSummary(
            id=q.id, name=q.name, created_at=q.created_at, item_count=count
        )
        for q, count in rows
    ]


@router.get("/{questionnaire_id}", response_model=QuestionnaireOut)
@limiter.exempt
def get_one(questionnaire_id: int, db: Session = Depends(get_db)) -> QuestionnaireOut:
    q = _get_or_404(db, questionnaire_id)
    out = QuestionnaireOut.model_validate(q)
    out.demo_mode = get_settings().demo_mode
    return out


@router.patch("/{questionnaire_id}/items/{item_id}", response_model=QuestionItemOut)
def update_item(
    questionnaire_id: int,
    item_id: int,
    payload: QuestionItemUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> QuestionItem:
    item = db.get(QuestionItem, item_id)
    if item is None or item.questionnaire_id != questionnaire_id:
        raise ResourceNotFoundError(f"Item {item_id} was not found in this questionnaire.")
    data = payload.model_dump(exclude_unset=True)
    if "final_answer" in data:
        item.final_answer = data["final_answer"]
    if "status" in data and data["status"] is not None:
        item.status = data["status"]
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{questionnaire_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_questionnaire(
    questionnaire_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    q = _get_or_404(db, questionnaire_id)
    db.delete(q)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{questionnaire_id}/export.csv")
@limiter.exempt
def export_questionnaire_csv(questionnaire_id: int, db: Session = Depends(get_db)) -> Response:
    q = _get_or_404(db, questionnaire_id)
    csv_text = export_csv(q)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in q.name) or "questionnaire"
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.csv"'},
    )
