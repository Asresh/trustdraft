"""Integration tests for the questionnaire endpoints, including every
provider failure path. The AI provider is always a fake — no network."""

import pytest

from app.errors import (
    InvalidAPIKeyError,
    MissingAPIKeyError,
    ProviderOutageError,
    ProviderOutputError,
    ProviderRateLimitError,
    ProviderTimeoutError,
)
from tests.conftest import EchoProvider, RaisingProvider, use_provider


# ------------------------------ happy path --------------------------------
def test_create_questionnaire_from_list(client, seeded):
    use_provider(EchoProvider())
    r = client.post("/api/questionnaires", json={
        "name": "Acme Assessment",
        "questions": ["Do you enforce MFA?", "Is data encrypted at rest?"],
    })
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Acme Assessment"
    assert len(body["items"]) == 2
    item = body["items"][0]
    assert item["confidence"] in ("high", "medium", "low")
    assert isinstance(item["source_ids"], list)
    assert item["status"] == "needs_review"


def test_create_from_raw_text_parses_lines(client, seeded):
    use_provider(EchoProvider())
    r = client.post("/api/questionnaires", json={
        "name": "Pasted",
        "raw_text": "1. Do you enforce MFA?\n2. Is data encrypted at rest?",
    })
    assert r.status_code == 201
    assert len(r.json()["items"]) == 2


def test_get_list_patch_delete_flow(client, seeded):
    use_provider(EchoProvider())
    created = client.post("/api/questionnaires", json={
        "name": "Flow", "questions": ["Do you enforce MFA?"],
    }).json()
    qid, item_id = created["id"], created["items"][0]["id"]

    assert client.get(f"/api/questionnaires/{qid}").status_code == 200

    listing = client.get("/api/questionnaires").json()
    assert any(q["id"] == qid and q["item_count"] == 1 for q in listing)

    patched = client.patch(
        f"/api/questionnaires/{qid}/items/{item_id}",
        json={"final_answer": "Human-approved answer.", "status": "approved"},
    )
    assert patched.status_code == 200
    assert patched.json()["final_answer"] == "Human-approved answer."
    assert patched.json()["status"] == "approved"

    assert client.delete(f"/api/questionnaires/{qid}").status_code == 204
    assert client.get(f"/api/questionnaires/{qid}").status_code == 404


def test_export_csv(client, seeded):
    use_provider(EchoProvider())
    created = client.post("/api/questionnaires", json={
        "name": "Export Me", "questions": ["Do you enforce MFA?"],
    }).json()
    r = client.get(f"/api/questionnaires/{created['id']}/export.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    assert "Question" in r.text


# ------------------------------ validation --------------------------------
def test_no_questions_is_422(client):
    use_provider(EchoProvider())
    r = client.post("/api/questionnaires", json={"name": "Empty"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_blank_name_is_422(client):
    use_provider(EchoProvider())
    r = client.post("/api/questionnaires", json={"name": "  ", "questions": ["Q?"]})
    assert r.status_code == 422


def test_too_many_questions_is_422(client, monkeypatch):
    use_provider(EchoProvider())
    r = client.post("/api/questionnaires", json={
        "name": "Big", "questions": [f"Q{i}?" for i in range(51)],
    })
    assert r.status_code == 422
    assert "limit" in r.json()["error"]["message"].lower()


# --------------------------- provider failure paths -----------------------
@pytest.mark.parametrize(
    "error, expected_status, expected_code",
    [
        (MissingAPIKeyError(), 503, "missing_api_key"),
        (InvalidAPIKeyError(), 502, "invalid_api_key"),        # blank/malformed/revoked key
        (ProviderRateLimitError(), 429, "provider_rate_limited"),
        (ProviderTimeoutError(), 504, "provider_timeout"),
        (ProviderOutageError(), 502, "provider_unavailable"),
        (ProviderOutputError(), 502, "malformed_model_output"),
    ],
)
def test_provider_errors_return_clean_messages(client, seeded, error, expected_status, expected_code):
    use_provider(RaisingProvider(error))
    r = client.post("/api/questionnaires", json={
        "name": "Failing", "questions": ["Do you enforce MFA?"],
    })
    assert r.status_code == expected_status
    body = r.json()
    assert body["error"]["code"] == expected_code
    assert body["error"]["message"]  # human-readable
    # No stack trace / internal detail leaked
    assert "Traceback" not in r.text
    assert "sk-" not in r.text


# ------------------------------ rate limiting -----------------------------
def test_answer_endpoint_rate_limited(client, seeded):
    """The AI endpoint is capped at 20/minute in the test config."""
    use_provider(EchoProvider())
    payload = {"name": "RL", "questions": ["Do you enforce MFA?"]}
    statuses = [client.post("/api/questionnaires", json=payload).status_code for _ in range(21)]
    assert statuses[:20] == [201] * 20
    assert statuses[20] == 429
