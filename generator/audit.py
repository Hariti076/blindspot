"""DOM self-check used as a gate before a screenshot is accepted.

Stage 2 measures every task again on its own. Nothing in here is a reference answer.
"""

from __future__ import annotations

from dataclasses import dataclass

from generator.contrast import contrast_ratio, parse_hex

PROBE_JS = r"""
() => {
  const parse = (value) => {
    const text = String(value).trim();
    let match = text.match(/^rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)$/);
    if (match) {
      return {
        r: Math.round(+match[1]),
        g: Math.round(+match[2]),
        b: Math.round(+match[3]),
        a: match[4] === undefined ? 1 : +match[4]
      };
    }
    match = text.match(/^color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)$/);
    if (match) {
      const scale = (channel) => Math.round(Math.min(1, Math.max(0, +channel)) * 255);
      return { r: scale(match[1]), g: scale(match[2]), b: scale(match[3]), a: match[4] === undefined ? 1 : +match[4] };
    }
    return null;
  };
  const shown = (el) => {
    for (let node = el; node && node.nodeType === 1; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.display === "none" || style.visibility === "hidden") return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0.5 && rect.height > 0.5;
  };
  const inside = (rect) => (
    rect.left >= -1 &&
    rect.top >= -1 &&
    rect.right <= window.innerWidth + 1 &&
    rect.bottom <= window.innerHeight + 1
  );
  const controls = [...document.querySelectorAll("button, a, input, select, textarea")]
    .filter(shown)
    .map((el) => {
      const rect = el.getBoundingClientRect();
      return {
        id: el.id || "",
        tag: el.tagName,
        text: (el.innerText || el.getAttribute("placeholder") || "").slice(0, 40),
        w: rect.width,
        h: rect.height,
        inside: inside(rect)
      };
    });
  const measured = [];
  for (const el of document.querySelectorAll("[data-check]")) {
    if (!shown(el)) continue;
    const style = getComputedStyle(el);
    const checks = el.dataset.check.split(/\s+/).filter(Boolean);
    measured.push({
      id: el.id || "",
      tag: el.tagName,
      checks,
      fg: parse(style.color),
      bg: parse(style.backgroundColor),
      scrollW: el.scrollWidth,
      clientW: el.clientWidth,
      scrollH: el.scrollHeight,
      clientH: el.clientHeight,
      text: (el.innerText || "").replace(/\s+/g, " ").slice(0, 48)
    });
    if (el.tagName === "INPUT" && el.getAttribute("placeholder")) {
      measured.push({
        id: (el.id || el.getAttribute("placeholder")) + ":placeholder",
        tag: "PLACEHOLDER",
        checks: ["contrast"],
        fg: parse(getComputedStyle(el, "::placeholder").color),
        bg: parse(style.backgroundColor),
        scrollW: el.clientWidth,
        clientW: el.clientWidth,
        scrollH: el.clientHeight,
        clientH: el.clientHeight,
        text: el.getAttribute("placeholder")
      });
    }
  }
  const align = [...document.querySelectorAll("[data-align-group]")]
    .filter(shown)
    .map((el) => {
      const rect = el.getBoundingClientRect();
      const parent = el.parentElement.getBoundingClientRect();
      return {
        id: el.id || "",
        group: el.dataset.alignGroup,
        mode: el.dataset.align || "edge",
        left: rect.left,
        inset: rect.left - parent.left,
        text: (el.innerText || "").replace(/\s+/g, " ").slice(0, 32)
      };
    });
  const targetEl = document.getElementById("flaw-target");
  let target = null;
  if (targetEl) {
    const rect = targetEl.getBoundingClientRect();
    target = { id: targetEl.id, inside: inside(rect), w: rect.width, h: rect.height };
  }
  const root = document.documentElement;
  return {
    fontOk: document.fonts.check('16px "BlindspotUI"') && document.fonts.check('28px "BlindspotUI"'),
    fontStatus: document.fonts.status,
    scrollW: Math.max(root.scrollWidth, document.body.scrollWidth),
    clientW: root.clientWidth,
    scrollH: Math.max(root.scrollHeight, document.body.scrollHeight),
    clientH: root.clientHeight,
    controls,
    measured,
    align,
    target
  };
}
"""

