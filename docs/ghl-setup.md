# GoHighLevel side: fields, tags, pipeline and follow-up

## 1. Private Integration token

**Settings > Private Integrations > Create**, scopes: `contacts.write`, `contacts.readonly`, `opportunities.write`, `opportunities.readonly`. Put the token and the location ID in `.env`.

## 2. Custom fields (Settings > Custom Fields, folder "Instagram")

| Field | Type | Filled with |
|---|---|---|
| Instagram username | Single line | `ig_username` (without the @) |
| Lead source (last) | Single line | "Instagram DM", "Instagram comment keyword" or "Instagram Story reply" |
| Opt-in keyword | Single line | The comment keyword, for example FLOW30 |
| ManyChat contact ID | Single line | ManyChat's contact ID, so a person can be found in both tools |

Copy each field's ID into `.env`. The contact's built-in **Source** keeps the first opt-in; the custom field shows the latest.

## 3. Tags

| Tag | Meaning |
|---|---|
| `ig-lead` | Came in through Instagram automation (every lead) |
| `manychat` | Created by the ManyChat bridge |
| `src-ig-dm`, `src-ig-comment`, `src-ig-story` | Which entry point(s) they used. A person can collect several |
| `src-manychat-import` | Brought in from a ManyChat export by the backfill script, not a new opt-in |
| `kw-<keyword>` | Which offer or post they responded to, for example `kw-flow30` |

Tags are **added**, never replaced, so tags the team sets by hand stay put.

## 4. Pipeline "Instagram leads"

`New lead` > `Engaged (opened 2+ emails)` > `Booked / trial started` > `Student` > `Not now`

The bridge creates one open opportunity per person in **New lead**. If the same person opts in again from another post, the bridge adds the new tags but doesn't create a second opportunity.

## 5. Follow-up workflow

- **Trigger:** Contact Tag added = `ig-lead`
- **Wait** 2 minutes > **Email** the promised freebie
- **If/Else** on tag `kw-...` to send the email sequence for that offer (for example a 7-day flow series for `kw-flow30`)
- **Wait** 2 days > **Email** #2 ... > on link click, move the opportunity to `Engaged`
- **Goal event:** tag `student` added, which ends the workflow
