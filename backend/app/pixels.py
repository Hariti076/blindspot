from __future__ import annotations

from collections import Counter

from PIL import Image


def _luminance(rgb: tuple[int, int, int]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def dominant_pair(image: Image.Image) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    sample = image.convert("RGB").resize((32, 32))
    pixels = list(sample.getdata())
    ranked = sorted(pixels, key=_luminance)
    dark = ranked[: max(1, len(ranked) // 5)]
    light = ranked[-max(1, len(ranked) // 5) :]

    def average(group: list[tuple[int, int, int]]) -> tuple[int, int, int]:
        count = len(group)
        return (
            round(sum(pixel[0] for pixel in group) / count),
            round(sum(pixel[1] for pixel in group) / count),
            round(sum(pixel[2] for pixel in group) / count),
        )

    return average(dark), average(light)


def crop_box(image: Image.Image, box: dict) -> Image.Image | None:
    width, height = image.size
    left = max(0, int(box.get("x", 0) * width))
    top = max(0, int(box.get("y", 0) * height))
    right = min(width, int((box.get("x", 0) + box.get("w", 0)) * width))
    bottom = min(height, int((box.get("y", 0) + box.get("h", 0)) * height))
    if right - left < 2 or bottom - top < 2:
        return None
    return image.crop((left, top, right, bottom))


def pixel_variance(image: Image.Image) -> float:
    pixels = list(image.convert("L").resize((16, 16)).getdata())
    mean = sum(pixels) / len(pixels)
    return sum((pixel - mean) ** 2 for pixel in pixels) / len(pixels)


def verify_candidate(image: Image.Image, candidate: dict) -> dict | None:
    """Keep a vision candidate only when the pixels agree. Screenshot results stay estimates."""
    box = candidate.get("box") or {}
    crop = crop_box(image, box)
    if crop is None:
        return None
    kind = candidate.get("type")
    width, height = image.size
    if kind == "low_contrast":
        dark, light = dominant_pair(crop)
        from .detectors import contrast_ratio, is_large_text

        ratio = contrast_ratio(dark, light)
        minimum = 3.0 if candidate.get("large_text") or is_large_text(crop.height, 400) else 4.5
        if ratio >= minimum:
            return None
        kept = dict(candidate)
        kept["fg"] = list(dark)
        kept["bg"] = list(light)
        kept["ratio"] = round(ratio, 4)
        kept["measured"] = False
        return kept
    if kind == "small_tap_target":
        pixel_w = box.get("w", 0) * width
        pixel_h = box.get("h", 0) * height
        if pixel_w >= 44 and pixel_h >= 44:
            return None
        if pixel_variance(crop) < 4:
            return None
        kept = dict(candidate)
        kept["width_px"] = round(pixel_w, 1)
        kept["height_px"] = round(pixel_h, 1)
        kept["measured"] = False
        return kept
    if kind in {"text_overflow", "misalignment"}:
        if pixel_variance(crop) < 12:
            return None
        kept = dict(candidate)
        kept["measured"] = False
        return kept
    return None


def sniff_image(payload: bytes) -> str | None:
    if payload.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if payload.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if payload.startswith(b"RIFF") and payload[8:12] == b"WEBP":
        return "image/webp"
    return None


def quantize_preview(image: Image.Image) -> Counter:
    return Counter(image.resize((8, 8)).getdata())
