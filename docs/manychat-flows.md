# ManyChat side: the three Instagram entry points

Every entry point ends in the same **External Request** action, so there is one place to maintain the CRM connection. Only `entry_point` (and `keyword` for comments) changes between flows.

## The External Request action

- **Method / URL:** `POST https://<your-bridge-host>/manychat/capture`
- **Headers:** `X-Bridge-Secret: <BRIDGE_SECRET>` and `Content-Type: application/json`
- **Body:** `manychat/external-request-body.json`. Insert each `{{...}}` value with ManyChat's variable picker (the names in the file are placeholders for: email, contact ID, first name, Instagram username).
- **Response mapping:** map `$.status` to a custom field `crm_status`, `$.suggestion` to `email_suggestion`, `$.ghl_contact_id` to `ghl_contact_id`.
- Add a **Condition** on `crm_status` right after it:

| `crm_status` | Next step in the flow |
|---|---|
| `ok` | Send the freebie / thank-you message |
| `typo` | "Did you mean {{email_suggestion}}?" with Yes / No quick replies. Yes sets Email to the suggestion and repeats the request |
| `invalid_email` | "Hmm, that doesn't look like an email. Could you type it again?" (loop once, then hand over to a human) |
| `crm_error` | Still send the freebie, tag `crm-retry` in ManyChat so nothing is lost |

## Flow 1: DM keyword (`entry_point: dm`)

1. Trigger: **Instagram > Direct Message** contains a keyword (for example `FLOW`).
2. First reply delivers value and asks for the email in the **same message**: "Here's the 10-minute morning flow. What email should I send the full 7-day plan to?"
3. **User Input** block, reply type **Email**, saved to the system Email field.
4. External Request with `entry_point: dm`, then the condition table above.

## Flow 2: comment keyword (`entry_point: comment_keyword`)

1. Trigger: **Instagram > Post or Reel Comments**, keyword list (for example `FLOW30`), with the public reply "Sent you a DM 🙏" switched on.
2. The automatic private reply goes out once. Instagram only lets the conversation continue after the person replies, so the opening DM has a **button** ("Send it to me") rather than a question.
3. After the button tap, ask for the email, User Input (Email), then the External Request with `entry_point: comment_keyword` and `keyword` set to the trigger keyword.

## Flow 3: Story reply (`entry_point: story_reply`)

1. Trigger: **Instagram > Story Reply** (all Stories or a chosen one), or a Story mention.
2. Thank them, give the link, ask for the email in that first reply.
3. User Input (Email), External Request with `entry_point: story_reply`.

## The 24-hour window, and why follow-ups live in GoHighLevel

Instagram allows automated replies only within 24 hours of the person's last message. So:

- Ask for the email **in the first or second message**, while the window is open, never at the end of a long flow.
- Don't schedule ManyChat "smart delay" follow-ups past 24 hours on Instagram. Once the email is in GoHighLevel, the nurture continues there by email, where there's no window.
- If someone hasn't given an email inside the window, a human can still answer them from the Live Chat inbox, but automation can't.
