"""In-memory stand-in for GoHighLevel, so the bridge can be tested without an account."""
from __future__ import annotations

import itertools

from app.config import Settings, load_mapping


class FakeGHL:
    def __init__(self):
        self.contacts: dict[str, dict] = {}       # contact_id -> record
        self.by_email: dict[str, str] = {}
        self.opportunities: dict[str, dict] = {}
        self._ids = itertools.count(1)

    def upsert_contact(self, *, email, first_name="", source="", custom_fields=None):
        cid = self.by_email.get(email)
        is_new = cid is None
        if is_new:
            cid = f"c{next(self._ids)}"
            self.by_email[email] = cid
            self.contacts[cid] = {"email": email, "tags": [], "fields": {}, "source": source}
        rec = self.contacts[cid]
        if first_name:
            rec["first_name"] = first_name
        rec["fields"].update({k: v for k, v in (custom_fields or {}).items() if k and v})
        return cid, is_new

    def add_tags(self, contact_id, tags):
        rec = self.contacts[contact_id]
        rec["tags"] = list(dict.fromkeys(rec["tags"] + tags))

    def find_open_opportunity(self, contact_id, pipeline_id):
        for oid, opp in self.opportunities.items():
            if opp["contact_id"] == contact_id and opp["pipeline_id"] == pipeline_id and opp["status"] == "open":
                return oid
        return None

    def create_opportunity(self, *, contact_id, pipeline_id, stage_id, name, source=""):
        oid = f"o{next(self._ids)}"
        self.opportunities[oid] = {
            "contact_id": contact_id, "pipeline_id": pipeline_id, "stage_id": stage_id,
            "name": name, "status": "open", "source": source,
        }
        return oid


def make_settings(**overrides) -> Settings:
    base = dict(
        bridge_secret="s3cret",
        ghl_token="pit-test",
        ghl_location_id="loc1",
        ghl_pipeline_id="pipe1",
        ghl_stage_new_lead_id="stage-new",
        field_ids={"ig_username": "f_ig", "lead_source": "f_src", "keyword": "f_kw", "manychat_id": "f_mc"},
        allowed_channels=("instagram",),
        mapping=load_mapping(),
    )
    base.update(overrides)
    return Settings(**base)
