"""Plays a few Instagram captures through the real API endpoint, with an in-memory
GoHighLevel standing in for the live account, and prints what ends up in the CRM.

    python scripts/simulate.py > samples/sample-run.md
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app, get_crm, get_settings  # noqa: E402
from tests.fakes import FakeGHL, make_settings  # noqa: E402

CAPTURES = [
    ("Maya DMs the account and types her email", {
        "entry_point": "dm", "email": "Maya.R@Gmail.com ", "first_name": "Maya",
        "ig_username": "@maya.flows", "subscriber_id": "1001"}),
    ("Sam comments FLOW30 on a Reel, gets the auto-DM, mistypes the email", {
        "entry_point": "comment_keyword", "email": "sam@gmial.com", "first_name": "Sam",
        "keyword": "FLOW30", "subscriber_id": "1002"}),
    ("Sam fixes it after 'Did you mean...?'", {
        "entry_point": "comment_keyword", "email": "sam@gmail.com", "first_name": "Sam",
        "keyword": "FLOW30", "subscriber_id": "1002"}),
    ("Maya later replies to a Story about the retreat", {
        "entry_point": "story_reply", "email": "maya.r@gmail.com", "first_name": "Maya",
        "ig_username": "@maya.flows", "subscriber_id": "1001"}),
    ("An old Messenger flow still fires", {
        "entry_point": "dm", "email": "someone@example.com", "channel": "facebook"}),
    ("Someone answers the email question with words", {
        "entry_point": "dm", "email": "later thanks", "subscriber_id": "1003"}),
]


def main():
    crm = FakeGHL()
    app.dependency_overrides[get_settings] = lambda: make_settings()
    app.dependency_overrides[get_crm] = lambda: crm
    client = TestClient(app)

    print("# Sample run\n")
    print("Output of `python scripts/simulate.py`: six Instagram captures sent to the real")
    print("`/manychat/capture` endpoint, with an in-memory GoHighLevel in place of a live account.")
    print("Names and emails are made up.\n")
    for i, (story, payload) in enumerate(CAPTURES, 1):
        r = client.post("/manychat/capture", json=payload, headers={"X-Bridge-Secret": "s3cret"})
        body = {k: v for k, v in r.json().items() if v not in ("", [], False)}
        print(f"## {i}. {story}\n")
        print("Request body:\n```json\n" + json.dumps(payload, indent=2) + "\n```")
        print("Bridge reply (ManyChat maps these into custom fields and branches on `status`):\n```json\n"
              + json.dumps(body, indent=2) + "\n```\n")

    print("## What GoHighLevel holds afterwards\n")
    print(f"Contacts: {len(crm.contacts)}  (6 captures, 2 real people)\n")
    for _cid, rec in crm.contacts.items():
        print(f"- **{rec['email']}** ({rec.get('first_name', '')})")
        print(f"  - tags: {', '.join(rec['tags'])}")
        print(f"  - custom fields: {json.dumps(rec['fields'])}")
    print(f"\nOpportunities: {len(crm.opportunities)} (one per person, in the New lead stage)\n")
    for _oid, opp in crm.opportunities.items():
        print(f"- {opp['name']} ({opp['source']})")


if __name__ == "__main__":
    main()
