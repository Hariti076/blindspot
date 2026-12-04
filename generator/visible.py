"""Pixel checks that the measured flaw is actually in the screenshot.

deviceScaleFactor is 1, so a DOM rectangle maps onto PNG pixels.
No model is involved.
"""

from __future__ import annotations

import math

import numpy as np

INK_DELTA = 40


def png_errors(pixels: np.ndarray, context: dict) -> list[str]:
    flaw = context.get("flaw_type")
    if flaw == "none":
        if float(pixels.std()) < 5:
            return ["png is blank"]
        return []
    if flaw == "low_contrast":
        return _low_contrast(pixels, context)
    if flaw == "misalignment":
        return _misalignment(pixels, context)
    if flaw == "small_tap_target":
        return _small_target(pixels, context)
    if flaw == "text_overflow":
        return _overflow(pixels, context)
    return [f"unknown flaw {flaw}"]


def _box(rect: dict, shape: tuple[int, ...]) -> tuple[int, int, int, int] | None:
    height, width = shape[:2]
    left = math.floor(rect["x"])
    top = math.floor(rect["y"])
    right = math.ceil(rect["x"] + rect["width"])
    bottom = math.ceil(rect["y"] + rect["height"])
    if left < 0 or top < 0 or right > width or bottom > height:
        return None
    if right - left < 2 or bottom - top < 2:
        return None
    return left, top, right, bottom


def _delta(crop: np.ndarray, color: list[int]) -> np.ndarray:
    base = np.array(color, dtype=np.int16)
    return np.abs(crop.astype(np.int16) - base).sum(axis=2)


def _low_contrast(pixels: np.ndarray, context: dict) -> list[str]:
    bounds = _box(context["rect"], pixels.shape)
    if bounds is None:
        return ["low-contrast text is outside the png"]
    left, top, right, bottom = bounds
    crop = pixels[top:bottom, left:right]
    delta = _delta(crop, context["bg"])
    ink = delta >= INK_DELTA
    count = int(ink.sum())
    area = int(crop.shape[0] * crop.shape[1])
    if count < 12:
        return [f"low-contrast text has only {count} painted pixels"]
    if count > area * 0.9:
        return ["low-contrast region is a solid fill"]
    return []


def _anchor_x(pixels: np.ndarray, rect: dict, parent_bg: list[int] | None) -> int | None:
    if parent_bg is None:
        return None
    bounds = _box(rect, pixels.shape)
    if bounds is None:
        return None
    left, top, right, bottom = bounds
    crop = pixels[top:bottom, left:right]
    columns = np.where((_delta(crop, parent_bg) >= INK_DELTA).any(axis=0))[0]
    if len(columns) == 0:
        return None
    return left + int(columns[0])


def _misalignment(pixels: np.ndarray, context: dict) -> list[str]:
    target = context["target"]
    parent_bg = target.get("parentBg")
    if parent_bg is None:
        return ["misaligned element has no parent background"]
    parent_color = [parent_bg["r"], parent_bg["g"], parent_bg["b"]]
    target_x = _anchor_x(pixels, target["rect"], parent_color)
    if target_x is None:
        return ["misaligned element is not painted"]
    insets = []
    for sibling in context["siblings"]:
        sibling_bg = sibling.get("parentBg") or parent_bg
        color = [sibling_bg["r"], sibling_bg["g"], sibling_bg["b"]]
        anchor = _anchor_x(pixels, sibling["rect"], color)
        if anchor is None:
            return ["an aligned sibling is not painted"]
        insets.append(anchor - sibling["parentRect"]["x"])
    visual = target_x - target["parentRect"]["x"]
    ordered = sorted(insets)
    mid = len(ordered) // 2
    median = ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2
    delta = visual - median
    if abs(delta) < 16:
        return [f"png offset is only {delta:.1f}px"]
    if abs(delta - context["offset_px"]) > 6:
        return [f"png offset {delta:.1f}px does not match the DOM offset {context['offset_px']}px"]
    return []


def _small_target(pixels: np.ndarray, context: dict) -> list[str]:
    if context.get("fill") is None:
        return ["small target has no fill color"]
    bounds = _box(context["rect"], pixels.shape)
    if bounds is None:
        return ["small target is outside the png"]
    left, top, right, bottom = bounds
    crop = pixels[top:bottom, left:right]
    mask = _delta(crop, context["fill"]) <= 36
    ys, xs = np.where(mask)
    if len(xs) < 20:
        return ["small target fill is not painted"]
    painted_w = int(xs.max() - xs.min() + 1)
    painted_h = int(ys.max() - ys.min() + 1)
    if painted_w >= 44 or painted_h >= 44:
        return [f"painted target is {painted_w}x{painted_h}, not under 44px"]
    dom_w = context["rect"]["width"]
    dom_h = context["rect"]["height"]
    if abs(painted_w - dom_w) > 8 or abs(painted_h - dom_h) > 8:
        return [f"painted target {painted_w}x{painted_h} does not match the DOM box {dom_w:.0f}x{dom_h:.0f}"]
    return []


def _overflow(pixels: np.ndarray, context: dict) -> list[str]:
    bounds = _box(context["rect"], pixels.shape)
    if bounds is None:
        return ["clipped text is outside the png"]
    left, top, right, bottom = bounds
    crop = pixels[top:bottom, left:right]
    ink = _delta(crop, context["bg"]) >= INK_DELTA
    if int(ink[:, : max(4, crop.shape[1] // 3)].sum()) < 8:
        return ["clip box does not contain text"]
    if int(ink[:, -4:].sum()) < 2:
        return ["clip box does not cut a glyph at its right edge"]
    return []
