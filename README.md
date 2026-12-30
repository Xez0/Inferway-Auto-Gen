# Inferway-Auto-Gen

Minimal open-source script to automate Inferway.ai account creation and API key extraction using:
- **Turnstile Solver**: [`https://xez.my.id/`](https://xez.my.id/docs) (`POST https://api.xez.my.id/api/cf/turnstile`)
- **Bring-Your-Own Email / OTP**: `mail_provider.py` is intentionally empty so you can plug in your own inbox/API or enter emails interactively.

> **Recommendation:** Use **Outlook** (`@outlook.com`, `@hotmail.com`, or `yourname+alias@outlook.com`). Inferway's Clerk auth blocks recycled Gmail dot-trick addresses and most public disposable domains.

## Setup

```bash
pip install -r requirements.txt
# If using Chromium fallback instead of Camoufox:
playwright install chromium
```

## Usage

Interactive (prompts for email & OTP):

```bash
python main.py
```

With an explicit Outlook email (and optional proxy):

```bash
python main.py --email yourname+test01@outlook.com --proxy http://user:pass@host:port
```

Generated accounts and keys are saved locally to `output/accounts.json` and `output/api_keys.txt` (both gitignored).

## Customizing Temp-Mail

Edit `mail_provider.py` and implement `get_email()` and `wait_for_otp(email)` to connect your own Outlook IMAP/Graph client or private mail API.

## Verification

```bash
python test_smoke.py
```
