"""Cloudflare Turnstile solver client using https://api.xez.my.id."""
from __future__ import annotations

from urllib.parse import urlparse

import requests

TURNSTILE_ENDPOINT = "https://api.xez.my.id/api/cf/turnstile"


def parse_proxy(raw: str) -> tuple[dict, dict]:
    """Parse `http://user:pass@host:port` or `host:port[:user:pass]` into (playwright_proxy, xez_proxy)."""
    s = raw.strip()
    if "://" in s:
        u = urlparse(s)
        if not u.hostname or not u.port:
            raise ValueError(f"Invalid proxy URL: {raw!r}")
        pw = {"server": f"{u.scheme}://{u.hostname}:{u.port}"}
        xez: dict = {"host": u.hostname, "port": u.port}
        if u.username:
            pw["username"] = u.username
            xez["username"] = u.username
        if u.password is not None:
            pw["password"] = u.password
            xez["password"] = u.password
        return pw, xez

    parts = s.split(":")
    if len(parts) not in (2, 4) or not parts[1].isdigit():
        raise ValueError(f"Invalid proxy format: {raw!r}")
    host, port = parts[0], int(parts[1])
    pw = {"server": f"http://{host}:{port}"}
    xez = {"host": host, "port": port}
    if len(parts) == 4:
        pw["username"], pw["password"] = parts[2], parts[3]
        xez["username"], xez["password"] = parts[2], parts[3]
    return pw, xez


def build_turnstile_payload(
    url: str,
    sitekey: str | None = None,
    timeout: int = 10000,
    proxy: dict | None = None,
) -> dict:
    if not url or not url.startswith(("http://", "https://")):
        raise ValueError(f"Invalid target URL: {url!r}")
    payload: dict = {"url": url, "timeout": max(5000, min(int(timeout), 13000))}
    if sitekey:
        payload["sitekey"] = sitekey
    if proxy:
        payload["proxy"] = proxy
    return payload


def solve_turnstile(
    url: str,
    sitekey: str | None = None,
    timeout: int = 10000,
    proxy: dict | None = None,
) -> str:
    """Solve Cloudflare Turnstile via xez.my.id and return the cf-turnstile-response token."""
    payload = build_turnstile_payload(url=url, sitekey=sitekey, timeout=timeout, proxy=proxy)
    resp = requests.post(TURNSTILE_ENDPOINT, json=payload, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    token = data.get("token")
    if data.get("status") != "success" or not token:
        raise RuntimeError(f"xez.my.id turnstile solver failed: {data}")
    return str(token)


def inject_turnstile_token(page, token: str) -> bool:
    """Inject a solved cf-turnstile-response token into the active page."""
    return bool(
        page.evaluate(
            """(token) => {
                let injected = false;
                for (const sel of ['input[name="cf-turnstile-response"]', 'textarea[name="cf-turnstile-response"]']) {
                    document.querySelectorAll(sel).forEach((el) => {
                        el.value = token;
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                        el.dispatchEvent(new Event('change', { bubbles: true }));
                        injected = true;
                    });
                }
                document.querySelectorAll('[data-sitekey][data-callback], .cf-turnstile[data-callback]').forEach((el) => {
                    const cb = el.getAttribute('data-callback');
                    if (cb && typeof window[cb] === 'function') {
                        window[cb](token);
                        injected = true;
                    }
                });
                return injected;
            }""",
            token,
        )
    )
