"""Decide whether a re-measured fix actually passes its rule."""

from __future__ import annotations

from .detectors import ALIGN_MIN, HORIZONTAL_SLACK, TAP_MIN, VERTICAL_SLACK, contrast_ratio, is_large_text


def scope_fix_css(css: str, mark: str | None) -> str:
    """Turn a declaration list into a rule that beats inline styles on one element."""
    body = css.strip()
    if not body:
        return ""
    if "{" not in body:
        declarations = []
        for part in body.split(";"):
            part = part.strip()
            if not part:
                continue
            if "!important" not in part:
                part += " !important"
            declarations.append(part)
        body = " ".join(declaration if declaration.endswith(";") else declaration + ";" for declaration in declarations)
    if not mark:
        return body
    return f'[data-blindspot="{mark}"] {{ {body} }}'


def inject_style(html: str, css: str) -> str:
    style = f"<style>{css}</style>"
    if "</head>" in html:
        return html.replace("</head>", style + "</head>", 1)
    return style + html


def _same(items: list, mark: str | None) -> dict | None:
    if mark is None:
        return None
    for item in items:
        if str(item.get("mark")) == str(mark):
            return item
    return None


def _overflow_px(node: dict) -> float:
    scroll_w = float(node.get("scroll_w") or 0)
    client_w = float(node.get("client_w") or 0)
    scroll_h = float(node.get("scroll_h") or 0)
    client_h = float(node.get("client_h") or 0)
    horizontal = scroll_w > client_w + HORIZONTAL_SLACK
    vertical = scroll_h > client_h + VERTICAL_SLACK
    if not horizontal and not vertical:
        return 0.0
    return max(scroll_w - client_w, scroll_h - client_h)


def _offset_px(probe: dict, mark: str | None) -> float | None:
    if mark is None:
        return None
    for group in probe.get("groups") or []:
        items = group.get("items") or []
        target = _same(items, mark)
        if target is None or len(items) < 3:
            continue
        key = "inset" if group.get("mode") == "inset" else "left"
        values = sorted(float(item[key]) for item in items)
        median = values[len(values) // 2]
        return float(target[key]) - median
    return None


def measure_marked(issue: dict, probe: dict) -> dict | None:
    """Read the same marked element the original issue came from."""
    mark = (issue.get("extra") or {}).get("mark")
    kind = issue.get("type")
    if kind == "low_contrast":
        node = _same(probe.get("nodes") or [], mark)
        if node is None or not node.get("fg") or not node.get("bg"):
            return None
        large = is_large_text(float(node.get("font_size") or 16), float(node.get("font_weight") or 400))
        return {
            "ratio": contrast_ratio(tuple(node["fg"]), tuple(node["bg"])),
            "minimum": 3.0 if large else 4.5,
        }
    if kind == "small_tap_target":
        control = _same(probe.get("controls") or [], mark)
        if control is None:
            return None
        return {"width": float(control.get("w") or 0), "height": float(control.get("h") or 0)}
    if kind == "text_overflow":
        node = _same(probe.get("nodes") or [], mark)
        if node is None:
            return None
        return {"overflow": _overflow_px(node)}
    if kind == "misalignment":
        offset = _offset_px(probe, mark)
        if offset is None:
            return None
        return {"offset": offset}
    return None


def verification_label(issue: dict, probe: dict) -> str:
    kind = issue.get("type")
    measured = measure_marked(issue, probe)
    if measured is None:
        return "Not verified"
    if kind == "low_contrast":
        ratio = float(measured["ratio"])
        text = f"{ratio:.1f}:1"
        if ratio + 1e-9 >= float(measured["minimum"]):
            return f"Verified: now {text}"
        return f"Not verified: now {text}"
    if kind == "small_tap_target":
        width = float(measured["width"])
        height = float(measured["height"])
        text = f"{width:.0f}×{height:.0f}"
        if width >= TAP_MIN and height >= TAP_MIN:
            return f"Verified: now {text}"
        return f"Not verified: now {text}"
    if kind == "text_overflow":
        overflow = float(measured["overflow"])
        if overflow <= 0:
            return "Verified: overflow gone"
        return f"Not verified: now {overflow:.0f}px"
    if kind == "misalignment":
        offset = abs(float(measured["offset"]))
        text = f"{offset:.0f}px"
        if offset < ALIGN_MIN:
            return f"Verified: now {text}"
        return f"Not verified: now {text}"
    return "Not verified"
