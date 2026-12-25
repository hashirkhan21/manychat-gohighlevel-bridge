"""Backfill: push contacts that are already in ManyChat into GoHighLevel.

The live bridge only sees new opt-ins. Accounts that have run ManyChat for a
while already hold hundreds of contacts with emails, so this reads a ManyChat
contacts export (CSV) and sends each one through the same routing as the live
endpoint: same email checks, same additive tags, one contact and one
opportunity per person.

Dry run by default: nothing is sent to GoHighLevel until you pass --apply.
"""
from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .bridge import CRM, Capture, Result, handle_capture
from .config import Settings
from .emails import check_email
from .ghl import GHLError

# Export column names differ between ManyChat versions and custom exports,
# so each field accepts a few spellings (compared case-insensitively).
COLUMN_ALIASES = {
    "email": ["email", "e-mail", "email address"],
    "first_name": ["first name", "first_name", "firstname", "name"],
    "ig_username": ["instagram username", "ig username", "ig_username", "instagram"],
    "subscriber_id": ["contact id", "subscriber id", "user id", "id"],
    "keyword": ["keyword", "opt-in keyword", "last keyword"],
}

REPORT_FIELDS = ["row", "email", "status", "detail", "ghl_contact_id"]


@dataclass
class RowOutcome:
    row: int
    email: str
    status: str          # would_send | ok | typo | invalid_email | duplicate_in_file | crm_error | ...
    detail: str = ""
    ghl_contact_id: str = ""


def _resolve_columns(header: Iterable[str]) -> dict[str, str]:
    lookup = {h.strip().lower(): h for h in header if h}
    resolved = {}
    for field, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lookup:
                resolved[field] = lookup[alias]
                break
    if "email" not in resolved:
        raise ValueError(
            "No email column found. Expected one of: " + ", ".join(COLUMN_ALIASES["email"]))
    return resolved


def read_export(path: Path) -> list[dict[str, str]]:
    """Rows of a ManyChat contacts export. UTF-8 is expected; a file re-saved from Excel on
    Windows (cp1252, so "José" is not valid UTF-8) is read too instead of failing."""
    try:
        return _read_export(path, "utf-8-sig")
    except UnicodeDecodeError:
        return _read_export(path, "cp1252")


def _read_export(path: Path, encoding: str) -> list[dict[str, str]]:
    with open(path, newline="", encoding=encoding) as fh:
        reader = csv.DictReader(fh)
        cols = _resolve_columns(reader.fieldnames or [])
        rows = []
        for raw in reader:
            rows.append({field: (raw.get(col) or "").strip() for field, col in cols.items()})
        return rows


def run_backfill(
    rows: list[dict[str, str]],
    settings: Settings,
    crm: CRM | None,
    *,
    apply: bool = False,
    entry_point: str = "import",
) -> list[RowOutcome]:
    """Process export rows. With apply=False (dry run) the CRM is never called."""
    outcomes: list[RowOutcome] = []
    seen: set[str] = set()
    for i, row in enumerate(rows, start=2):  # row 1 is the header
        raw_email = row.get("email", "")
        check = check_email(raw_email)
        if check.status == "invalid":
            outcomes.append(RowOutcome(i, raw_email, "invalid_email", "skipped"))
            continue
        if check.status == "typo":
            outcomes.append(RowOutcome(i, raw_email, "typo", f"did you mean {check.suggestion}? not sent"))
            continue
        if check.email in seen:
            outcomes.append(RowOutcome(i, check.email, "duplicate_in_file", "already in this export"))
            continue
        if not apply:
            seen.add(check.email)
            outcomes.append(RowOutcome(i, check.email, "would_send"))
            continue

        capture = Capture(
            entry_point=entry_point,
            email=check.email,
            subscriber_id=row.get("subscriber_id", ""),
            first_name=row.get("first_name", ""),
            ig_username=row.get("ig_username", ""),
            keyword=row.get("keyword", ""),
        )
        try:
            result: Result = handle_capture(capture, settings, crm)
        except GHLError as exc:
            # Not marked as seen, so a later row with the same email gets another try.
            outcomes.append(RowOutcome(i, check.email, "crm_error", str(exc)[:200]))
            continue
        seen.add(check.email)
        detail = "new contact" if result.is_new_contact else "merged with existing contact"
        outcomes.append(RowOutcome(i, check.email, result.status, detail, result.ghl_contact_id))
    return outcomes


def write_report(outcomes: list[RowOutcome], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=REPORT_FIELDS)
        writer.writeheader()
        for o in outcomes:
            writer.writerow({"row": o.row, "email": o.email, "status": o.status,
                             "detail": o.detail, "ghl_contact_id": o.ghl_contact_id})


def summarise(outcomes: list[RowOutcome]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for o in outcomes:
        counts[o.status] = counts.get(o.status, 0) + 1
    return counts
