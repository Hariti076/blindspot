"""Probe Chromium once (with retries) and cache success for /api/health."""

from __future__ import annotations

import os
import threading
import time
import traceback
from pathlib import Path

from .browser import chromium_args, launch_chromium

_ready: bool | None = None
_version = "missing"
_error: str | None = None
_lock = threading.Lock()
_last_attempt = 0.0
_RETRY_SECONDS = 30.0


def last_error() -> str | None:
    return _error


def playwright_status() -> tuple[bool, str]:
    """Return (chromium_ready, playwright_version). Success is cached; failures retry."""
    global _ready, _version, _error, _last_attempt
    if _ready is True:
        return True, _version
    with _lock:
        if _ready is True:
            return True, _version
        now = time.monotonic()
        if _last_attempt and now - _last_attempt < _RETRY_SECONDS and _ready is False:
            return False, _version
        _last_attempt = now
        outcome: dict[str, object] = {}

        def launch() -> None:
            try:
                from importlib.metadata import PackageNotFoundError, version as pkg_version

                from playwright.sync_api import sync_playwright

                try:
                    installed = pkg_version("playwright")
                except PackageNotFoundError:
                    installed = "missing"
                outcome["version"] = installed
                browsers = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
                print(
                    f"playwright probe version={installed} "
                    f"browsers_path={browsers or '(default)'} args={chromium_args()}",
                    flush=True,
                )
                if browsers:
                    path = Path(browsers)
                    print(
                        f"playwright browsers_path exists={path.exists()} "
                        f"listing={list(path.iterdir())[:12] if path.exists() else []}",
                        flush=True,
                    )
                with sync_playwright() as manager:
                    executable = manager.chromium.executable_path
                    outcome["executable"] = executable
                    print(
                        f"playwright chromium executable={executable} "
                        f"exists={Path(executable).exists()}",
                        flush=True,
                    )
                    browser = launch_chromium(manager)
                    page = browser.new_page()
                    try:
                        page.goto("about:blank", timeout=15000)
                        page.set_content("<html><body>ok</body></html>", timeout=15000)
                    finally:
                        page.close()
                        browser.close()
                outcome["ok"] = True
                outcome["error"] = None
            except Exception as error:
                outcome["ok"] = False
                outcome["error"] = f"{type(error).__name__}: {error}"
                print("playwright chromium launch failed:", flush=True)
                traceback.print_exc()

        thread = threading.Thread(target=launch, name="playwright-probe", daemon=True)
        thread.start()
        thread.join(60)
        if thread.is_alive():
            _ready = False
            _error = "Chromium launch timed out after 60s (likely out of memory on this host)"
            _version = str(outcome.get("version") or _version)
            print(f"playwright {_version} chromium did not launch: {_error}", flush=True)
            return False, _version

        _version = str(outcome.get("version") or "missing")
        if outcome.get("ok"):
            _ready = True
            _error = None
            print(f"playwright {_version} chromium launched", flush=True)
            return True, _version

        _ready = False
        _error = str(outcome.get("error") or "Chromium did not launch")
        print(f"playwright {_version} chromium did not launch: {_error}", flush=True)
        return False, _version
