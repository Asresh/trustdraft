"""Answer-library CRUD + bulk import.

The library is the reusable set of approved Q&A pairs the AI draws from.
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..errors import ResourceNotFoundError
from ..models import LibraryEntry
from ..ratelimit import limiter
from ..schemas import (
    LibraryEntryCreate,
    LibraryEntryOut,
    LibraryEntryUpdate,
    LibraryImport,
)

router = APIRouter(prefix="/library", tags=["library"])


def _get_or_404(db: Session, entry_id: int) -> LibraryEntry:
    entry = db.get(LibraryEntry, entry_id)
    if entry is None:
        raise ResourceNotFoundError(f"Library entry {entry_id} was not found.")
    return entry


@router.get("", response_model=List[LibraryEntryOut])
@limiter.exempt
def list_entries(
    db: Session = Depends(get_db),
    q: Optional[str] = Query(default=None, max_length=200),
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> List[LibraryEntry]:
    stmt = select(LibraryEntry).order_by(LibraryEntry.category, LibraryEntry.id)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                LibraryEntry.question.ilike(like),
                LibraryEntry.answer.ilike(like),
                LibraryEntry.tags.ilike(like),
                LibraryEntry.category.ilike(like),
            )
        )
    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


@router.post("", response_model=LibraryEntryOut, status_code=status.HTTP_201_CREATED)
def create_entry(
    payload: LibraryEntryCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> LibraryEntry:
    entry = LibraryEntry(**payload.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/{entry_id}", response_model=LibraryEntryOut)
@limiter.exempt
def get_entry(entry_id: int, db: Session = Depends(get_db)) -> LibraryEntry:
    return _get_or_404(db, entry_id)


@router.put("/{entry_id}", response_model=LibraryEntryOut)
def update_entry(
    entry_id: int,
    payload: LibraryEntryUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> LibraryEntry:
    entry = _get_or_404(db, entry_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None:
            setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(
    entry_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    entry = _get_or_404(db, entry_id)
    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/import", response_model=List[LibraryEntryOut], status_code=status.HTTP_201_CREATED)
def import_entries(
    payload: LibraryImport,
    request: Request,
    db: Session = Depends(get_db),
) -> List[LibraryEntry]:
    created: List[LibraryEntry] = []
    for item in payload.entries:
        entry = LibraryEntry(**item.model_dump())
        db.add(entry)
        created.append(entry)
    db.commit()
    for entry in created:
        db.refresh(entry)
    return created
