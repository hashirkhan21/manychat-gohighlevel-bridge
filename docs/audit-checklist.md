# ManyChat account audit checklist

The order I'd work through an existing ManyChat Pro account before building anything new.

## Stop the stray Messenger replies
1. **Settings > Channels:** check whether Facebook Messenger is still connected. If the business doesn't use Messenger any more, disconnect it.
2. If Messenger must stay connected: **Automation > Default Reply** and **Welcome Message** for the Messenger channel, switch them off.
3. **Automation > Keywords** and every **Flow** trigger: filter by channel = Messenger and deactivate the old ones.
4. Check **Sequences** for old subscribers still enrolled, and **Growth Tools** (old ref links, comment growth tools on Facebook posts).
5. On the bridge side, `ALLOWED_CHANNELS=instagram` means any Messenger flow that still fires can't write a lead into GoHighLevel.

## Clean out unused automations
- Sort flows by **last modified** and **runs in the last 30 days**. Anything with zero runs and no live trigger goes into an `Archive` folder (not deleted, so it can be restored).
- Rename the live ones `IG | DM | FLOW`, `IG | Comment | FLOW30`, `IG | Story | Retreat` so anyone can see what fires where.

## Organise contacts and chats
- Tag existing contacts by how they came in (where the data allows), and remove duplicate or test tags.
- Create Live Chat **folders / segments**: Needs a human, Has email, No email yet.
- Export existing contacts that have an email (and opted in) and send them across once with `scripts/backfill.py` (dry run first), so GoHighLevel starts complete.

## Pro features usually worth switching on
- **Instagram conversation starters** (the question buttons people see when they open a new DM).
- **Comment automation** with public auto-reply on every Reel that has an offer.
- **Story mention / reply** triggers.
- **Live Chat assignment rules** and saved replies for the team.
- **AI intent triggers** (needs ManyChat's AI add-on), so a DM asking "how much is the teacher training?" gets the right flow even without the exact keyword.
