"""Health / status endpoint.

Exposes whether a key is configured as a BOOLEAN only. The key value itself
is never returned by this or any other endpoint.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..ratelimit import limiter
from ..schemas import HealthOut
from ..seed import library_count

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
@limiter.exempt
def health(db: Session = Depends(get_db)) -> HealthOut:
    settings = get_settings()
    return HealthOut(
        status="ok",
        provider=settings.effective_provider,
        model=settings.ai_model,
        demo_mode=settings.demo_mode,
        has_api_key=bool(settings.anthropic_api_key.strip()),
        library_size=library_count(db),
    )
