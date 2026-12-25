"""The routing logic: one ManyChat capture in, one tidy GoHighLevel contact out."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field, replace
from typing import Protocol

from .config import Settings
from .emails import check_email


class CRM(Protocol):
    def upsert_contact(self, *, email: str, first_name: str = "", source: str = "",
                       custom_fields: dict[str, str] | None = None) -> tuple[str, bool]: ...
    def add_tags(self, contact_id: str, tags: list[str]) -> None: ...
    def find_open_opportunity(self, contact_id: str, pipeline_id: str) -> str | None: ...
    def create_opportunity(self, *, contact_id: str, pipeline_id: str, stage_id: str,
                           name: str, source: str = "") -> str: ...


@dataclass
class Capture:
    """What ManyChat sends (see manychat/external-request-body.json)."""
    entry_point: str
    email: str
    subscriber_id: str = ""
    first_name: str = ""
    ig_username: str = ""
    keyword: str = ""
    channel: str = "instagram"


@dataclass
class Result:
    status: str                       # ok | typo | invalid_email | ignored_channel | unknown_entry_point
    message: str = ""
    email: str = ""
    suggestion: str = ""
    ghl_contact_id: str = ""
    is_new_contact: bool = False
    opportunity_id: str = ""
    opportunity_created: bool = False
    tags: list[str] = field(default_factory=list)


def _slug(text: str) -> str:
    """Tag-safe form of a keyword: "Guía Gratis!" -> "guia-gratis"."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:40].strip("-")


def tags_for(capture: Capture, mapping: dict) -> list[str]:
    entry = mapping["entry_points"][capture.entry_point]
    tags = list(mapping.get("base_tags", [])) + list(entry.get("tags", []))
    prefix = entry.get("keyword_tag_prefix")
    slug = _slug(capture.keyword or "")
    if prefix and slug:  # an emoji-only keyword would otherwise tag everyone "kw-"
        tags.append(prefix + slug)
    # keep order, drop duplicates
    return list(dict.fromkeys(tags))


# Longest value kept per field. ManyChat passes whatever the person typed; GoHighLevel
# rejects or cuts very long values, so they are trimmed here instead of failing the lead.
FIELD_LIMITS = {"first_name": 100, "ig_username": 64, "keyword": 100, "subscriber_id": 64}


def _tidy(capture: Capture) -> Capture:
    """Strip spaces, collapse runs of whitespace and trim over-long fields."""
    changes = {}
    for name, limit in FIELD_LIMITS.items():
        value = " ".join(str(getattr(capture, name) or "").split())
        changes[name] = value[:limit].rstrip()
    ig = changes["ig_username"]
    # a pasted profile link: "https://www.instagram.com/maya.flows/?hl=en" -> "maya.flows"
    if m := re.match(r"(?:https?://)?(?:www\.)?instagram\.com/([A-Za-z0-9._]+)", ig, re.IGNORECASE):
        ig = m.group(1)
    changes["ig_username"] = ig.lstrip("@")
    return replace(capture, **changes)


def handle_capture(capture: Capture, settings: Settings, crm: CRM) -> Result:
    capture = _tidy(capture)
    channel = (capture.channel or "instagram").lower()
    if channel not in settings.allowed_channels:
        return Result("ignored_channel", message=f"Channel '{channel}' is switched off for this bridge.")

    entry = settings.mapping["entry_points"].get(capture.entry_point)
    if entry is None:
        return Result("unknown_entry_point", message=f"No mapping for '{capture.entry_point}'.")

    check = check_email(capture.email)
    if check.status == "invalid":
        return Result("invalid_email", message="That doesn't look like an email address.")
    if check.status == "typo":
        return Result("typo", suggestion=check.suggestion,
                      message=f"Did you mean {check.suggestion}?")

    ids = settings.field_ids
    custom_fields = {
        ids.get("ig_username", ""): capture.ig_username.lstrip("@"),
        ids.get("lead_source", ""): entry["label"],
        ids.get("keyword", ""): capture.keyword,
        ids.get("manychat_id", ""): capture.subscriber_id,
    }
    contact_id, is_new = crm.upsert_contact(
        email=check.email,
        first_name=capture.first_name.strip(),
        source=f"ManyChat - {entry['label']}",
        custom_fields=custom_fields,
    )

    tags = tags_for(capture, settings.mapping)
    crm.add_tags(contact_id, tags)

    # One open opportunity per person, however many times they opt in.
    opp_id = crm.find_open_opportunity(contact_id, settings.ghl_pipeline_id)
    created = False
    if opp_id is None:
        name = f"{capture.first_name.strip() or check.email} - {entry['opportunity_name']}"
        opp_id = crm.create_opportunity(
            contact_id=contact_id,
            pipeline_id=settings.ghl_pipeline_id,
            stage_id=settings.ghl_stage_new_lead_id,
            name=name,
            source=f"ManyChat - {entry['label']}",
        )
        created = True

    return Result(
        "ok",
        message="Saved",
        email=check.email,
        ghl_contact_id=contact_id,
        is_new_contact=is_new,
        opportunity_id=opp_id,
        opportunity_created=created,
        tags=tags,
    )
