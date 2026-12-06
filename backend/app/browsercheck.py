"""One Chromium launch at startup, then a cached yes/no for /api/health."""

from __future__ import annotations

import threading

from .audit_routes import chromium_args

_ready: bool | None = None
_version = "missing"
_lock = threading.Lock()


def playwright_status() -> tuple[bool, str]:
    global _ready, _version
    if _ready is not None:
        return _ready, _version
    with _lock:
        if _ready is not None:
            return _ready, _version
        outcome: dict[str, object] = {}

        def launch() -> None:
            try:
                import playwright
                from playwright.sync_api import sync_playwright

                outcome["version"] = playwright.__version__
                with sync_playwright() as manager:
                    browser = manager.chromium.launch(args=chromium_args())
                    page = browser.new_page()
                    try:
                        page.goto("about:blank")
                    finally:
                        page.close()
                        browser.close()
                outcome["ok"] = True
            except Exception:
                outcome["ok"] = False

        thread = threading.Thread(target=launch)
        thread.start()
        thread.join(40)
        _ready = bool(outcome.get("ok")) and not thread.is_alive()
        _version = str(outcome.get("version") or "missing")
        print(f"playwright {_version} chromium {'launched' if _ready else 'did not launch'}", flush=True)
        return _ready, _version
