# ManyChat to GoHighLevel bridge (Instagram email capture)

[![tests](https://github.com/hashirkhan21/manychat-gohighlevel-bridge/actions/workflows/tests.yml/badge.svg)](https://github.com/hashirkhan21/manychat-gohighlevel-bridge/actions/workflows/tests.yml)

Every email someone shares on Instagram, by **DM keyword, comment keyword or Story reply**, lands in **GoHighLevel** as one clean contact with the right tags, custom fields and a pipeline opportunity, and starts the right follow-up workflow.

> Built as a demo for this use case. The code and tests run locally against a mocked GoHighLevel API. It has not been run against a live ManyChat or GoHighLevel account, and it has no production usage behind it.

## What it does

```mermaid
flowchart LR
    A[Instagram DM keyword] --> D
    B[Comment keyword<br/>auto-DM] --> D
    C[Story reply] --> D
    D[ManyChat flow<br/>asks for email early<br/>User Input: Email] --> E[External Request<br/>POST /manychat/capture]
    E --> F{Bridge}
    F -- typo / invalid --> G[Back to ManyChat:<br/>Did you mean ...?]
    F -- Messenger --> H[Ignored]
    F -- ok --> I[GoHighLevel<br/>upsert contact by email]
    I --> J[Add tags<br/>ig-lead, src-ig-*, kw-*]
    J --> K[Opportunity in<br/>Instagram leads pipeline<br/>one per person]
    K --> L[GHL workflow<br/>tag added: ig-lead<br/>email follow-up]
```

| Problem | How the bridge handles it |
|---|---|
| Emails typed on phones (`Maya@Gmail.com.`, `sam@gmial.com`) | Cleans spacing, case and punctuation, and sends "Did you mean sam@gmail.com?" back to the flow instead of saving a bad address |
| Same student opts in from a DM, then a Reel, then a Story | Upserts on email, so it's one contact. Tags are added, never overwritten, and only one open opportunity is created |
| Knowing which post or offer brought someone in | Source tag per entry point (`src-ig-dm`, `src-ig-comment`, `src-ig-story`) plus a keyword tag (`kw-flow30`) and custom fields |
| Old Messenger automations still firing | Only channels listed in `ALLOWED_CHANNELS` (default `instagram`) can write to the CRM. See the audit checklist for switching them off in ManyChat |
| Instagram's 24-hour messaging window | Flows ask for the email in the first message or two. Nurture runs by email in GoHighLevel, where there's no window |
| GoHighLevel rate limits or a hiccup | Retries 429/5xx with backoff. If it still fails, ManyChat gets `crm_error` and tags the contact for a retry, so no lead is lost |

## Repo layout

| Path | What it is |
|---|---|
| `app/main.py` | FastAPI endpoint ManyChat's External Request calls (`POST /manychat/capture`), secret-header check |
| `app/bridge.py` | Routing: validate email, map entry point to tags and fields, upsert, tag, one opportunity per person |
| `app/ghl.py` | Small GoHighLevel API v2 client (contacts upsert, add tags, search and create opportunities), with retries |
| `app/emails.py` | Email clean-up and common domain typo suggestions |
| `app/mapping.json` | Entry points, their tags and opportunity names. Add a new entry point here without touching code |
| `manychat/external-request-body.json` | The JSON body to paste into ManyChat's External Request |
| `docs/manychat-flows.md` | The three Instagram flows, response mapping and the 24-hour window rules |
| `docs/ghl-setup.md` | GoHighLevel custom fields, tags, pipeline stages and the follow-up workflow |
| `docs/audit-checklist.md` | Account audit: stopping stray Messenger replies, archiving unused flows, Pro features to switch on |
| `app/backfill.py`, `scripts/backfill.py` | One-off import of contacts already in ManyChat (CSV export) into GoHighLevel, dry run by default |
| `samples/sample-run.md` | Real output of `scripts/simulate.py`: 6 captures, 2 people, what GoHighLevel ends up holding |

## Run it

Python 3.10+.

```bash
pip install -r requirements.txt
python -m pytest -q                         # 26 tests, no accounts needed
python scripts/simulate.py                  # walk-through with a mocked GoHighLevel
cp .env.example .env                        # then fill in your GHL token, location, pipeline and field IDs
uvicorn app.main:app --port 8000            # the endpoint ManyChat calls
```

### Run with Docker

```bash
cp .env.example .env   # then fill it in
docker build -t manychat-ghl-bridge .
docker run --env-file .env -p 8000:8000 manychat-ghl-bridge
```

Host it anywhere that gives an HTTPS URL (Render, Railway, Fly.io, a small VPS), then paste that URL into the External Request action in each flow.

## Bring in the contacts you already have

The bridge catches new opt-ins. Contacts collected before it was switched on can be sent across once from a ManyChat CSV export, through the same email checks and the same one-contact-per-person rule:

```bash
python scripts/backfill.py export.csv                    # dry run: shows what would be sent, sends nothing
python scripts/backfill.py export.csv --report out.csv   # same, plus a row-by-row CSV report
set -a; source .env; set +a                              # load your GHL_* settings
python scripts/backfill.py export.csv --apply            # sends to GoHighLevel
```

Dry run on `samples/manychat-export-sample.csv` (made-up contacts):

```
row    2  would_send         priya.k@example.com
row    3  would_send         tom@example.com
row    4  typo               ana@gmial.com  did you mean ana@gmail.com? not sent
row    5  invalid_email      not given  skipped
row    6  duplicate_in_file  priya.k@example.com  already in this export
row    7  invalid_email        skipped

Summary: would_send: 2, typo: 1, invalid_email: 2, duplicate_in_file: 1
```

- Column names are matched loosely (`Email` / `E-mail`, `Contact Id` / `User Id`, and so on), so small differences between exports don't matter.
- Imported contacts get the `src-manychat-import` tag on top of the usual ones, so you can tell them apart from new opt-ins.
- Running the same export twice adds nothing new: contacts merge on email and keep one opportunity.
- If GoHighLevel errors on a row, the rest still go through, and that row shows `crm_error` in the report so it can be re-run.

The `--apply` path uses the same GoHighLevel client as the live endpoint and, like it, has only been tested against a mocked API.

## Response ManyChat gets back

```json
{
  "status": "ok",
  "message": "Saved",
  "email": "maya.r@gmail.com",
  "ghl_contact_id": "c1",
  "is_new_contact": true,
  "opportunity_id": "o2",
  "opportunity_created": true,
  "tags": ["ig-lead", "manychat", "src-ig-dm"]
}
```

`status` is one of `ok`, `typo` (with `suggestion`), `invalid_email`, `ignored_channel`, `unknown_entry_point` or `crm_error`, and the flow branches on it.

## Why a small bridge and not only ManyChat's built-in action

ManyChat Pro's own GoHighLevel/webhook options work for a basic "send contact over". A bridge adds the parts that keep the CRM clean as volume grows: typo checks before saving, one contact and one opportunity per person across all entry points, additive tags, a Messenger guard and retries. If the account only needs the basics, the same field and tag plan in `docs/ghl-setup.md` works with the built-in action too.

## License

MIT
