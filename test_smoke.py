"""Minimal self-checks for Inferway-Auto-Gen."""
from __future__ import annotations

import tempfile
from pathlib import Path

from inferway import _extract_api_key, save_result
from mail_provider import get_email
from solver import build_turnstile_payload, parse_proxy


def run_checks() -> None:
    payload = build_turnstile_payload("https://inferway.ai/sign-up", sitekey="0x4AAA", timeout=99999)
    assert payload == {"url": "https://inferway.ai/sign-up", "timeout": 13000, "sitekey": "0x4AAA"}

    pw_p, xez_p = parse_proxy("http://u1:p1@127.0.0.1:8080")
    assert pw_p == {"server": "http://127.0.0.1:8080", "username": "u1", "password": "p1"}
    assert xez_p == {"host": "127.0.0.1", "port": 8080, "username": "u1", "password": "p1"}
    pw_p2, xez_p2 = parse_proxy("1.2.3.4:3128:user:pass")
    assert pw_p2["server"] == "http://1.2.3.4:3128" and xez_p2["port"] == 3128

    try:
        build_turnstile_payload("not-a-url")
        raise AssertionError("Expected ValueError for invalid URL")
    except ValueError:
        pass

    assert get_email("demo+1@outlook.com") == "demo+1@outlook.com"
    assert _extract_api_key({"key": "inferway_live_abc123"}) == "inferway_live_abc123"
    assert _extract_api_key({"other": "x"}) is None

    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp)
        save_result({"email": "demo@outlook.com", "api_key": "inferway_live_test"}, out_dir=out_dir)
        assert (out_dir / "accounts.json").exists()
        assert "inferway_live_test" in (out_dir / "api_keys.txt").read_text(encoding="utf-8")

    print("All smoke checks passed.")


if __name__ == "__main__":
    run_checks()
