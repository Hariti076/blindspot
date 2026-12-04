"""Reference measurements taken from the live DOM.

This module does not read generator intent or the generator self-check.
Colors come from getComputedStyle. Boxes come from getBoundingClientRect.
Contrast is the WCAG 2.x ratio, and a text pair fails at under 4.5:1.
"""

from __future__ import annotations

from pathlib import Path

from generator.contrast import contrast_ratio

MEASURE_JS = r"""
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
    rect.left >= -1 && rect.top >= -1 &&
    rect.right <= window.innerWidth + 1 && rect.bottom <= window.innerHeight + 1
  );
  const box = (rect) => ({ x: rect.x, y: rect.y, width: rect.width, height: rect.height });
  const opaqueBackground = (el) => {
    for (let node = el; node && node.nodeType === 1; node = node.parentElement) {
      const bg = parse(getComputedStyle(node).backgroundColor);
      if (bg && bg.a >= 1) return bg;
    }
    return null;
  };
  const paint = (el) => {
    const own = parse(getComputedStyle(el).backgroundColor);
    return {
      bg: opaqueBackground(el),
      ownBg: own && own.a >= 1 ? own : null
    };
  };
  const nodes = [];
  const seen = new Set();
  const consider = (el, checks) => {
    if (!el || seen.has(el) || !shown(el)) return;
    seen.add(el);
    const style = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const colors = paint(el);
    nodes.push({
      id: el.id || "",
      tag: el.tagName,
      checks,
      fg: parse(style.color),
      bg: colors.bg,
      ownBg: colors.ownBg,
      rect: box(rect),
      scrollW: el.scrollWidth,
      clientW: el.clientWidth,
      scrollH: el.scrollHeight,
      clientH: el.clientHeight,
      text: (el.innerText || el.getAttribute("placeholder") || "").replace(/\s+/g, " ").slice(0, 60),
      inside: inside(rect)
    });
    if (el.tagName === "INPUT" && el.getAttribute("placeholder")) {
      nodes.push({
        id: (el.id || "input") + ":placeholder",
        tag: "PLACEHOLDER",
        checks: ["contrast"],
        fg: parse(getComputedStyle(el, "::placeholder").color),
        bg: colors.bg,
        ownBg: colors.ownBg,
        rect: box(rect),
        scrollW: el.clientWidth,
        clientW: el.clientWidth,
        scrollH: el.clientHeight,
        clientH: el.clientHeight,
        text: el.getAttribute("placeholder"),
        inside: inside(rect)
      });
    }
  };
  for (const el of document.querySelectorAll("h1, h2, h3, p, li, label, span, button, a")) {
    consider(el, ["contrast", "overflow"]);
  }
  for (const el of document.querySelectorAll("input, select, textarea")) {
    consider(el, ["contrast"]);
  }
  for (const el of document.querySelectorAll("[data-check]")) {
    const checks = el.dataset.check.split(/\s+/).filter(Boolean);
    consider(el, checks.length ? checks : ["contrast", "overflow"]);
  }
  const controls = [...document.querySelectorAll("button, a, input, select, textarea")]
    .filter(shown)
    .map((el) => {
      const rect = el.getBoundingClientRect();
      const colors = paint(el);
      return {
        id: el.id || "",
        tag: el.tagName,
        text: (el.innerText || el.getAttribute("placeholder") || "").replace(/\s+/g, " ").slice(0, 40),
        w: rect.width,
        h: rect.height,
        rect: box(rect),
        bg: colors.bg,
        ownBg: colors.ownBg,
        inside: inside(rect)
      };
    });
  const align = [...document.querySelectorAll("[data-align-group]")]
    .filter(shown)
    .map((el) => {
      const rect = el.getBoundingClientRect();
      const parent = el.parentElement.getBoundingClientRect();
      const colors = paint(el);
      const parentBg = opaqueBackground(el.parentElement);
      return {
        id: el.id || "",
        group: el.dataset.alignGroup,
        mode: el.dataset.align || "edge",
        left: rect.left,
        inset: rect.left - parent.left,
        rect: box(rect),
        parentRect: box(parent),
        bg: colors.bg,
        ownBg: colors.ownBg,
        parentBg,
        text: (el.innerText || "").replace(/\s+/g, " ").slice(0, 40)
      };
    });
  const root = document.documentElement;
  return {
    fontOk: document.fonts.check('16px "BlindspotUI"') && document.fonts.check('28px "BlindspotUI"'),
    scrollW: Math.max(root.scrollWidth, document.body.scrollWidth),
    clientW: root.clientWidth,
    scrollH: Math.max(root.scrollHeight, document.body.scrollHeight),
    clientH: root.clientHeight,
    nodes,
    controls,
    align,
    hasTarget: Boolean(document.getElementById("flaw-target"))
  };
}
"""

