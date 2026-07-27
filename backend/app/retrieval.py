"""Keyword retrieval over the answer library using BM25.

Deliberately embedding-free: BM25 needs no vector database and no second API
key, which keeps the "bring your own (single) LLM key" promise intact. For the
library sizes this tool targets (hundreds to low-thousands of entries) an
in-memory BM25 index rebuilt per request is more than fast enough.
"""

from __future__ import annotations

import re
from typing import List, Sequence

from rank_bm25 import BM25Okapi

from .models import LibraryEntry
from .providers.base import Candidate

_WORD_RE = re.compile(r"[a-z0-9]+")

# Small, security-questionnaire-aware stopword list. Kept short so meaningful
# terms like "data", "access", "encryption" are always retained.
_STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are",
    "do", "does", "your", "you", "we", "our", "with", "how", "what", "which",
    "please", "describe", "provide", "have", "has", "any", "that", "this", "be",
}


def tokenize(text: str) -> List[str]:
    return [t for t in _WORD_RE.findall(text.lower()) if t not in _STOPWORDS and len(t) > 1]


def _document_for(entry: LibraryEntry) -> str:
    # Weight the question by repeating it, then add tags/category/answer context.
    return " ".join([entry.question, entry.question, entry.tags, entry.category, entry.answer])


def retrieve(
    entries: Sequence[LibraryEntry],
    query: str,
    top_k: int,
) -> List[Candidate]:
    """Return up to `top_k` library entries most relevant to `query`."""
    if not entries or top_k <= 0:
        return []

    corpus_tokens = [tokenize(_document_for(e)) for e in entries]
    # Guard against entries that tokenize to nothing (BM25 needs non-empty docs).
    corpus_tokens = [toks if toks else ["__empty__"] for toks in corpus_tokens]

    bm25 = BM25Okapi(corpus_tokens)
    query_tokens = tokenize(query)
    if not query_tokens:
        return []
    query_set = set(query_tokens)

    scores = bm25.get_scores(query_tokens)
    ranked = sorted(range(len(entries)), key=lambda i: scores[i], reverse=True)

    candidates: List[Candidate] = []
    for idx in ranked:
        if len(candidates) >= top_k:
            break
        # Include a candidate only if it shares at least one query term. We test
        # token overlap rather than the BM25 sign, because on very small
        # libraries BM25's IDF can be negative even for a clearly-matching entry.
        if not (query_set & set(corpus_tokens[idx])):
            continue
        score = float(scores[idx])
        e = entries[idx]
        candidates.append(
            Candidate(
                id=e.id,
                question=e.question,
                answer=e.answer,
                category=e.category,
                # Clamp for display; negative BM25 (tiny-library IDF) isn't meaningful.
                score=round(max(score, 0.0), 4),
            )
        )
    return candidates
