"""Minimal Inferway.ai account & API key generator using xez.my.id Turnstile solver."""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from solver import inject_turnstile_token, solve_turnstile

SIGNUP_URL = "https://inferway.ai/sign-up"
SIGNUP_API = "/v1/client/sign_ups"
TURNSTILE_SITEKEY = "0x4AAAAAAAWXJGBD7bONzLBd"


def _extract_api_key(payload: dict) -> str | None:
    if not isinstance(payload, dict):
        return None
    for key in ("key", "secret", "token", "api_key", "apiKey", "plaintext", "raw_key"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _dismiss_cookies(page) -> None:
    for label in ("Accept", "Essential only"):
        try:
            page.click(f"button:has-text('{label}')", timeout=1500)
            return
        except Exception:
            continue


def _solve_and_inject_turnstile(page, proxy: dict | None = None) -> bool:
    """Solve Turnstile via xez.my.id only when a widget/challenge is actually mounted."""
    try:
        has_widget = page.evaluate(
            """() => Boolean(
                document.querySelector('iframe[src*="challenges.cloudflare.com"], input[name="cf-turnstile-response"]')
                || location.href.includes('protect-check')
            )"""
        )
        if not has_widget:
            return False
        token = solve_turnstile(page.url or SIGNUP_URL, proxy=proxy)
        return inject_turnstile_token(page, token)
    except Exception as exc:
        print(f"[!] xez.my.id solver warning: {exc}", flush=True)
        return False


def _click_turnstile_if_present(page) -> bool:
    try:
        box = page.evaluate("""() => {
            const ifr = document.querySelector('iframe[src*="challenges.cloudflare.com"]');
            if (ifr) {
                const r = ifr.getBoundingClientRect();
                if (r.width > 20 && r.height > 20) return { x: r.x, y: r.y };
            }
            const el = document.querySelector('#clerk-captcha, #clerk-protect-check');
            if (!el) return null;
            const w = el.querySelector('div');
            if (w && w.style.maxHeight === '0px') {
                el.style.position = 'relative';
                el.style.width = '300px';
                el.style.height = '70px';
                w.style.maxHeight = 'none';
                w.style.overflow = 'visible';
            }
            const r = el.getBoundingClientRect();
            return r.width > 0 ? { x: r.x, y: r.y } : null;
        }""")
        if box:
            page.mouse.click(box["x"] + 28, box["y"] + 32)
            return True
    except Exception:
        pass
    return False


def _submit_email(page, email: str, proxy: dict | None = None) -> dict:
    page.wait_for_selector("#emailAddress-field", state="visible", timeout=30_000)
    _dismiss_cookies(page)
    page.fill("#emailAddress-field", email)
    page.check("#legalAccepted-field")

    cap: dict = {}

    def _on_su(r):
        if SIGNUP_API in r.url and r.request.method in ("POST", "PATCH") and "resp" not in cap:
            cap["resp"] = r

    page.on("response", _on_su)
    try:
        page.click("button:has-text('Continue')")
        for tick in range(44):
            if "resp" in cap:
                break
            if tick in (4, 10, 18, 28):
                _click_turnstile_if_present(page)
            page.wait_for_timeout(500)

        if "resp" not in cap:
            return {"_error_code": "timeout", "_error_message": "Timed out waiting for sign_ups"}

        resp_obj = cap["resp"]
        payload = resp_obj.json() if resp_obj.status < 500 else {}
        if not isinstance(payload, dict):
            payload = {}
        errs = payload.get("errors")
        if resp_obj.status >= 400 or (isinstance(errs, list) and errs and not payload.get("response")):
            err0 = errs[0] if isinstance(errs, list) and errs else {}
            return {
                "_error_code": err0.get("code") or f"http_{resp_obj.status}",
                "_error_message": err0.get("message") or f"HTTP {resp_obj.status}",
            }
        return payload.get("response") or {}
    finally:
        try:
            page.remove_listener("response", _on_su)
        except Exception:
            pass


def _collect_console_details(page) -> dict:
    captured_keys: list[dict] = []

    def on_res(res):
        try:
            if res.request.method == "POST" and "/v1/keys" in res.url and res.status in (200, 201):
                body = res.json()
                if isinstance(body, dict) and (body.get("id") or _extract_api_key(body)):
                    captured_keys.append(body)
        except Exception:
            pass

    page.on("response", on_res)
    try:
        try:
            page.wait_for_url("**/console**", timeout=15_000)
        except Exception:
            if "/console" not in page.url:
                page.goto("https://inferway.ai/console", wait_until="domcontentloaded", timeout=30_000)

        for _ in range(20):
            if captured_keys:
                break
            page.wait_for_timeout(300)

        cookies = [c for c in page.context.cookies() if "inferway.ai" in (c.get("domain") or "")]
        jwt = next((c.get("value") for c in cookies if c.get("name") == "__session" and c.get("value")), None)

        if not captured_keys or not _extract_api_key(captured_keys[-1]):
            created = page.evaluate(
                """async (jwt) => {
                    const headers = { 'Content-Type': 'application/json' };
                    if (jwt) headers['Authorization'] = `Bearer ${jwt}`;
                    const res = await fetch('https://api.inferway.ai/v1/keys', {
                        method: 'POST',
                        headers,
                        credentials: 'include',
                        body: JSON.stringify({ name: 'Default key' }),
                    });
                    return res.ok ? await res.json() : null;
                }""",
                jwt,
            )
            if isinstance(created, dict):
                captured_keys.append(created)

        key_obj = captured_keys[-1] if captured_keys else {}
        api_key = _extract_api_key(key_obj)
        if not api_key:
            api_key = page.evaluate(
                """() => {
                    const m = (document.body?.innerText || '').match(/inferway_live_[A-Za-z0-9_\\-]{12,}/);
                    return m ? m[0] : null;
                }"""
            )
        return {"api_key": api_key, "key_id": key_obj.get("id"), "jwt_token": jwt}
    finally:
        try:
            page.remove_listener("response", on_res)
        except Exception:
            pass


def signup_inferway(
    page,
    email: str,
    otp_getter: Callable[[str], str],
    proxy: dict | None = None,
    retries: int = 2,
) -> dict:
    """Run Inferway sign-up and return account/API key details."""
    out: dict = {
        "email": email,
        "status": "unknown",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    page.goto(SIGNUP_URL, wait_until="domcontentloaded", timeout=45_000)

    data: dict = {}
    for attempt in range(1, retries + 1):
        data = _submit_email(page, email, proxy=proxy)
        if data.get("_error_code"):
            out["status"] = "failed"
            out["error_code"] = data["_error_code"]
            out["error"] = data.get("_error_message")
            return out

        missing = data.get("missing_fields") or []
        if "protect_check" not in missing:
            break

        _solve_and_inject_turnstile(page, proxy=proxy)
        for _ in range(24):
            page.wait_for_timeout(500)
            if "verify-email-address" in page.url:
                break
        else:
            if attempt < retries:
                page.goto(SIGNUP_URL, wait_until="domcontentloaded", timeout=45_000)
                continue
            out["status"] = "protect_blocked"
            return out
        break

    otp_selector = "input[autocomplete='one-time-code'], input[name*='code'], input[inputmode='numeric']"
    field = page.wait_for_selector(otp_selector, state="visible", timeout=20_000)
    code = otp_getter(email)

    try:
        with page.expect_response(
            lambda r: "attempt_verification" in r.url and r.request.method == "POST",
            timeout=25_000,
        ) as info:
            field.click()
            page.keyboard.type(code, delay=40)
            page.wait_for_timeout(1200)
            if "verify-email-address" in page.url:
                for label in ("Verify", "Continue", "Submit"):
                    try:
                        page.click(f"button:has-text('{label}')", timeout=1000)
                        break
                    except Exception:
                        continue
        payload = info.value.json() or {}
    except Exception as exc:
        out["status"] = "otp_failed"
        out["error"] = str(exc)
        return out

    errs = payload.get("errors")
    verified = payload.get("response") or {}
    if isinstance(errs, list) and errs and verified.get("status") != "complete":
        out["status"] = "otp_failed"
        out["error"] = errs[0].get("message") or errs[0].get("code") or "OTP verification failed"
        return out
    if verified.get("status") != "complete":
        pw = page.query_selector("input[type='password']")
        if pw and pw.is_visible():
            password = secrets.token_urlsafe(12)
            out["password"] = password
            pw.fill(password)
            page.click("button:has-text('Continue')")
            page.wait_for_timeout(2000)

    details = _collect_console_details(page)
    out.update(details)
    out["status"] = "verified" if details.get("api_key") or "/console" in page.url else "incomplete"
    return out


def save_result(result: dict, out_dir: Path = Path("output")) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "accounts.json"
    records = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else []
    records.append(result)
    json_path.write_text(json.dumps(records, indent=2), encoding="utf-8")

    if result.get("api_key"):
        keys_path = out_dir / "api_keys.txt"
        with keys_path.open("a", encoding="utf-8") as f:
            f.write(f"{result['email']} | {result['api_key']}\n")