CONTRAST_MIN = 4.5
TAP_MIN = 44.0
# A couple of horizontal pixels is rounding. Vertical slack covers font-metric
# line boxes that are not clipped. A real text_overflow flaw is much larger.
H_SLACK = 2
V_SLACK = 6


def read_page(page, html_path: Path, width: int, height: int) -> dict:
    page.set_viewport_size({"width": width, "height": height})
    page.goto(html_path.resolve().as_uri(), wait_until="load")
    page.evaluate("async () => { await document.fonts.ready; return true; }")
    return page.evaluate(MEASURE_JS)


def _rgb(color: dict) -> tuple[int, int, int]:
    return (int(color["r"]), int(color["g"]), int(color["b"]))


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _label(node: dict) -> str:
    text = node.get("text") or ""
    ident = node.get("id") or text or node.get("tag") or "?"
    if text and text not in str(ident):
        return f"{ident} ({text})"
    return str(ident)


def _misalignment(items: list[dict]) -> tuple[list[dict], list[str]]:
    errors: list[str] = []
    hits: list[dict] = []
    groups: dict[str, list[dict]] = {}
    for item in items:
        groups.setdefault(item["group"], []).append(item)
    for name, group in groups.items():
        if len(group) < 2:
            errors.append(f"align group {name} has {len(group)} item")
            continue
        modes = {item["mode"] for item in group}
        if len(modes) != 1:
            errors.append(f"align group {name} mixes edge and inset")
            continue
        key = "inset" if group[0]["mode"] == "inset" else "left"
        values = [item[key] for item in group]
        if max(values) - min(values) <= 1.5:
            continue
        suspects = []
        for index, item in enumerate(group):
            others = [other[key] for other_index, other in enumerate(group) if other_index != index]
            if max(others) - min(others) > 1.5:
                continue
            delta = item[key] - _median(others)
            if abs(delta) >= 20:
                siblings = [other for other_index, other in enumerate(group) if other_index != index]
                suspects.append((item, delta, siblings))
        if len(suspects) != 1:
            errors.append(f"align group {name} does not have a single offset")
            continue
        item, delta, siblings = suspects[0]
        hits.append(
            {
                "id": item["id"],
                "group": name,
                "mode": item["mode"],
                "offset_px": delta,
                "rect": item["rect"],
                "parentRect": item["parentRect"],
                "bg": item["bg"],
                "ownBg": item["ownBg"],
                "parentBg": item["parentBg"],
                "siblings": siblings,
                "text": item.get("text") or "",
            }
        )
    return hits, errors


def reference_answer(raw: dict, declared: str) -> dict:
    """Turn one DOM snapshot into the unique reference answer, or a list of errors."""
    errors: list[str] = []
    if not raw.get("fontOk"):
        errors.append("font did not load")
    if raw["scrollW"] > raw["clientW"] + 1 or raw["scrollH"] > raw["clientH"] + 1:
        errors.append(
            "page scrolls "
            f"{raw['scrollW']}x{raw['scrollH']} inside {raw['clientW']}x{raw['clientH']}"
        )

    contrast_hits = []
    overflow_hits = []
    for node in raw["nodes"]:
        if not node.get("inside"):
            errors.append(f"{_label(node)} is outside the viewport")
            continue
        foreground = node.get("fg")
        background = node.get("bg")
        if foreground is None or background is None or foreground["a"] < 1 or background["a"] < 1:
            errors.append(f"no opaque color pair on {_label(node)}")
            continue
        ratio = contrast_ratio(_rgb(foreground), _rgb(background))
        node["ratio"] = ratio
        if "contrast" in node["checks"] and ratio < CONTRAST_MIN:
            contrast_hits.append(node)
        if "overflow" in node["checks"]:
            horizontal = node["scrollW"] > node["clientW"] + H_SLACK
            vertical = node["scrollH"] > node["clientH"] + V_SLACK
            if horizontal or vertical:
                overflow_hits.append(node)

    small_hits = []
    for control in raw["controls"]:
        if not control.get("inside"):
            errors.append(f"control {_label(control)} is outside the viewport")
            continue
        if control["w"] < TAP_MIN or control["h"] < TAP_MIN:
            small_hits.append(control)

    mis_hits, mis_errors = _misalignment(raw["align"])
    errors.extend(mis_errors)
    findings = {
        "low_contrast": contrast_hits,
        "misalignment": mis_hits,
        "small_tap_target": small_hits,
        "text_overflow": overflow_hits,
    }
    for kind, hits in findings.items():
        expected = 1 if kind == declared else 0
        if len(hits) != expected:
            brief = ", ".join(_label(hit) for hit in hits[:4]) or "none"
            errors.append(f"{kind}: expected {expected}, found {len(hits)} ({brief})")

    answer = None
    measured: dict = {"flaw_type": declared}
    context: dict = {"flaw_type": declared}
    if declared == "none":
        if raw.get("hasTarget"):
            errors.append("control page contains #flaw-target")
        answer = {"has_flaw": False}
        measured["has_flaw"] = False
    elif not any(kind == declared and "expected" in error for error in errors):
        hits = findings.get(declared) or []
        if len(hits) == 1:
            hit = hits[0]
            if hit.get("id") != "flaw-target":
                errors.append(f"{declared} failure is {_label(hit)}, not #flaw-target")
            else:
                answer, measured, context = _package(declared, hit)
                extra = _band_errors(declared, hit)
                errors.extend(extra)
                if extra:
                    answer = None
    measured["labels"] = _visible_labels(raw)
    if errors:
        answer = None
    return {"errors": errors, "answer": answer, "measured_values": measured, "context": context}


