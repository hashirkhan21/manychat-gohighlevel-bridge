# Sample run

Output of `python scripts/simulate.py`: six Instagram captures sent to the real
`/manychat/capture` endpoint, with an in-memory GoHighLevel in place of a live account.
Names and emails are made up.

## 1. Maya DMs the account and types her email

Request body:
```json
{
  "entry_point": "dm",
  "email": "Maya.R@Gmail.com ",
  "first_name": "Maya",
  "ig_username": "@maya.flows",
  "subscriber_id": "1001"
}
```
Bridge reply (ManyChat maps these into custom fields and branches on `status`):
```json
{
  "status": "ok",
  "message": "Saved",
  "email": "maya.r@gmail.com",
  "ghl_contact_id": "c1",
  "is_new_contact": true,
  "opportunity_id": "o2",
  "opportunity_created": true,
  "tags": [
    "ig-lead",
    "manychat",
    "src-ig-dm"
  ]
}
```

## 2. Sam comments FLOW30 on a Reel, gets the auto-DM, mistypes the email

Request body:
```json
{
  "entry_point": "comment_keyword",
  "email": "sam@gmial.com",
  "first_name": "Sam",
  "keyword": "FLOW30",
  "subscriber_id": "1002"
}
```
Bridge reply (ManyChat maps these into custom fields and branches on `status`):
```json
{
  "status": "typo",
  "message": "Did you mean sam@gmail.com?",
  "suggestion": "sam@gmail.com"
}
```

## 3. Sam fixes it after 'Did you mean...?'

Request body:
```json
{
  "entry_point": "comment_keyword",
  "email": "sam@gmail.com",
  "first_name": "Sam",
  "keyword": "FLOW30",
  "subscriber_id": "1002"
}
```
Bridge reply (ManyChat maps these into custom fields and branches on `status`):
```json
{
  "status": "ok",
  "message": "Saved",
  "email": "sam@gmail.com",
  "ghl_contact_id": "c3",
  "is_new_contact": true,
  "opportunity_id": "o4",
  "opportunity_created": true,
  "tags": [
    "ig-lead",
    "manychat",
    "src-ig-comment",
    "kw-flow30"
  ]
}
```

## 4. Maya later replies to a Story about the retreat

Request body:
```json
{
  "entry_point": "story_reply",
  "email": "maya.r@gmail.com",
  "first_name": "Maya",
  "ig_username": "@maya.flows",
  "subscriber_id": "1001"
}
```
Bridge reply (ManyChat maps these into custom fields and branches on `status`):
```json
{
  "status": "ok",
  "message": "Saved",
  "email": "maya.r@gmail.com",
  "ghl_contact_id": "c1",
  "opportunity_id": "o2",
  "tags": [
    "ig-lead",
    "manychat",
    "src-ig-story"
  ]
}
```

## 5. An old Messenger flow still fires

Request body:
```json
{
  "entry_point": "dm",
  "email": "someone@example.com",
  "channel": "facebook"
}
```
Bridge reply (ManyChat maps these into custom fields and branches on `status`):
```json
{
  "status": "ignored_channel",
  "message": "Channel 'facebook' is switched off for this bridge."
}
```

## 6. Someone answers the email question with words

Request body:
```json
{
  "entry_point": "dm",
  "email": "later thanks",
  "subscriber_id": "1003"
}
```
Bridge reply (ManyChat maps these into custom fields and branches on `status`):
```json
{
  "status": "invalid_email",
  "message": "That doesn't look like an email address."
}
```

## What GoHighLevel holds afterwards

Contacts: 2  (6 captures, 2 real people)

- **maya.r@gmail.com** (Maya)
  - tags: ig-lead, manychat, src-ig-dm, src-ig-story
  - custom fields: {"f_ig": "maya.flows", "f_src": "Instagram Story reply", "f_mc": "1001"}
- **sam@gmail.com** (Sam)
  - tags: ig-lead, manychat, src-ig-comment, kw-flow30
  - custom fields: {"f_src": "Instagram comment keyword", "f_kw": "FLOW30", "f_mc": "1002"}

Opportunities: 2 (one per person, in the New lead stage)

- Maya - IG DM lead (ManyChat - Instagram DM)
- Sam - IG comment lead (ManyChat - Instagram comment keyword)