TAP_MIN = 44.0
CONTRAST_MIN = 4.5
# Horizontal clip is the text_overflow signal. A few vertical pixels are font-metric
# slack on an unclipped line box, not a second flaw.
HORIZONTAL_SLACK = 2
VERTICAL_SLACK = 6


@dataclass
class CheckResult:
    ok: bool
    errors: list[str]
    summary: str


def _spread(values: list[float]) -> float:
    return max(values) - min(values)


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _rgb(color: dict) -> tuple[int, int, int]:
    return (color["r"], color["g"], color["b"])


def _label(node: dict) -> str:
    text = node.get("text") or ""
    ident = node.get("id") or text or node.get("tag") or "?"
    return f"{ident} ({text})" if text and text not in ident else str(ident)


def assess(payload: dict, flaw_type: str, injection: dict) -> CheckResult:
    errors: list[str] = []
    if not payload.get("fontOk"):
        errors.append(f"font did not load ({payload.get('fontStatus')})")
    if payload["scrollW"] > payload["clientW"] + 1 or payload["scrollH"] > payload["clientH"] + 1:
        errors.append(
            "page scrolls "
            f"{payload['scrollW']}x{payload['scrollH']} inside {payload['clientW']}x{payload['clientH']}"
        )

    controls = payload["controls"]
    small = [item for item in controls if item["w"] < TAP_MIN or item["h"] < TAP_MIN]
    outside = [item for item in controls if not item["inside"]]
    if outside:
        errors.append("control outside the viewport: " + ", ".join(_label(item) for item in outside))

    if flaw_type == "small_tap_target":
        if len(small) != 1 or small[0]["id"] != "flaw-target":
            found = ", ".join(f"{_label(item)} {item['w']:.0f}x{item['h']:.0f}" for item in small) or "none"
            errors.append(f"expected one small control #flaw-target, found {found}")
        else:
            width = small[0]["w"]
            height = small[0]["h"]
            if abs(width - injection["width_px"]) > 2 or abs(height - injection["height_px"]) > 2:
                errors.append(
                    f"small target measured {width:.1f}x{height:.1f}, authored {injection['width_px']}x{injection['height_px']}"
                )
            if width >= TAP_MIN or height >= TAP_MIN:
                errors.append("small target is not under 44px on both axes")
    elif small:
        found = ", ".join(f"{_label(item)} {item['w']:.0f}x{item['h']:.0f}" for item in small)
        errors.append(f"unexpected small controls: {found}")

    contrast_failures = []
    overflow_failures = []
    for node in payload["measured"]:
        checks = node["checks"]
        if "contrast" in checks:
            foreground = node["fg"]
            background = node["bg"]
            if foreground is None or background is None:
                errors.append(f"unparsed color on {_label(node)}")
                continue
            if foreground["a"] < 1 or background["a"] < 1:
                errors.append(f"transparent paint on {_label(node)}")
                continue
            ratio = contrast_ratio(_rgb(foreground), _rgb(background))
            node["ratio"] = ratio
            if ratio < CONTRAST_MIN:
                contrast_failures.append(node)
        if "overflow" in checks:
            horizontal = node["scrollW"] > node["clientW"] + HORIZONTAL_SLACK
            vertical = node["scrollH"] > node["clientH"] + VERTICAL_SLACK
            if horizontal or vertical:
                overflow_failures.append(node)

    if flaw_type == "low_contrast":
        if len(contrast_failures) != 1 or contrast_failures[0]["id"] != "flaw-target":
            found = ", ".join(f"{_label(node)} {node['ratio']:.2f}" for node in contrast_failures) or "none"
            errors.append(f"expected one low-contrast node #flaw-target, found {found}")
        else:
            node = contrast_failures[0]
            if _rgb(node["fg"]) != parse_hex(injection["authored_fg"]) or _rgb(node["bg"]) != parse_hex(injection["authored_bg"]):
                errors.append("computed flaw colors do not match the authored colors")
            if not 2.0 <= node["ratio"] < CONTRAST_MIN:
                errors.append(f"flaw contrast {node['ratio']:.2f} is outside 2.0-4.5")
    elif contrast_failures:
        found = ", ".join(f"{_label(node)} {node['ratio']:.2f}" for node in contrast_failures)
        errors.append(f"unexpected low contrast: {found}")

    if flaw_type == "text_overflow":
        targets = [node for node in overflow_failures if node["id"] == "flaw-target"]
        others = [node for node in overflow_failures if node["id"] != "flaw-target"]
        if len(targets) != 1:
            errors.append(f"expected the clip on #flaw-target, found {len(targets)}")
        else:
            target = targets[0]
            if target["scrollW"] < target["clientW"] + 24:
                errors.append(f"clip is too subtle ({target['scrollW']}px text in {target['clientW']}px)")
            if target["scrollH"] > target["clientH"] + VERTICAL_SLACK:
                errors.append("clip also cuts the text vertically")
            if abs(target["clientW"] - injection["box_width_px"]) > 2:
                errors.append(f"clip width {target['clientW']}px != authored {injection['box_width_px']}px")
        if others:
            found = ", ".join(_label(node) for node in others)
            errors.append(f"unexpected overflow: {found}")
    elif overflow_failures:
        found = ", ".join(
            f"{_label(node)} {node['scrollW'] - node['clientW']}x{node['scrollH'] - node['clientH']}"
            for node in overflow_failures
        )
        errors.append(f"unexpected overflow: {found}")

    groups: dict[str, list[dict]] = {}
    for item in payload["align"]:
        groups.setdefault(item["group"], []).append(item)
    outlier_groups = []
    for name, items in groups.items():
        if len(items) < 2:
            errors.append(f"align group {name} has fewer than 2 items")
            continue
        modes = {item["mode"] for item in items}
        if len(modes) != 1:
            errors.append(f"align group {name} mixes modes")
            continue
        key = "inset" if items[0]["mode"] == "inset" else "left"
        values = [item[key] for item in items]
        if _spread(values) > 1.5:
            outlier_groups.append((name, items, key))

    if flaw_type == "misalignment":
        if len(outlier_groups) != 1:
            errors.append(f"expected one misaligned group, found {len(outlier_groups)}")
        else:
            _name, items, key = outlier_groups[0]
            target = next((item for item in items if item["id"] == "flaw-target"), None)
            others = [item[key] for item in items if item["id"] != "flaw-target"]
            if target is None:
                errors.append("flaw-target is not in the misaligned group")
            elif len(others) < 2 or _spread(others) > 1.5:
                errors.append("more than one item is misaligned")
            else:
                delta = target[key] - _median(others)
                if abs(delta - injection["offset_px"]) > 2:
                    errors.append(f"offset {delta:.1f}px != authored {injection['offset_px']}px")
    elif outlier_groups:
        names = ", ".join(name for name, _items, _key in outlier_groups)
        errors.append(f"unexpected misalignment in {names}")

    if flaw_type == "none":
        if payload.get("target"):
            errors.append("control page contains #flaw-target")
    elif not payload.get("target"):
        errors.append("missing #flaw-target")
    elif not payload["target"]["inside"]:
        errors.append("#flaw-target is outside the viewport")

    return CheckResult(ok=not errors, errors=errors, summary=_summary(flaw_type, payload, controls))


