from fastapi.testclient import TestClient

from app.main import app, get_crm, get_settings
from tests.fakes import FakeGHL, make_settings


def _client(crm):
    app.dependency_overrides[get_settings] = lambda: make_settings()
    app.dependency_overrides[get_crm] = lambda: crm
    return TestClient(app)


def test_rejects_wrong_secret():
    client = _client(FakeGHL())
    r = client.post("/manychat/capture", json={"entry_point": "dm", "email": "a@example.com"},
                    headers={"X-Bridge-Secret": "nope"})
    assert r.status_code == 401


def test_returns_fields_manychat_can_map():
    client = _client(FakeGHL())
    r = client.post("/manychat/capture",
                    json={"entry_point": "dm", "email": "a@example.com", "first_name": "Ana"},
                    headers={"X-Bridge-Secret": "s3cret"})
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "ok" and body["ghl_contact_id"]
    assert set(body) >= {"status", "message", "suggestion", "ghl_contact_id", "tags"}
