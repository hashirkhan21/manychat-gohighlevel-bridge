"""Checks the HTTP calls the client sends, using httpx's MockTransport (no network)."""
import json

import httpx
import pytest

from app.ghl import GHLClient, GHLError


def _client(handler, **kw):
    return GHLClient("pit-test", "loc1", transport=httpx.MockTransport(handler), backoff_seconds=0, **kw)


def test_upsert_sends_location_headers_and_custom_fields():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["headers"] = request.headers
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"new": True, "contact": {"id": "abc"}})

    cid, is_new = _client(handler).upsert_contact(
        email="a@example.com", first_name="Ana", custom_fields={"f_ig": "ana", "f_empty": "", "": "x"})
    assert (cid, is_new) == ("abc", True)
    assert seen["path"] == "/contacts/upsert"
    assert seen["headers"]["Authorization"] == "Bearer pit-test"
    assert seen["headers"]["Version"] == "2021-07-28"
    assert seen["body"]["locationId"] == "loc1"
    assert seen["body"]["customFields"] == [{"id": "f_ig", "field_value": "ana"}]


def test_retries_on_rate_limit_then_succeeds():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(429, headers={"Retry-After": "0"})
        return httpx.Response(200, json={"opportunities": []})

    assert _client(handler).find_open_opportunity("abc", "pipe1") is None
    assert calls["n"] == 3


def test_raises_on_client_error():
    def handler(request):
        return httpx.Response(422, json={"message": "pipelineStageId is invalid"})

    with pytest.raises(GHLError) as exc:
        _client(handler).create_opportunity(contact_id="abc", pipeline_id="p", stage_id="bad", name="x")
    assert exc.value.status == 422
