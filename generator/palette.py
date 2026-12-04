"""Seeded UI palettes whose non-flaw text clears 4.5:1 with room to spare."""

from __future__ import annotations

import random
from dataclasses import dataclass

from generator.contrast import contrast_ratio, foreground_for_ratio, mix, parse_hex, rgb_hex


@dataclass(frozen=True)
class Palette:
    bg: str
    surface: str
    text: str
    muted: str
    accent: str
    accent_text: str
    border: str
    mode: str


def hsl_to_rgb(hue: float, saturation: float, lightness: float) -> tuple[int, int, int]:
    hue = hue % 360
    saturation = min(1.0, max(0.0, saturation))
    lightness = min(1.0, max(0.0, lightness))
    chroma = (1 - abs(2 * lightness - 1)) * saturation
    sector = hue / 60
    second = chroma * (1 - abs(sector % 2 - 1))
    if sector < 1:
        red, green, blue = chroma, second, 0.0
    elif sector < 2:
        red, green, blue = second, chroma, 0.0
    elif sector < 3:
        red, green, blue = 0.0, chroma, second
    elif sector < 4:
        red, green, blue = 0.0, second, chroma
    elif sector < 5:
        red, green, blue = second, 0.0, chroma
    else:
        red, green, blue = chroma, 0.0, second
    match = lightness - chroma / 2

    def channel(value: float) -> int:
        return max(0, min(255, round((value + match) * 255)))

    return channel(red), channel(green), channel(blue)


def _search_lightness(hue: float, saturation: float, ok, prefer_high: bool) -> tuple[int, int, int] | None:
    best = None
    low = 0.0
    high = 1.0
    for _ in range(28):
        mid = (low + high) / 2
        color = hsl_to_rgb(hue, saturation, mid)
        if ok(color):
            best = color
            if prefer_high:
                low = mid
            else:
                high = mid
        elif prefer_high:
            high = mid
        else:
            low = mid
    return best


def _pick_accent(
    hue: float,
    shift: float,
    surface: tuple[int, int, int],
    bg: tuple[int, int, int],
) -> tuple[tuple[int, int, int], tuple[int, int, int]] | None:
    accent_hue = (hue + shift) % 360
    for saturation in (0.74, 0.6, 0.46):
        def ok_white(rgb: tuple[int, int, int], sat: float = saturation) -> bool:
            del sat
            return (
                contrast_ratio((255, 255, 255), rgb) >= 5.2
                and contrast_ratio(rgb, surface) >= 2.0
                and contrast_ratio(rgb, bg) >= 1.8
            )

        found = _search_lightness(accent_hue, saturation, ok_white, prefer_high=True)
        if found is not None:
            return found, (255, 255, 255)

        def ok_ink(rgb: tuple[int, int, int], sat: float = saturation) -> bool:
            del sat
            return (
                contrast_ratio((20, 20, 20), rgb) >= 5.2
                and contrast_ratio(rgb, surface) >= 2.0
                and contrast_ratio(rgb, bg) >= 1.8
            )

        found = _search_lightness(accent_hue, saturation, ok_ink, prefer_high=False)
        if found is not None:
            return found, (20, 20, 20)
    return None


def _pick_border(surface: tuple[int, int, int], text: tuple[int, int, int]) -> tuple[int, int, int]:
    best = text
    low = 0.0
    high = 1.0
    for _ in range(24):
        mid = (low + high) / 2
        color = mix(surface, text, mid)
        if contrast_ratio(color, surface) >= 1.6:
            best = color
            high = mid
        else:
            low = mid
    return best


def build_palette(rng: random.Random) -> Palette:
    mode = "dark" if rng.random() < 0.5 else "light"
    hue = rng.uniform(0, 360)
    if mode == "light":
        bg = hsl_to_rgb(hue, 0.16, 0.94)
        surface = hsl_to_rgb(hue, 0.10, 0.995)
        text = hsl_to_rgb(hue, 0.12, 0.16)
        if contrast_ratio(text, bg) < 7 or contrast_ratio(text, surface) < 7:
            text = hsl_to_rgb(hue, 0.08, 0.08)
    else:
        bg = hsl_to_rgb(hue, 0.14, 0.13)
        surface = hsl_to_rgb(hue, 0.10, 0.19)
        text = hsl_to_rgb(hue, 0.08, 0.96)
        if contrast_ratio(text, bg) < 7 or contrast_ratio(text, surface) < 7:
            text = hsl_to_rgb(hue, 0.04, 0.98)

    def muted_ok(rgb: tuple[int, int, int]) -> bool:
        return contrast_ratio(rgb, bg) >= 5.2 and contrast_ratio(rgb, surface) >= 5.2

    muted = _search_lightness(hue, 0.10, muted_ok, prefer_high=(mode == "light"))
    if muted is None:
        raise RuntimeError(f"no muted text for hue {hue:.1f} {mode}")

    accent = None
    shift = rng.uniform(28, 200)
    for extra in (0, 40, 90, 150):
        accent = _pick_accent(hue, shift + extra, surface, bg)
        if accent is not None:
            break
    if accent is None:
        raise RuntimeError(f"no accent for hue {hue:.1f} {mode}")
    accent_rgb, accent_text = accent
    border = _pick_border(surface, text)
    palette = Palette(
        bg=rgb_hex(bg),
        surface=rgb_hex(surface),
        text=rgb_hex(text),
        muted=rgb_hex(muted),
        accent=rgb_hex(accent_rgb),
        accent_text=rgb_hex(accent_text),
        border=rgb_hex(border),
        mode=mode,
    )
    assert_palette(palette)
    return palette


def assert_palette(palette: Palette) -> None:
    pairs = (
        ("text/bg", palette.text, palette.bg),
        ("text/surface", palette.text, palette.surface),
        ("muted/bg", palette.muted, palette.bg),
        ("muted/surface", palette.muted, palette.surface),
        ("accent", palette.accent_text, palette.accent),
    )
    for name, foreground, background in pairs:
        ratio = contrast_ratio(parse_hex(foreground), parse_hex(background))
        if ratio < 5.0:
            raise RuntimeError(f"{name} contrast {ratio:.2f} in {palette.mode}")
    if contrast_ratio(parse_hex(palette.border), parse_hex(palette.surface)) < 1.5:
        raise RuntimeError("border is too faint")
    if contrast_ratio(parse_hex(palette.accent), parse_hex(palette.surface)) < 2.0:
        raise RuntimeError("accent blends into the surface")
    colors = {palette.bg, palette.surface, palette.text, palette.muted, palette.accent}
    if len(colors) < 5:
        raise RuntimeError("palette collapsed to duplicate colors")


def fuzz_palettes(count: int = 200) -> None:
    for seed in range(count):
        palette = build_palette(random.Random(seed))
        _color, ratio = foreground_for_ratio(parse_hex(palette.text), parse_hex(palette.surface))
        if not 2.2 <= ratio <= 3.2:
            raise RuntimeError(f"seed {seed} flaw contrast {ratio}")
