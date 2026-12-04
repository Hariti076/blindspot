"""WCAG 2.x relative luminance and contrast.

The generator uses this only to choose colors. Reference answers are measured
from the live DOM in a later stage, with this same formula checked by tests.
"""

from __future__ import annotations


def _channel(value: float) -> float:
    srgb = value / 255.0
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    red, green, blue = rgb
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast_ratio(foreground: tuple[int, int, int], background: tuple[int, int, int]) -> float:
    lighter = relative_luminance(foreground)
    darker = relative_luminance(background)
    if darker > lighter:
        lighter, darker = darker, lighter
    return (lighter + 0.05) / (darker + 0.05)


def rgb_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def parse_hex(value: str) -> tuple[int, int, int]:
    raw = value.removeprefix("#")
    if len(raw) != 6:
        raise ValueError(f"expected #rrggbb, got {value}")
    return (int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16))


def mix(start: tuple[int, int, int], end: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    mixed = []
    for left, right in zip(start, end):
        channel = round(left + (right - left) * amount)
        mixed.append(max(0, min(255, channel)))
    return (mixed[0], mixed[1], mixed[2])


def color_for_ratio(
    text: tuple[int, int, int],
    background: tuple[int, int, int],
    target: float,
    low: float,
    high: float,
) -> tuple[tuple[int, int, int], float]:
    """Pick an opaque mix of `text` toward `background` whose contrast is inside [low, high]."""
    best: tuple[float, tuple[int, int, int], float] | None = None
    for step in range(0, 1001):
        color = mix(text, background, step / 1000)
        ratio = contrast_ratio(color, background)
        if ratio < low or ratio > high:
            continue
        error = abs(ratio - target)
        if best is None or error < best[0]:
            best = (error, color, ratio)
    if best is None:
        raise RuntimeError(
            f"no foreground near {target}:1 in {low}-{high} against {rgb_hex(background)}"
        )
    return best[1], best[2]


def foreground_for_ratio(
    text: tuple[int, int, int],
    background: tuple[int, int, int],
    target: float = 2.6,
) -> tuple[tuple[int, int, int], float]:
    """Pick an opaque text color under 4.5:1 and near `target`."""
    return color_for_ratio(text, background, target, 2.2, 3.2)


def sanity() -> None:
    black_on_white = contrast_ratio((0, 0, 0), (255, 255, 255))
    if abs(black_on_white - 21) > 0.01:
        raise RuntimeError(f"black/white contrast {black_on_white}")
    # WCAG's published boundary: #767676 passes 4.5:1, #777777 does not.
    passing = contrast_ratio((0x76, 0x76, 0x76), (255, 255, 255))
    failing = contrast_ratio((0x77, 0x77, 0x77), (255, 255, 255))
    if not 4.5 < passing < 4.6:
        raise RuntimeError(f"#767676 contrast {passing}")
    if failing >= 4.5:
        raise RuntimeError(f"#777777 contrast {failing}")
