"""Unit tests for BM25 retrieval (no DB, no network)."""

from app.models import LibraryEntry
from app.retrieval import retrieve, tokenize


def _entry(id_, question, answer, category="General", tags=""):
    e = LibraryEntry(question=question, answer=answer, category=category, tags=tags)
    e.id = id_
    return e


ENTRIES = [
    _entry(1, "Do you enforce multi-factor authentication (MFA)?", "Yes, MFA is enforced.", tags="mfa"),
    _entry(2, "Is data encrypted at rest?", "Yes, AES-256 at rest.", tags="encryption"),
    _entry(3, "What is your data retention policy?", "Deleted within 30 days.", tags="retention"),
]


def test_tokenize_drops_stopwords_and_short_tokens():
    tokens = tokenize("Do you have an MFA policy?")
    assert "do" not in tokens and "you" not in tokens  # stopwords removed
    assert "mfa" in tokens and "policy" in tokens


def test_retrieve_ranks_relevant_entry_first():
    results = retrieve(ENTRIES, "Do you require MFA for logins?", top_k=3)
    assert results, "expected at least one candidate"
    assert results[0].id == 1  # the MFA entry ranks first


def test_retrieve_matches_encryption_question():
    results = retrieve(ENTRIES, "How is customer data encrypted when stored?", top_k=3)
    assert results[0].id == 2


def test_retrieve_returns_empty_when_no_overlap():
    results = retrieve(ENTRIES, "zzz nonexistent xyzzy", top_k=3)
    assert results == []


def test_retrieve_empty_library():
    assert retrieve([], "anything", top_k=5) == []


def test_retrieve_respects_top_k():
    results = retrieve(ENTRIES, "data encryption mfa policy retention", top_k=2)
    assert len(results) <= 2


def test_scores_are_descending():
    results = retrieve(ENTRIES, "data encryption mfa policy retention", top_k=3)
    scores = [c.score for c in results]
    assert scores == sorted(scores, reverse=True)
