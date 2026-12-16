"""FastAPI app that ManyChat's External Request action calls.

Run:  uvicorn app.main:app --port 8000
"""
from __future__ import annotations

import hmac
import logging
from dataclasses import asdict
from functools import lru_cache

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .bridge import CRM, Capture, handle_capture
from .config import Settings
from .ghl import GHLClient, GHLError

log = logging.getLogger("bridge")
app = FastAPI(title="ManyChat to GoHighLevel bridge", version="1.0.0")


class CapturePayload(BaseModel):
    entry_point: str = Field(..., description="dm | comment_keyword | story_reply")
    email: str
    subscriber_id: str = ""
    first_name: str = ""
    ig_username: str = ""
    keyword: str = ""
    channel: str = "instagram"


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()


def get_crm(settings: Settings = Depends(get_settings)) -> CRM:
    return GHLClient(settings.ghl_token, settings.ghl_location_id)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/manychat/capture")
def capture(
    payload: CapturePayload,
    x_bridge_secret: str = Header(default=""),
    settings: Settings = Depends(get_settings),
    crm: CRM = Depends(get_crm),
) -> dict:
    if not settings.bridge_secret or not hmac.compare_digest(x_bridge_secret, settings.bridge_secret):
        raise HTTPException(status_code=401, detail="bad secret")
    try:
        result = handle_capture(Capture(**payload.model_dump()), settings, crm)
    except GHLError as exc:
        # Answer 200 so the ManyChat flow can branch on status instead of stalling.
        log.error("GoHighLevel error for %s: %s", payload.entry_point, exc)
        return {"status": "crm_error", "message": "Saved in ManyChat, CRM sync failed. Retry later."}
    log.info("capture %s -> %s", payload.entry_point, result.status)
    return asdict(result)
