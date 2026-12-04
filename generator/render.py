"""Render frozen HTML files to viewport PNGs and refuse pages that fail the gate."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from generator.audit import PROBE_JS, CheckResult, assess
from generator.difficulty import SEVERITY
from generator.pages import render_html
from generator.spec import Spec
from generator.visible import _overflow

# A fixed-width clip wider than this starts to widen the page.
MAX_BOX = {
    "desktop": {"pricing": 240, "dashboard": 420, "login": 280, "settings": 320},
    "mobile": {"pricing": 220, "dashboard": 150, "login": 220, "settings": 120},
}


@dataclass
class RenderResult:
    spec: Spec
    check: CheckResult
    png_bytes: int


def _check_png(path: Path, width: int, height: int) -> None:
    image = Image.open(path).convert("RGB")
    if image.size != (width, height):
        raise RuntimeError(f"{path.name} is {image.size[0]}x{image.size[1]}, expected {width}x{height}")
    std = float(np.asarray(image).std())
    if std < 5:
        raise RuntimeError(f"{path.name} looks blank (std {std:.2f})")


def _tune_overflow(page, spec: Spec, html_path: Path) -> None:
    """Set the clip width from the measured text width so the overflow lands in band.

    The box width is generator intent. The reference answer is measured later.
    """
    if spec.flaw_type != "text_overflow":
        return
    scroll = page.evaluate(
        """() => {
          const el = document.getElementById('flaw-target');
          if (!el) return 0;
          const previous = el.style.width;
          el.style.width = 'max-content';
          const width = el.scrollWidth;
          el.style.width = previous;
          return width;
        }"""
    )
    target = int(spec.injection["overflow_px"])
    box = max(40, int(round(scroll - target)))
    box = min(box, MAX_BOX[spec.viewport][spec.template])
    if abs(box - int(spec.injection["box_width_px"])) <= 1:
        return
    spec.injection["box_width_px"] = box
    html_path.write_text(render_html(spec), encoding="utf-8")
    page.goto(html_path.resolve().as_uri(), wait_until="load")
    page.evaluate("async () => { await document.fonts.ready; return true; }")


def _reload(page, spec: Spec, html_path: Path):
    html_path.write_text(render_html(spec), encoding="utf-8")
    page.goto(html_path.resolve().as_uri(), wait_until="load")
    page.evaluate("async () => { await document.fonts.ready; return true; }")


def _right_edge_cut(page, png_path: Path) -> bool:
    """True when the clip box paints a glyph in its last four columns."""
    box = page.evaluate(
        """() => {
          const el = document.getElementById('flaw-target');
          const rect = el.getBoundingClientRect();
          const match = getComputedStyle(el).backgroundColor.match(/[\\d.]+/g);
          return {
            x: rect.x, y: rect.y, width: rect.width, height: rect.height,
            r: Math.round(+match[0]), g: Math.round(+match[1]), b: Math.round(+match[2])
          };
        }"""
    )
    pixels = np.asarray(Image.open(png_path).convert("RGB"))
    errors = _overflow(
        pixels,
        {"rect": box, "bg": [box["r"], box["g"], box["b"]]},
    )
    return not any("right edge" in error for error in errors)


def _nudge_clip(page, spec: Spec, html_path: Path, png_path: Path, payload: dict, check: CheckResult):
    """Slide a clip left until a glyph is cut, without leaving the difficulty band."""
    if spec.flaw_type != "text_overflow" or not check.ok:
        return payload, check
    ceiling = SEVERITY[spec.difficulty]["overflow_max"]
    for _ in range(8):
        page.screenshot(path=str(png_path), type="png", full_page=False, animations="disabled")
        if _right_edge_cut(page, png_path):
            return payload, check
        node = next(item for item in payload["measured"] if item["id"] == "flaw-target")
        overflow = node["scrollW"] - node["clientW"]
        if overflow + 2 > ceiling:
            return payload, check
        spec.injection["box_width_px"] = int(spec.injection["box_width_px"]) - 2
        _reload(page, spec, html_path)
        payload = page.evaluate(PROBE_JS)
        check = assess(payload, spec.flaw_type, spec.injection)
        if not check.ok:
            return payload, check
    page.screenshot(path=str(png_path), type="png", full_page=False, animations="disabled")
    return payload, check


def render_all(specs: list[Spec], html_paths: dict[str, Path], png_paths: dict[str, Path]) -> list[RenderResult]:
    from playwright.sync_api import sync_playwright

    results: list[RenderResult] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": specs[0].width, "height": specs[0].height},
            device_scale_factor=1,
            color_scheme="light",
            reduced_motion="reduce",
        )
        page = context.new_page()
        page.set_default_timeout(15000)
        try:
            for spec in specs:
                page.set_viewport_size({"width": spec.width, "height": spec.height})
                page.goto(html_paths[spec.id].resolve().as_uri(), wait_until="load")
                page.evaluate("async () => { await document.fonts.ready; return true; }")
                _tune_overflow(page, spec, html_paths[spec.id])
                payload = page.evaluate(PROBE_JS)
                check = assess(payload, spec.flaw_type, spec.injection)
                png_path = png_paths[spec.id]
                page.screenshot(path=str(png_path), type="png", full_page=False, animations="disabled")
                payload, check = _nudge_clip(page, spec, html_paths[spec.id], png_path, payload, check)
                if check.ok:
                    try:
                        _check_png(png_path, spec.width, spec.height)
                    except RuntimeError as exc:
                        check = CheckResult(ok=False, errors=[str(exc)], summary=check.summary)
                if not check.ok:
                    debug = png_path.with_suffix(".debug.json")
                    debug.write_text(
                        json.dumps({"errors": check.errors, "payload": payload}, indent=2),
                        encoding="utf-8",
                    )
                results.append(RenderResult(spec=spec, check=check, png_bytes=png_path.stat().st_size))
        finally:
            context.close()
            browser.close()
    return results
