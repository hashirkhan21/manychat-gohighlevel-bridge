"""Email clean-up and validation for addresses typed into Instagram DMs.

People type emails on their phone, so the common failures are stray spaces,
capital letters, a trailing full stop, and misspelled domains (gmial.com).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_LABEL = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"  # a domain label can't start or end with "-"
_EMAIL_RE = re.compile(r"^[a-z0-9._%+'-]+@" + _LABEL + r"(\." + _LABEL + r")*\.[a-z]{2,}$")
# An address inside a sentence ("my email is jane@gmail.com thanks"),
# allowing a stray space either side of the @.
_EMBEDDED_RE = re.compile(r"[a-z0-9._%+'-]+ ?@ ?[a-z0-9-]+(?:\.[a-z0-9-]+)+")

# Frequent phone-keyboard misspellings of the big providers.
_DOMAIN_TYPOS = {
    "gmial.com": "gmail.com",
    "gmai.com": "gmail.com",
    "gmail.co": "gmail.com",
    "gmail.con": "gmail.com",
    "gamil.com": "gmail.com",
    "gnail.com": "gmail.com",
    "hotmial.com": "hotmail.com",
    "hotmail.co": "hotmail.com",
    "hotmal.com": "hotmail.com",
    "outlok.com": "outlook.com",
    "outlook.co": "outlook.com",
    "yahooo.com": "yahoo.com",
    "yaho.com": "yahoo.com",
    "yahoo.co": "yahoo.com",
    "icloud.co": "icloud.com",
    "iclod.com": "icloud.com",
    "bigpond.co": "bigpond.com",
}


@dataclass(frozen=True)
class EmailCheck:
    status: str            # "ok", "typo" or "invalid"
    email: str = ""        # cleaned address (status ok)
    suggestion: str = ""   # corrected address (status typo)


def check_email(raw: str | None) -> EmailCheck:
    if not raw:
        return EmailCheck("invalid")
    text = raw.strip().lower().replace("mailto:", "")
    found = _EMBEDDED_RE.findall(text)
    bracketed = re.findall(r"<([^<>]+)>", text)
    if len(bracketed) == 1:
        # "Maya Khan <maya@example.com>", as a mail client copies it
        email = bracketed[0].replace(" ", "")
    elif len(found) == 1 and len(text.split()) > 2:
        # A sentence around one address: keep just the address, not the words.
        email = found[0].replace(" ", "")
    else:
        email = text.replace(" ", "")
    email = email.strip(".,;:!<>()[]\"'")  # "<maya@example.com>" pasted from a mail client
    if not _EMAIL_RE.match(email) or ".." in email:
        return EmailCheck("invalid")
    local, domain = email.rsplit("@", 1)
    fixed = _DOMAIN_TYPOS.get(domain)
    if fixed:
        return EmailCheck("typo", suggestion=f"{local}@{fixed}")
    return EmailCheck("ok", email=email)
