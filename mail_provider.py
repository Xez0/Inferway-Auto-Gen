"""User-supplied email & OTP hook (empty by default).

Replace `get_email()` and `wait_for_otp()` with your own temp-mail / IMAP / API
integration. Outlook (`@outlook.com`, `@hotmail.com`, or `+alias@outlook.com`)
is strongly recommended because Inferway/Clerk blocks recycled Gmail dot-tricks
and most public disposable mail domains.
"""
from __future__ import annotations

import re


def get_email(provided_email: str | None = None) -> str:
    """Return an email address for sign-up. Prompts interactively if none is provided."""
    if provided_email:
        email = provided_email.strip()
    else:
        print(
            "[mail] Temp-mail is intentionally empty. Bring your own inbox "
            "(Outlook recommended, e.g. yourname+123@outlook.com)."
        )
        email = input("Email address: ").strip()
    if "@" not in email or "." not in email.split("@", 1)[1]:
        raise ValueError(f"Invalid email address: {email!r}")
    return email


def wait_for_otp(email: str) -> str:
    """Return the 6-digit verification code sent to `email`, re-prompting on typos."""
    while True:
        raw = input(f"Enter 6-digit OTP sent to {email}: ").strip()
        match = re.search(r"\b(\d{6})\b", raw)
        if match:
            return match.group(1)
        print("[mail] Invalid OTP. Please enter a 6-digit code.")