def _summary(flaw_type: str, payload: dict, controls: list[dict]) -> str:
    if flaw_type == "low_contrast":
        node = next(item for item in payload["measured"] if item["id"] == "flaw-target")
        foreground = node["fg"]
        background = node["bg"]
        return (
            f"contrast {node['ratio']:.2f}  "
            f"rgb({foreground['r']},{foreground['g']},{foreground['b']}) on "
            f"rgb({background['r']},{background['g']},{background['b']})"
        )
    if flaw_type == "small_tap_target":
        target = next(item for item in controls if item["id"] == "flaw-target")
        return f"target {target['w']:.0f}x{target['h']:.0f}"
    if flaw_type == "text_overflow":
        node = next(item for item in payload["measured"] if item["id"] == "flaw-target")
        return f"clip {node['clientW']}px holds {node['scrollW']}px of text"
    if flaw_type == "misalignment":
        groups: dict[str, list[dict]] = {}
        for item in payload["align"]:
            groups.setdefault(item["group"], []).append(item)
        for items in groups.values():
            target = next((item for item in items if item["id"] == "flaw-target"), None)
            if target is None:
                continue
            key = "inset" if target["mode"] == "inset" else "left"
            others = [item[key] for item in items if item["id"] != "flaw-target"]
            delta = target[key] - _median(others)
            return f"offset {delta:.0f}px"
        return "offset unknown"
    texts = sum(1 for node in payload["measured"] if "contrast" in node["checks"])
    return f"clean  texts={texts} controls={len(controls)}"
