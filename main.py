"""CLI entry point for Inferway-Auto-Gen."""
from __future__ import annotations

import argparse
from contextlib import contextmanager

from inferway import save_result, signup_inferway
from mail_provider import get_email, wait_for_otp
from solver import parse_proxy


@contextmanager
def open_browser(headless: bool = False, proxy: dict | None = None, raw_proxy: str | None = None):
    try:
        from camoufox.sync_api import Camoufox

        geoip: str | bool = False
        if proxy and raw_proxy:
            try:
                import requests

                geoip = requests.get(
                    "https://api.ipify.org",
                    proxies={"http": raw_proxy, "https": raw_proxy},
                    timeout=8,
                ).text.strip()
            except Exception:
                geoip = False
        elif proxy:
            geoip = True

        with Camoufox(headless=headless, proxy=proxy, geoip=geoip) as browser:
            page = browser.new_page()
            yield page
            return
    except ImportError:
        pass

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless, proxy=proxy)
        page = browser.new_page()
        try:
            yield page
        finally:
            browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Inferway.ai auto-signup (xez.my.id Turnstile solver)")
    parser.add_argument("--email", help="Email address (Outlook recommended)")
    parser.add_argument("--proxy", help="Proxy URL (http://user:pass@host:port) or host:port[:user:pass]")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless mode")
    args = parser.parse_args()

    pw_proxy, xez_proxy = parse_proxy(args.proxy) if args.proxy else (None, None)
    email = get_email(args.email)
    with open_browser(headless=args.headless, proxy=pw_proxy, raw_proxy=args.proxy) as page:
        result = signup_inferway(page, email=email, otp_getter=wait_for_otp, proxy=xez_proxy)

    if result.get("status") == "verified":
        save_result(result)
    print(f"[done] status={result.get('status')} api_key={result.get('api_key')} error={result.get('error')}")


if __name__ == "__main__":
    main()