def _visible_labels(raw: dict) -> list[str]:
    labels = []
    for node in raw["nodes"]:
        text = " ".join((node.get("text") or "").split())
        if text:
            labels.append(text[:40])
    return labels


def _band_errors(declared: str, hit: dict) -> list[str]:
    if declared == "low_contrast":
        ratio = hit["ratio"]
        if ratio < 2.0:
            return [f"contrast {ratio:.2f} is too faint to count as visible evidence"]
        return []
    if declared == "text_overflow":
        overflow_px = hit["scrollW"] - hit["clientW"]
        if overflow_px < 24:
            return [f"overflow of {overflow_px:.0f}px is too small"]
        if hit["scrollH"] > hit["clientH"] + V_SLACK:
            return ["text is clipped vertically as well as horizontally"]
        return []
    if declared == "small_tap_target":
        if hit["w"] >= TAP_MIN or hit["h"] >= TAP_MIN:
            return ["target is not under 44px on both axes"]
        return []
    if declared == "misalignment":
        if abs(hit["offset_px"]) < 20:
            return [f"offset {hit['offset_px']:.1f}px is below the visible floor"]
        return []
    return []


def _package(declared: str, hit: dict) -> tuple[dict, dict, dict]:
    if declared == "low_contrast":
        foreground = _rgb(hit["fg"])
        background = _rgb(hit["bg"])
        ratio = round(hit["ratio"], 4)
        answer = {"ratio": ratio, "below_4_5": True, "fg": list(foreground), "bg": list(background)}
        measured = {"flaw_type": declared, **answer, "target_text": hit.get("text") or ""}
        context = {"flaw_type": declared, "rect": hit["rect"], "fg": list(foreground), "bg": list(background)}
        return answer, measured, context
    if declared == "misalignment":
        offset = round(hit["offset_px"], 1)
        answer = {"offset_px": offset, "axis": "x"}
        measured = {
            "flaw_type": declared,
            "offset_px": offset,
            "axis": "x",
            "group": hit["group"],
            "target_text": hit.get("text") or "",
        }
        context = {"flaw_type": declared, "offset_px": offset, "target": hit, "siblings": hit["siblings"]}
        return answer, measured, context
    if declared == "small_tap_target":
        width = round(hit["w"], 1)
        height = round(hit["h"], 1)
        answer = {"width_px": width, "height_px": height, "below_44": True}
        own = hit.get("ownBg") or hit.get("bg")
        context = {
            "flaw_type": declared,
            "rect": hit["rect"],
            "fill": [own["r"], own["g"], own["b"]] if own else None,
        }
        return answer, {"flaw_type": declared, **answer, "target_text": hit.get("text") or ""}, context
    if declared == "text_overflow":
        overflow_px = round(hit["scrollW"] - hit["clientW"], 1)
        answer = {
            "overflow_px": overflow_px,
            "client_width_px": hit["clientW"],
            "scroll_width_px": hit["scrollW"],
        }
        background = _rgb(hit["bg"])
        context = {"flaw_type": declared, "rect": hit["rect"], "bg": list(background)}
        return answer, {"flaw_type": declared, **answer, "target_text": hit.get("text") or ""}, context
    raise RuntimeError(f"unknown flaw {declared}")
