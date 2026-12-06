from __future__ import annotations

from dataclasses import asdict, dataclass, field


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


def _clamp(value: int) -> int:
    return max(0, min(255, value))


def _mix(start: tuple[int, int, int], end: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(_clamp(round(left + (right - left) * amount)) for left, right in zip(start, end))  # type: ignore[return-value]


def _rgb_hsl(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    red, green, blue = (channel / 255 for channel in rgb)
    high, low = max(red, green, blue), min(red, green, blue)
    light = (high + low) / 2
    if high == low:
        return 0.0, 0.0, light
    delta = high - low
    saturation = delta / (2 - high - low) if light > 0.5 else delta / (high + low)
    if high == red:
        hue = ((green - blue) / delta) % 6
    elif high == green:
        hue = (blue - red) / delta + 2
    else:
        hue = (red - green) / delta + 4
    return hue / 6, saturation, light


def _hue_to_rgb(p: float, q: float, t: float) -> float:
    if t < 0:
        t += 1
    if t > 1:
        t -= 1
    if t < 1 / 6:
        return p + (q - p) * 6 * t
    if t < 1 / 2:
        return q
    if t < 2 / 3:
        return p + (q - p) * (2 / 3 - t) * 6
    return p


def _hsl_rgb(hue: float, saturation: float, light: float) -> tuple[int, int, int]:
    if saturation == 0:
        value = round(light * 255)
        return value, value, value
    q = light * (1 + saturation) if light < 0.5 else light + saturation - light * saturation
    p = 2 * light - q
    red = _hue_to_rgb(p, q, hue + 1 / 3)
    green = _hue_to_rgb(p, q, hue)
    blue = _hue_to_rgb(p, q, hue - 1 / 3)
    return round(red * 255), round(green * 255), round(blue * 255)


def closest_passing_color(
    foreground: tuple[int, int, int],
    background: tuple[int, int, int],
    minimum: float = 4.5,
) -> tuple[tuple[int, int, int], float]:
    """Nearest color that keeps the original hue and clears `minimum`."""
    current = contrast_ratio(foreground, background)
    if current >= minimum:
        return foreground, current
    hue, saturation, light = _rgb_hsl(foreground)
    best: tuple[float, tuple[int, int, int], float] | None = None
    for step in range(0, 101):
        for candidate_light in {max(0.0, light - step / 100), min(1.0, light + step / 100)}:
            color = _hsl_rgb(hue, saturation, candidate_light)
            ratio = contrast_ratio(color, background)
            if ratio < minimum:
                continue
            distance = sum((left - right) ** 2 for left, right in zip(color, foreground))
            if best is None or distance < best[0]:
                best = (float(distance), color, ratio)
    if best is None:
        black = contrast_ratio((0, 0, 0), background)
        white = contrast_ratio((255, 255, 255), background)
        if black >= white:
            return (0, 0, 0), black
        return (255, 255, 255), white
    return best[1], best[2]


def hex_color(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def is_large_text(font_size: float, font_weight: float) -> bool:
    return font_size >= 24 or (font_size >= 18.66 and font_weight >= 700)


@dataclass
class Fix:
    id: str
    title: str
    detail: str
    css: str
    tailwind: str

    def dump(self) -> dict:
        return asdict(self)


@dataclass
class Issue:
    id: str
    type: str
    severity: str
    summary: str
    detail: str
    box: dict | None = None
    confidence: float = 1
    measured: bool = True
    fixes: list[Fix] = field(default_factory=list)
    extra: dict = field(default_factory=dict)

    def dump(self) -> dict:
        payload = asdict(self)
        payload["fixes"] = [item.dump() if isinstance(item, Fix) else item for item in self.fixes]
        return payload


WEIGHTS = {
    "low_contrast": 18,
    "small_tap_target": 16,
    "text_overflow": 16,
    "misalignment": 14,
    "missing_alt": 12,
    "missing_label": 12,
}

TAP_MIN = 44
ALIGN_MIN = 20
HORIZONTAL_SLACK = 2
VERTICAL_SLACK = 6


def accessibility_score(issues: list[Issue]) -> int:
    penalty = sum(WEIGHTS.get(issue.type, 10) for issue in issues)
    return max(0, 100 - penalty)


def _contrast_fixes(fg: tuple[int, int, int], bg: tuple[int, int, int], minimum: float) -> list[Fix]:
    nearest, ratio = closest_passing_color(fg, bg, max(minimum, 4.5))
    stronger, strong_ratio = closest_passing_color(fg, bg, 7)
    return [
        Fix(
            "nearest",
            "Closest passing color",
            f"Keep the hue and move to {hex_color(nearest)}, about {ratio:.1f}:1.",
            f"color: {hex_color(nearest)};",
            f"text-[{hex_color(nearest)}]",
        ),
        Fix(
            "aaa",
            "Stronger 7:1 color",
            f"{hex_color(stronger)} reaches about {strong_ratio:.1f}:1 on the same background.",
            f"color: {hex_color(stronger)};",
            f"text-[{hex_color(stronger)}]",
        ),
        Fix(
            "background",
            "Leave the text, change the background",
            "If the wording color is a brand color, shift the surface behind it instead.",
            f"background-color: {hex_color((255, 255, 255) if relative_luminance(fg) < 0.4 else (10, 7, 20))};",
            "bg-white",
        ),
    ]


def _tap_fixes(width: float, height: float) -> list[Fix]:
    pad_x = max(0, round((TAP_MIN - width) / 2))
    pad_y = max(0, round((TAP_MIN - height) / 2))
    return [
        Fix("min", "Set a 44px minimum", "Both axes need 44px.", "min-width: 44px; min-height: 44px;", "min-w-11 min-h-11"),
        Fix("pad", "Add padding", f"About {pad_y}px vertical and {pad_x}px horizontal padding reaches 44px.", f"padding: {pad_y}px {pad_x}px;", f"py-[{pad_y}px] px-[{pad_x}px]"),
        Fix("hit", "Grow the hit area", "Keep the visual size and expand the clickable box.", "inline-size: 44px; block-size: 44px;", "w-11 h-11"),
    ]


def _overflow_fixes(overflow_px: float) -> list[Fix]:
    extra = max(8, round(overflow_px))
    return [
        Fix("wrap", "Let the text wrap", "Break long words instead of clipping them.", "overflow-wrap: anywhere; white-space: normal;", "break-all whitespace-normal"),
        Fix("ellipsis", "Truncate with an ellipsis", "Show the start of the text and mark the rest.", "overflow: hidden; text-overflow: ellipsis; white-space: nowrap;", "overflow-hidden text-ellipsis whitespace-nowrap"),
        Fix("widen", "Widen the box", f"The line needs about {extra}px more room.", f"inline-size: calc(100% + {extra}px);", f"w-[calc(100%+{extra}px)]"),
    ]


def _align_fixes(offset: float) -> list[Fix]:
    shift = round(offset)
    back = -shift
    return [
        Fix("shift", "Shift it back", f"Move {abs(shift)}px {'left' if shift > 0 else 'right'} to the group edge.", f"transform: translateX({back}px);", f"translate-x-[{back}px]"),
        Fix("margin", "Remove the extra margin", "The offset is a margin on one item in the row.", "margin-left: 0; margin-right: 0;", "ml-0 mr-0"),
        Fix("align", "Align to the shared edge", "Use the same start edge as the rest of the group.", "align-self: start; justify-self: start;", "self-start justify-self-start"),
    ]


def _alt_fixes() -> list[Fix]:
    return [
        Fix("describe", "Describe the image", "Say what the image shows.", 'alt="Team photo in the studio"', ""),
        Fix("decorative", "Mark it decorative", "Empty alt hides a purely visual image from the accessibility tree.", 'alt=""', ""),
        Fix("name", "Name it from context", "If it is a control, give it an accessible name.", 'aria-label="Open the studio"', ""),
    ]


def _label_fixes() -> list[Fix]:
    return [
        Fix("label", "Add a label", "Tie a visible label to the control.", '<label for="email">Email</label>', ""),
        Fix("aria", "Add an accessible name", "Use this when a visible label does not fit.", 'aria-label="Email"', ""),
        Fix("described", "Point at existing text", "Reuse a heading or hint that is already on the page.", 'aria-labelledby="email-label"', ""),
    ]


def _tuple3(value) -> tuple[int, int, int]:
    return (int(value[0]), int(value[1]), int(value[2]))


def detect(probe: dict) -> list[Issue]:
    issues: list[Issue] = []
    for index, node in enumerate(probe.get("nodes") or []):
        if not node.get("fg") or not node.get("bg"):
            continue
        foreground = _tuple3(node["fg"])
        background = _tuple3(node["bg"])
        ratio = contrast_ratio(foreground, background)
        minimum = 3.0 if is_large_text(float(node.get("font_size") or 16), float(node.get("font_weight") or 400)) else 4.5
        if ratio < minimum:
            text = node.get("text") or "Text"
            issues.append(
                Issue(
                    id=f"contrast-{index}",
                    type="low_contrast",
                    severity="serious" if ratio < 3 else "moderate",
                    summary=f"Low contrast on “{text}”",
                    detail=f"{ratio:.2f}:1, below {minimum:.1f}:1. {hex_color(foreground)} on {hex_color(background)}.",
                    box=node.get("box"),
                    extra={"mark": node.get("mark"), "ratio": round(ratio, 4), "fg": list(foreground), "bg": list(background), "minimum": minimum, "large": minimum == 3.0},
                    fixes=_contrast_fixes(foreground, background, minimum),
                )
            )
        scroll_w = float(node.get("scroll_w") or 0)
        client_w = float(node.get("client_w") or 0)
        scroll_h = float(node.get("scroll_h") or 0)
        client_h = float(node.get("client_h") or 0)
        horizontal = scroll_w > client_w + HORIZONTAL_SLACK
        vertical = scroll_h > client_h + VERTICAL_SLACK
        if horizontal or vertical:
            overflow = max(scroll_w - client_w, scroll_h - client_h)
            text = node.get("text") or "Text"
            issues.append(
                Issue(
                    id=f"overflow-{index}",
                    type="text_overflow",
                    severity="serious" if overflow >= 48 else "moderate",
                    summary=f"Clipped text on “{text}”",
                    detail=f"About {overflow:.0f}px of text sits outside the box.",
                    box=node.get("box"),
                    extra={"mark": node.get("mark"), "overflow_px": round(overflow, 1)},
                    fixes=_overflow_fixes(overflow),
                )
            )
    for index, control in enumerate(probe.get("controls") or []):
        width = float(control.get("w") or 0)
        height = float(control.get("h") or 0)
        if 0 < width < TAP_MIN or 0 < height < TAP_MIN:
            text = control.get("text") or "Control"
            issues.append(
                Issue(
                    id=f"tap-{index}",
                    type="small_tap_target",
                    severity="serious" if min(width, height) < 32 else "moderate",
                    summary=f"Small target on “{text}”",
                    detail=f"{width:.0f}×{height:.0f}px is under 44×44.",
                    box=control.get("box"),
                    extra={"mark": control.get("mark"), "width_px": width, "height_px": height},
                    fixes=_tap_fixes(width, height),
                )
            )
    for index, group in enumerate(probe.get("groups") or []):
        items = group.get("items") or []
        if len(items) < 3:
            continue
        key = "inset" if group.get("mode") == "inset" else "left"
        values = [float(item[key]) for item in items]
        ordered = sorted(values)
        median = ordered[len(ordered) // 2]
        worst = max(items, key=lambda item: abs(float(item[key]) - median))
        offset = float(worst[key]) - median
        if abs(offset) >= ALIGN_MIN:
            text = worst.get("text") or group.get("name") or "Item"
            issues.append(
                Issue(
                    id=f"align-{index}",
                    type="misalignment",
                    severity="moderate",
                    summary=f"Misaligned “{text}”",
                    detail=f"{abs(offset):.0f}px off the shared edge.",
                    box=worst.get("box"),
                    extra={"mark": worst.get("mark"), "offset_px": round(offset, 1)},
                    fixes=_align_fixes(offset),
                )
            )
    for index, image in enumerate(probe.get("images") or []):
        if image.get("alt") is None:
            issues.append(
                Issue(
                    id=f"alt-{index}",
                    type="missing_alt",
                    severity="serious",
                    summary="Image is missing alt text",
                    detail=image.get("src") or "An image has no alt attribute.",
                    box=image.get("box"),
                    fixes=_alt_fixes(),
                )
            )
    for index, field_node in enumerate(probe.get("fields") or []):
        if not field_node.get("labelled"):
            issues.append(
                Issue(
                    id=f"label-{index}",
                    type="missing_label",
                    severity="serious",
                    summary="Form control has no label",
                    detail=field_node.get("name") or "A field has no label, aria-label, or aria-labelledby.",
                    box=field_node.get("box"),
                    fixes=_label_fixes(),
                )
            )
    return issues


def primary_flaw(issues: list[Issue]) -> str:
    if not issues:
        return "none"
    order = ("low_contrast", "small_tap_target", "text_overflow", "misalignment", "missing_alt", "missing_label")
    present = {issue.type for issue in issues}
    for name in order:
        if name in present:
            return name
    return issues[0].type


def probe_from_ground_truth(row: dict) -> dict:
    flaw = row["flaw_type"]
    measured = row["measured_values"]
    text = measured.get("target_text") or ""
    box = {"x": 0.2, "y": 0.3, "w": 0.2, "h": 0.08}
    probe: dict = {"nodes": [], "controls": [], "groups": [], "images": [], "fields": []}
    if flaw == "low_contrast":
        probe["nodes"].append(
            {
                "text": text,
                "fg": measured["fg"],
                "bg": measured["bg"],
                "font_size": 16,
                "font_weight": 400,
                "scroll_w": 100,
                "client_w": 100,
                "scroll_h": 24,
                "client_h": 24,
                "box": box,
            }
        )
    elif flaw == "small_tap_target":
        probe["controls"].append({"text": text, "w": measured["width_px"], "h": measured["height_px"], "box": box})
    elif flaw == "text_overflow":
        client = measured["client_width_px"]
        scroll = measured["scroll_width_px"]
        probe["nodes"].append(
            {
                "text": text,
                "fg": [10, 7, 20],
                "bg": [255, 255, 255],
                "font_size": 16,
                "font_weight": 400,
                "scroll_w": scroll,
                "client_w": client,
                "scroll_h": 24,
                "client_h": 24,
                "box": box,
            }
        )
    elif flaw == "misalignment":
        offset = float(measured["offset_px"])
        probe["groups"].append(
            {
                "name": measured.get("group") or "group",
                "mode": "edge",
                "items": [
                    {"text": "A", "left": 100, "inset": 0},
                    {"text": "B", "left": 100, "inset": 0},
                    {"text": text, "left": 100 + offset, "inset": offset, "box": box},
                ],
            }
        )
    else:
        probe["controls"].append({"text": "Go", "w": 48, "h": 48, "box": box})
        probe["nodes"].append(
            {
                "text": "Plans",
                "fg": [10, 7, 20],
                "bg": [255, 255, 255],
                "font_size": 16,
                "font_weight": 400,
                "scroll_w": 80,
                "client_w": 120,
                "scroll_h": 20,
                "client_h": 24,
                "box": box,
            }
        )
    return probe
