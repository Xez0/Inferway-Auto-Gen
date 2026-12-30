<div align="center">

# Inferway-Auto-Gen

**Minimal, clean Inferway.ai account & API key generator powered by [`xez.my.id`](https://xez.my.id/docs) Turnstile solver and Camoufox.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](https://img.shields.io/badge/Browser-Camoufox%20%2F%20Playwright-2EAD33?logo=playwright&logoColor=white)](https://playwright.dev/)
[![Turnstile Solver](https://img.shields.io/badge/Turnstile%20Solver-xez.my.id-0EA5E9)](https://xez.my.id/docs)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](#license)

</div>

---

## Overview

`Inferway-Auto-Gen` automates the Inferway.ai sign-up flow (`https://inferway.ai/sign-up`), solves Cloudflare Turnstile challenges via `https://api.xez.my.id/api/cf/turnstile` when mounted, submits the 6-digit verification code, and extracts your generated `api_key`, `key_id`, and `jwt_token` from `/console`.

> **Email Recommendation:** Bring your own inbox! `mail_provider.py` is intentionally empty/interactive. **Outlook** (`@outlook.com`, `@hotmail.com`, or `yourname+alias@outlook.com`) is strongly recommended because Inferway's Clerk auth blocks recycled Gmail dot-trick addresses and most public disposable mail domains.

---

## Features

- **Cloudflare Turnstile Solver (`xez.my.id`):** Uses `POST https://api.xez.my.id/api/cf/turnstile` on demand only when a Turnstile widget or `/protect-check` is mounted, with automatic DOM click fallback.
- **Bring-Your-Own Email / OTP:** Clean hook in `mail_provider.py` (`get_email` & `wait_for_otp`) — works interactively out of the box or can be wired to your own IMAP / Graph / private mail API.
- **Proxy + GeoIP Sync:** Supports `--proxy` (`http://user:pass@host:port` or `host:port[:user:pass]`) and automatically resolves the exit IP for Camoufox `geoip` so timezone and locale match the proxy IP.
- **Stealth Browser Fallback:** Uses `Camoufox` by default and falls back cleanly to Playwright Chromium if Camoufox is not installed.
- **Clean Local Output:** Verified accounts and keys are saved locally to `output/accounts.json` and `output/api_keys.txt` (both gitignored).

---

## Project Structure

| File | Purpose |
| :--- | :--- |
| `main.py` | CLI entry point, browser launcher (`Camoufox` / Playwright), and `--proxy` wiring |
| `inferway.py` | Clerk sign-up flow, OTP verification, `/console` API key & JWT extraction |
| `solver.py` | `xez.my.id` Turnstile API client, token injector, and `parse_proxy` helper |
| `mail_provider.py` | Empty/interactive email & OTP hook (plug in your own Outlook/mail provider) |
| `test_smoke.py` | Lightweight assert-based self-checks for payload, proxy parser, and output writer |
| `requirements.txt` | Python dependencies (`requests`, `playwright`, `camoufox`) |

---

## Installation

```bash
git clone https://github.com/Xez0/Inferway-Auto-Gen.git
cd Inferway-Auto-Gen
pip install -r requirements.txt
```

If you plan to use the Playwright Chromium fallback instead of Camoufox:

```bash
playwright install chromium
```

---

## Usage

### Interactive Mode
Prompts you for your email and the 6-digit OTP code:

```bash
python main.py
```

### With Outlook Email & Proxy
```bash
python main.py --email yourname+01@outlook.com --proxy http://user:pass@host:port
```

Proxy also supports `host:port:user:pass` format:

```bash
python main.py --email yourname+01@outlook.com --proxy 127.0.0.1:8080:user:pass
```

### CLI Options

| Flag | Description |
| :--- | :--- |
| `--email` | Email address to register (Outlook recommended) |
| `--proxy` | HTTP proxy in `http://user:pass@host:port` or `host:port[:user:pass]` format |
| `--headless` | Run browser in headless mode |

---

## Customizing Temp-Mail (`mail_provider.py`)

Edit `mail_provider.py` and replace `get_email()` and `wait_for_otp(email)` with your own mailbox automation (e.g., Outlook IMAP/Microsoft Graph or a private mail API):

```python
def get_email(provided_email: str | None = None) -> str:
    return provided_email or generate_outlook_alias()

def wait_for_otp(email: str) -> str:
    return poll_your_inbox_for_6_digit_code(email)
```

---

## Output

Verified runs are appended locally to `output/` (ignored by `.gitignore`):

- `output/api_keys.txt` — `email | inferway_live_...`
- `output/accounts.json` — full JSON records with `email`, `status`, `created_at`, `api_key`, `key_id`, and `jwt_token`

---

## Verification

Run the built-in smoke checks:

```bash
python test_smoke.py
```

---

## Disclaimer

This project is provided for educational and automation testing purposes only. Follow Inferway.ai's Terms of Service and only use accounts/inboxes you own or are authorized to test.

## License

MIT
