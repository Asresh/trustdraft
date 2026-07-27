"""Integration tests for the answer-library CRUD endpoints."""


def _valid_entry(**over):
    base = {
        "question": "Do you support SSO?",
        "answer": "Yes, SAML and OIDC single sign-on are supported.",
        "category": "Access Control",
        "tags": "sso,saml",
    }
    base.update(over)
    return base


def test_create_and_get_entry(client):
    r = client.post("/api/library", json=_valid_entry())
    assert r.status_code == 201
    entry = r.json()
    assert entry["id"] > 0
    assert entry["question"] == "Do you support SSO?"

    got = client.get(f"/api/library/{entry['id']}")
    assert got.status_code == 200
    assert got.json()["answer"].startswith("Yes")


def test_create_entry_rejects_blank_question(client):
    r = client.post("/api/library", json=_valid_entry(question="   "))
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_list_and_search(client, seeded):
    r = client.get("/api/library")
    assert r.status_code == 200
    assert len(r.json()) == 45

    # search filters
    r2 = client.get("/api/library", params={"q": "encryption"})
    assert r2.status_code == 200
    assert len(r2.json()) >= 1
    assert all(
        "encrypt" in (e["question"] + e["answer"] + e["tags"]).lower()
        for e in r2.json()
    )


def test_update_entry(client):
    created = client.post("/api/library", json=_valid_entry()).json()
    r = client.put(f"/api/library/{created['id']}", json={"answer": "Updated answer."})
    assert r.status_code == 200
    assert r.json()["answer"] == "Updated answer."
    assert r.json()["question"] == created["question"]  # unchanged


def test_delete_entry(client):
    created = client.post("/api/library", json=_valid_entry()).json()
    r = client.delete(f"/api/library/{created['id']}")
    assert r.status_code == 204
    assert client.get(f"/api/library/{created['id']}").status_code == 404


def test_get_missing_entry_404(client):
    r = client.get("/api/library/999999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_bulk_import(client):
    payload = {"entries": [_valid_entry(question=f"Q{i}?") for i in range(5)]}
    r = client.post("/api/library/import", json=payload)
    assert r.status_code == 201
    assert len(r.json()) == 5
    assert client.get("/api/library").json().__len__() == 5
