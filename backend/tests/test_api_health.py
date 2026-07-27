"""Integration tests for the health endpoint (and the key-safety guarantee)."""


def test_health_demo_mode(client, seeded):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["demo_mode"] is True          # no key configured in tests
    assert body["has_api_key"] is False
    assert body["provider"] == "mock"
    assert body["library_size"] == 45


def test_health_never_returns_key_value(client):
    """The raw key must never appear anywhere in the health payload."""
    r = client.get("/api/health")
    assert "anthropic_api_key" not in r.text.lower()
    assert "sk-" not in r.text  # no key-looking material
    # Only the boolean view is present.
    assert "has_api_key" in r.json()


def test_root_ok(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"] == "TrustDraft API"
