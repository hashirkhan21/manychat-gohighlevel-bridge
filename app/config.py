"""Settings, read once from environment variables (see .env.example)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

MAPPING_PATH = Path(__file__).with_name("mapping.json")


@dataclass(frozen=True)
class Settings:
    bridge_secret: str
    ghl_token: str
    ghl_location_id: str
    ghl_pipeline_id: str
    ghl_stage_new_lead_id: str
    field_ids: dict[str, str] = field(default_factory=dict)
    allowed_channels: tuple[str, ...] = ("instagram",)
    mapping: dict = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ.get
        return cls(
            bridge_secret=env("BRIDGE_SECRET", ""),
            ghl_token=env("GHL_TOKEN", ""),
            ghl_location_id=env("GHL_LOCATION_ID", ""),
            ghl_pipeline_id=env("GHL_PIPELINE_ID", ""),
            ghl_stage_new_lead_id=env("GHL_STAGE_NEW_LEAD_ID", ""),
            field_ids={
                "ig_username": env("GHL_FIELD_IG_USERNAME", ""),
                "lead_source": env("GHL_FIELD_LEAD_SOURCE", ""),
                "keyword": env("GHL_FIELD_KEYWORD", ""),
                "manychat_id": env("GHL_FIELD_MANYCHAT_ID", ""),
            },
            allowed_channels=tuple(
                c.strip().lower() for c in env("ALLOWED_CHANNELS", "instagram").split(",") if c.strip()
            ),
            mapping=load_mapping(),
        )


def load_mapping(path: Path = MAPPING_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
