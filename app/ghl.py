"""Small GoHighLevel API v2 client: just the calls the bridge needs.

Endpoints follow GoHighLevel's public API v2 (services.leadconnectorhq.com),
authenticated with a Private Integration token for one location.
"""
from __future__ import annotations

import time
from typing import Any

import httpx

BASE_URL = "https://services.leadconnectorhq.com"
API_VERSION = "2021-07-28"
_RETRY_STATUSES = {429, 500, 502, 503, 504}


class GHLError(RuntimeError):
    def __init__(self, status: int, body: str):
        super().__init__(f"GoHighLevel returned {status}: {body[:300]}")
        self.status = status


class GHLClient:
    def __init__(
        self,
        token: str,
        location_id: str,
        *,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 3,
        backoff_seconds: float = 0.5,
    ):
        self.location_id = location_id
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self._http = httpx.Client(
            base_url=BASE_URL,
            timeout=8.0,  # ManyChat waits about 10 s for an External Request
            transport=transport,
            headers={
                "Authorization": f"Bearer {token}",
                "Version": API_VERSION,
                "Accept": "application/json",
            },
        )

    # -- low level -----------------------------------------------------------
    def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        for attempt in range(self.max_retries + 1):
            resp = self._http.request(method, path, **kwargs)
            if resp.status_code in _RETRY_STATUSES and attempt < self.max_retries:
                retry_after = resp.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else self.backoff_seconds * (2 ** attempt)
                time.sleep(min(wait, 4.0))
                continue
            if resp.status_code >= 400:
                raise GHLError(resp.status_code, resp.text)
            return resp.json() if resp.content else {}
        raise GHLError(resp.status_code, resp.text)  # pragma: no cover

    # -- contacts --------------------------------------------------------------
    def upsert_contact(
        self,
        *,
        email: str,
        first_name: str = "",
        source: str = "",
        custom_fields: dict[str, str] | None = None,
    ) -> tuple[str, bool]:
        """Create or update the contact matched on email. Returns (contact_id, is_new)."""
        body: dict[str, Any] = {"locationId": self.location_id, "email": email}
        if first_name:
            body["firstName"] = first_name
        if source:
            body["source"] = source
        fields = [
            {"id": field_id, "field_value": value}
            for field_id, value in (custom_fields or {}).items()
            if field_id and value
        ]
        if fields:
            body["customFields"] = fields
        data = self._request("POST", "/contacts/upsert", json=body)
        return data["contact"]["id"], bool(data.get("new", False))

    def add_tags(self, contact_id: str, tags: list[str]) -> None:
        """Adds tags without removing the ones the contact already has."""
        if tags:
            self._request("POST", f"/contacts/{contact_id}/tags", json={"tags": tags})

    # -- opportunities -----------------------------------------------------------
    def find_open_opportunity(self, contact_id: str, pipeline_id: str) -> str | None:
        data = self._request(
            "GET",
            "/opportunities/search",
            params={
                "location_id": self.location_id,
                "pipeline_id": pipeline_id,
                "contact_id": contact_id,
                "status": "open",
            },
        )
        opps = data.get("opportunities") or []
        return opps[0]["id"] if opps else None

    def create_opportunity(
        self, *, contact_id: str, pipeline_id: str, stage_id: str, name: str, source: str = ""
    ) -> str:
        body = {
            "locationId": self.location_id,
            "pipelineId": pipeline_id,
            "pipelineStageId": stage_id,
            "contactId": contact_id,
            "name": name,
            "status": "open",
        }
        if source:
            body["source"] = source
        data = self._request("POST", "/opportunities/", json=body)
        return data["opportunity"]["id"]
