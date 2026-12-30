"""CLI entry point for Inferway-Auto-Gen."""
from __future__ import annotations

import argparse
from contextlib import contextmanager

from inferway import save_result, signup_inferway
from mail_provider import get_email, wait_for_otp


@contextmanager
def open_browser(headless: bool = False):
    try:
        from camoufox.sync_api import Camoufox

        with Camoufox(headless=headless) as browser:
            page = browser.new_page()
            yield page
            return
    except ImportError:
        pass

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless)
        page = browser.new_page()
        try:
            yield page
        finally:
            browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Inferway.ai auto-signup (xez.my.id Turnstile solver)")
    parser.add_argument("--email", help="Email address (Outlook recommended)")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless mode")
    args = parser.parse_args()

    email = get_email(args.email)
    with open_browser(headless=args.headless) as page:
        result = signup_inferway(page, email=email, otp_getter=wait_for_otp)

    save_result(result)
    print(f"[done] status={result.get('status')} api_key={result.get('api_key')}")


if __name__ == "__main__":
    main()
