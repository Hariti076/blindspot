"""Chromium launch helpers kept free of heavy FastAPI/audit imports."""

from __future__ import annotations

import os
from pathlib import Path


def in_container() -> bool:
    if os.environ.get("RENDER"):
        return True
    return Path("/.dockerenv").exists()


def chromium_args() -> list[str]:
    """Flags that keep headless Chromium alive on small Docker hosts (Render free)."""
    args = [
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--disable-extensions",
        "--disable-background-networking",
        "--disable-default-apps",
        "--disable-sync",
        "--disable-translate",
        "--hide-scrollbars",
        "--metrics-recording-only",
        "--mute-audio",
        "--no-first-run",
        "--safebrowsing-disable-auto-update",
        "--font-render-hinting=none",
    ]
    geteuid = getattr(os, "geteuid", None)
    as_root = geteuid is not None and geteuid() == 0
    if as_root or in_container():
        args.extend(["--no-sandbox", "--disable-setuid-sandbox"])
    # One process uses less RAM on 512 MB hosts; required for Render free.
    if in_container():
        args.append("--single-process")
    return args


def launch_chromium(playwright):  # noqa: ANN001
    return playwright.chromium.launch(
        headless=True,
        args=chromium_args(),
        handle_sighup=False,
        handle_sigint=False,
        handle_sigterm=False,
    )
