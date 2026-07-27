"""Seed the answer library with realistic demo data on first run.

Runs only when the library is empty and SEED_DEMO_DATA is true, so it never
clobbers a user's real library. The demo data describes a fictional vendor.
"""

from __future__ import annotations

import json
import logging
import os
from typing import List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .models import LibraryEntry

logger = logging.getLogger("trustdraft")

_DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "demo_library.json")


def _load_demo_entries() -> List[dict]:
    with open(os.path.abspath(_DATA_FILE), "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return payload.get("entries", [])


def library_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(LibraryEntry)) or 0


def seed_if_empty(db: Session) -> int:
    """Insert demo entries if the library is empty. Returns rows inserted."""
    settings = get_settings()
    if not settings.seed_demo_data:
        return 0
    if library_count(db) > 0:
        return 0

    entries = _load_demo_entries()
    for item in entries:
        db.add(
            LibraryEntry(
                question=item["question"],
                answer=item["answer"],
                category=item.get("category", "General"),
                tags=item.get("tags", ""),
            )
        )
    db.commit()
    logger.info("Seeded %d demo library entries", len(entries))
    return len(entries)
