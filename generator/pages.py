"""Four fixed layouts. A flaw is an inline style on #flaw-target and nowhere else."""

from __future__ import annotations

import html

from generator.spec import Spec

BASE_CSS = """
@font-face {
  font-family: "BlindspotUI";
  src: url("@@FONT_URL@@") format("@@FONT_FORMAT@@");
  font-weight: @@FONT_WEIGHT@@;
  font-style: normal;
  font-display: block;
}
* { box-sizing: border-box; }
html, body { height: 100%; margin: 0; padding: 0; }
body {
  background: @@BG@@;
  color: @@TEXT@@;
  font-family: "BlindspotUI", sans-serif;
  font-weight: 400;
  font-synthesis: none;
  font-size: 16px;
  line-height: 1.4;
}
button, input {
  font-family: inherit;
  font-weight: 400;
  font-synthesis: none;
  font-size: 16px;
}
button {
  border: 0;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 48px;
  min-height: 48px;
  padding: 0 16px;
  white-space: nowrap;
  line-height: 1;
  flex-shrink: 0;
}
button.block { display: flex; width: 100%; }
button.ghost { box-shadow: inset 0 0 0 1px @@BORDER@@; }
input {
  appearance: none;
  -webkit-appearance: none;
  border: 1px solid @@BORDER@@;
  border-radius: 8px;
  min-height: 48px;
  min-width: 48px;
  padding: 0 12px;
  width: 100%;
  outline: none;
}
input::placeholder { color: @@MUTED@@; opacity: 1; }
h1, h2, h3, p, ul { margin: 0; padding: 0; }
ul { list-style: none; }
h1 { font-size: 28px; line-height: 1.45; }
h2 { font-size: 16px; line-height: 1.3; }
.mark {
  width: 48px;
  height: 48px;
  min-width: 48px;
  border-radius: 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}
.page {
  max-width: 1040px;
  margin: 0 auto;
  padding: 20px @@PAD@@px 28px;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
}
.bar { display: flex; align-items: center; justify-content: space-between; gap: @@SPACE@@px; }
.brand { display: flex; align-items: center; gap: 10px; }
.nav { display: flex; gap: 8px; }
.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: @@SPACE@@px; margin-top: 20px; }
.card { border: 1px solid @@BORDER@@; border-radius: 12px; padding: @@PAD@@px; background: @@SURFACE@@; }
.card-body { display: flex; flex-direction: column; align-items: flex-start; gap: 10px; }
.features { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; }
.shell { height: 100%; display: flex; }
.side {
  width: 208px;
  flex: none;
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  border-right: 1px solid @@BORDER@@;
  background: @@SURFACE@@;
}
.side-brand { display: flex; align-items: center; gap: 10px; }
.slots { display: flex; flex-direction: column; gap: 8px; }
.slots button { width: 100%; justify-content: flex-start; padding-left: 12px; }
.main { flex: 1; min-width: 0; padding: 20px 24px; display: flex; flex-direction: column; gap: 12px; }
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: @@SPACE@@px; }
.stat {
  border: 1px solid @@BORDER@@;
  border-radius: 12px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  background: @@SURFACE@@;
}
.list { border: 1px solid @@BORDER@@; border-radius: 12px; background: @@SURFACE@@; }
.row {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 56px;
  padding: 6px 12px;
  background: @@SURFACE@@;
}
.row + .row { border-top: 1px solid @@BORDER@@; }
.grow { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.stage { height: 100%; display: flex; align-items: center; justify-content: center; padding: 16px; }
.login-card {
  width: 100%;
  max-width: 400px;
  border: 1px solid @@BORDER@@;
  border-radius: 12px;
  padding: @@PAD@@px;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: @@SPACE@@px;
  background: @@SURFACE@@;
}
.split { display: flex; align-items: center; gap: 8px; width: 100%; }
.split input { width: auto; flex: 1; min-width: 0; }
.panels { display: flex; flex-direction: column; gap: 16px; margin-top: 16px; max-width: 640px; }
.panel {
  border: 1px solid @@BORDER@@;
  border-radius: 12px;
  padding: @@PAD@@px;
  background: @@SURFACE@@;
}
@media (max-width: 700px) {
  h1 { font-size: 22px; }
  .page { padding: 12px 14px 16px; }
  .nav-optional { display: none; }
  .cards { grid-template-columns: 1fr; margin-top: 14px; }
  .card { padding: 12px; }
  .shell { flex-direction: column; }
  .side {
    width: auto;
    height: 72px;
    flex-direction: row;
    align-items: center;
    border-right: 0;
    border-top: 1px solid @@BORDER@@;
    padding: 8px 10px;
    order: 2;
  }
  .side-brand { display: none; }
  .slots { flex-direction: row; flex: 1; }
  .slots button {
    width: auto;
    flex: 1 1 0;
    justify-content: center;
    padding-left: 4px;
    padding-right: 4px;
  }
  .main { order: 1; padding: 14px; gap: 10px; }
  .stats { grid-template-columns: repeat(2, 1fr); }
}
body[data-density="hard"] .page { gap: 4px; padding-top: 10px; padding-bottom: 12px; }
body[data-density="hard"] .cards { margin-top: 8px; }
body[data-density="hard"] .row { min-height: 48px; padding-top: 4px; padding-bottom: 4px; }
body[data-density="hard"] .main { gap: 8px; }
body[data-density="hard"] .panels { gap: 8px; margin-top: 8px; }
body[data-density="hard"] .login-card { gap: 6px; }
"""


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def _align_attr(group: str | None, mode: str | None) -> str:
    if not group:
        return ""
    return f' data-align-group="{esc(group)}" data-align="{esc(mode or "edge")}"'


def text_node(
    tag: str,
    content: str,
    foreground: str,
    background: str,
    *,
    node_id: str | None = None,
    extra_style: str = "",
    align: str | None = None,
    align_mode: str | None = None,
) -> str:
    styles = [f"color:{foreground}", f"background-color:{background}", "display:block"]
    if extra_style:
        styles.append(extra_style)
    ident = f' id="{esc(node_id)}"' if node_id else ""
    return (
        f"<{tag}{ident} data-check=\"contrast overflow\"{_align_attr(align, align_mode)} "
        f'style="{";".join(styles)}">{esc(content)}</{tag}>'
    )


def clip_node(
    content: str,
    foreground: str,
    background: str,
    width: int,
    *,
    node_id: str,
    align: str | None = None,
    align_mode: str | None = None,
) -> str:
    style = (
        f"color:{foreground};background-color:{background};display:block;width:{width}px;"
        f"max-width:{width}px;overflow:hidden;white-space:nowrap;font-size:16px;line-height:24px"
    )
    return (
        f'<div id="{esc(node_id)}" data-check="contrast overflow"{_align_attr(align, align_mode)} '
        f'style="{style}">{esc(content)}</div>'
    )


def button(
    label: str,
    foreground: str,
    background: str,
    *,
    node_id: str | None = None,
    size: tuple[int, int] | None = None,
    block: bool = False,
    ghost: bool = False,
    classes: list[str] | None = None,
    extra_style: str = "",
    align: str | None = None,
    align_mode: str | None = None,
) -> str:
    styles = [f"color:{foreground}", f"background-color:{background}"]
    if size:
        width, height = size
        styles.append(
            f"min-width:{width}px;min-height:{height}px;width:{width}px;height:{height}px;"
            "padding:0;flex:0 0 auto;font-size:14px"
        )
    if extra_style:
        styles.append(extra_style)
    names = list(classes or [])
    if block:
        names.append("block")
    if ghost:
        names.append("ghost")
    class_attr = f' class="{" ".join(names)}"' if names else ""
    ident = f' id="{esc(node_id)}"' if node_id else ""
    return (
        f"<button{ident}{class_attr} type=\"button\" data-check=\"contrast overflow\""
        f'{_align_attr(align, align_mode)} style="{";".join(styles)}">{esc(label)}</button>'
    )


def field(
    placeholder: str,
    foreground: str,
    background: str,
    *,
    kind: str = "text",
    align: str | None = None,
) -> str:
    return (
        f'<input type="{kind}" data-check="contrast"{_align_attr(align, "edge")} '
        f'style="color:{foreground};background-color:{background}" '
        f'placeholder="{esc(placeholder)}" autocomplete="off" spellcheck="false">'
    )


def mark(letter: str, spec: Spec, align: str | None = None) -> str:
    palette = spec.palette
    return (
        f'<span class="mark" data-check="contrast overflow"{_align_attr(align, "edge")} '
        f'style="color:{palette.accent_text};background-color:{palette.accent}">{esc(letter)}</span>'
    )


def _decoys(spec: Spec) -> dict:
    return spec.injection.get("decoys") or {}


def contrast_decoy(spec: Spec) -> str:
    """Text that looks faint and still clears 4.5:1. It is not a flaw."""
    item = _decoys(spec).get("contrast")
    if not item:
        return ""
    return text_node(
        "p",
        item["text"],
        item["fg"],
        item["bg"],
        extra_style="font-size:14px;line-height:1.4",
    )


def shift_style(spec: Spec) -> str:
    """Indent that stays under the 20px misalignment bar and outside align groups."""
    pixels = _decoys(spec).get("shift_px")
    if not pixels:
        return ""
    return f"padding-left:{pixels}px"


def companion_button(spec: Spec) -> str:
    """A legal 48px control placed beside a smaller one. It is not a flaw."""
    pixels = _decoys(spec).get("companion_px")
    if not pixels:
        return ""
    palette = spec.palette
    return button("Ok", palette.text, palette.surface, size=(pixels, pixels), ghost=True)


def open_div(
    *,
    align: str | None = None,
    align_mode: str = "edge",
    node_id: str | None = None,
    classes: str = "",
    extra_style: str = "",
) -> str:
    ident = f' id="{esc(node_id)}"' if node_id else ""
    class_attr = f' class="{classes}"' if classes else ""
    style_attr = f' style="{extra_style}"' if extra_style else ""
    return f"<div{ident}{class_attr}{_align_attr(align, align_mode)}{style_attr}>"


def _css(spec: Spec) -> str:
    palette = spec.palette
    css = BASE_CSS
    replacements = {
        "@@BG@@": palette.bg,
        "@@SURFACE@@": palette.surface,
        "@@TEXT@@": palette.text,
        "@@MUTED@@": palette.muted,
        "@@ACCENT@@": palette.accent,
        "@@ACCENT_TEXT@@": palette.accent_text,
        "@@BORDER@@": palette.border,
        "@@SPACE@@": str(spec.space),
        "@@PAD@@": str(spec.pad),
        "@@FONT_URL@@": f"../../generator/fonts/{spec.font_file}",
        "@@FONT_FORMAT@@": spec.font_format,
        "@@FONT_WEIGHT@@": spec.font_weight,
    }
    for token, value in replacements.items():
        css = css.replace(token, value)
    if "@@" in css:
        start = css.index("@@")
        raise RuntimeError(f"unreplaced css token {css[start:start + 24]!r}")
    return css


def render_html(spec: Spec) -> str:
    bodies = {
        "pricing": _pricing,
        "dashboard": _dashboard,
        "login": _login,
        "settings": _settings,
    }
    body = bodies[spec.template](spec)
    palette = spec.palette
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="blindspot-viewport" content="{spec.width}x{spec.height}">
<title>{esc(spec.template)}</title>
<style>
{_css(spec)}
</style>
</head>
<body data-flaw="{esc(spec.flaw_type)}" data-template="{esc(spec.template)}" data-density="{esc(spec.difficulty)}" spellcheck="false" style="background-color:{palette.bg};color:{palette.text}">
{body}
</body>
</html>
"""


def _pricing(spec: Spec) -> str:
    palette = spec.palette
    flaw = spec.flaw_type
    injection = spec.injection
    copy = spec.copy
    cards = []
    for index, plan in enumerate(copy["plans"]):
        body_id = None
        shift = ""
        if flaw == "misalignment" and index == 1:
            body_id = "flaw-target"
            shift = f"margin-left:{injection['offset_px']}px"
        if flaw == "text_overflow" and index == 1:
            name = clip_node(
                injection["clip_text"],
                palette.text,
                palette.surface,
                injection["box_width_px"],
                node_id="flaw-target",
            )
        else:
            name = text_node("h2", plan["name"], palette.text, palette.surface, extra_style="font-size:16px;line-height:24px")
        price_label = f"{plan['price']} / month"
        if flaw == "low_contrast" and index == 1:
            price = text_node(
                "p",
                price_label,
                injection["authored_fg"],
                injection["authored_bg"],
                node_id="flaw-target",
                extra_style="font-size:26px;line-height:1.45",
            )
        else:
            price = text_node("p", price_label, palette.text, palette.surface, extra_style="font-size:26px;line-height:1.45")
        features = "".join(
            text_node("li", feature, palette.muted, palette.surface, extra_style="font-size:14px;line-height:1.3")
            for feature in plan["features"]
        )
        if flaw == "small_tap_target" and index == 1:
            cta = button(
                "Go",
                palette.accent_text,
                palette.accent,
                node_id="flaw-target",
                size=(injection["width_px"], injection["height_px"]),
            )
        else:
            cta = button("Go", palette.accent_text, palette.accent)
        companion = companion_button(spec) if flaw == "small_tap_target" else ""
        if companion:
            cta = f'<div style="display:flex;align-items:center;gap:8px">{cta}{companion}</div>'
        cards.append(
            '<article class="card">'
            + open_div(align="plans", align_mode="inset", node_id=body_id, classes="card-body", extra_style=shift)
            + name
            + price
            + f'<ul class="features">{features}</ul>'
            + cta
            + "</div></article>"
        )
    nav = "".join(
        button(label, palette.text, palette.surface, ghost=True, classes=["nav-optional"]) for label in copy["nav"]
    )
    nav += button(copy["signin"], palette.accent_text, palette.accent)
    if flaw == "none":
        nav += companion_button(spec)
    brand = (
        '<div class="brand">'
        + mark(copy["company"][:1], spec)
        + text_node("span", copy["company"], palette.text, palette.bg)
        + "</div>"
    )
    return (
        '<div class="page"><header class="bar">'
        + brand
        + f'<nav class="nav">{nav}</nav></header>'
        + text_node("h1", copy["title"], palette.text, palette.bg, extra_style=shift_style(spec))
        + text_node("p", copy["lede"], palette.muted, palette.bg)
        + contrast_decoy(spec)
        + f'<div class="cards">{"".join(cards)}</div></div>'
    )


def _dashboard(spec: Spec) -> str:
    palette = spec.palette
    flaw = spec.flaw_type
    injection = spec.injection
    copy = spec.copy
    nav = []
    for index, label in enumerate(copy["nav"]):
        if index == 0:
            nav.append(button(label, palette.accent_text, palette.accent))
        else:
            nav.append(button(label, palette.text, palette.surface, ghost=True))
    stats = []
    for index, stat in enumerate(copy["stats"]):
        if flaw == "low_contrast" and index == 0:
            value = text_node(
                "p",
                stat["value"],
                injection["authored_fg"],
                injection["authored_bg"],
                node_id="flaw-target",
                extra_style="font-size:22px;line-height:1.45",
            )
        else:
            value = text_node("p", stat["value"], palette.text, palette.surface, extra_style="font-size:22px;line-height:1.45")
        label = text_node("p", stat["label"], palette.muted, palette.surface, extra_style="font-size:13px;line-height:1.3")
        stats.append(f'<article class="stat">{label}{value}</article>')
    rows = []
    for index, row in enumerate(copy["rows"]):
        row_id = None
        shift = ""
        if flaw == "misalignment" and index == 1:
            row_id = "flaw-target"
            shift = f"margin-left:{injection['offset_px']}px"
        if flaw == "text_overflow" and index == 1:
            title = clip_node(
                injection["clip_text"],
                palette.text,
                palette.surface,
                injection["box_width_px"],
                node_id="flaw-target",
            )
        else:
            title = text_node("p", row["title"], palette.text, palette.surface, extra_style="font-size:16px;line-height:24px")
        meta = text_node("p", row["meta"], palette.muted, palette.surface, extra_style="font-size:13px;line-height:1.3")
        amount = text_node("span", row["amount"], palette.text, palette.surface)
        if flaw == "small_tap_target" and index == 1:
            action = button(
                ">",
                palette.accent_text,
                palette.accent,
                node_id="flaw-target",
                size=(injection["width_px"], injection["height_px"]),
            )
        else:
            action = button(">", palette.accent_text, palette.accent)
        if flaw == "small_tap_target" and index == 1:
            action += companion_button(spec)
        rows.append(
            open_div(align="activity", node_id=row_id, classes="row", extra_style=shift)
            + f'<div class="grow">{title}{meta}</div>{amount}{action}</div>'
        )
    side = (
        '<aside class="side"><div class="side-brand">'
        + mark(copy["product"][:1], spec)
        + text_node("span", copy["product"], palette.text, palette.surface)
        + f'</div><div class="slots">{"".join(nav)}</div></aside>'
    )
    main = (
        '<main class="main">'
        + text_node("p", "Hello", palette.muted, palette.bg, extra_style="font-size:14px")
        + text_node("h1", copy["person"], palette.text, palette.bg)
        + (companion_button(spec) if flaw == "none" else "")
        + contrast_decoy(spec)
        + f'<div class="stats">{"".join(stats)}</div>'
        + text_node(
            "h2",
            "Recent activity",
            palette.text,
            palette.bg,
            extra_style="font-size:16px;display:block;" + shift_style(spec),
        )
        + f'<div class="list">{"".join(rows)}</div></main>'
    )
    return f'<div class="shell">{side}{main}</div>'


def _login(spec: Spec) -> str:
    palette = spec.palette
    flaw = spec.flaw_type
    injection = spec.injection
    copy = spec.copy
    group = "form"
    if flaw == "text_overflow":
        lede = clip_node(
            injection["clip_text"],
            palette.muted,
            palette.surface,
            injection["box_width_px"],
            node_id="flaw-target",
            align=group,
        )
    elif flaw == "low_contrast":
        lede = text_node(
            "p",
            copy["lede"],
            injection["authored_fg"],
            injection["authored_bg"],
            node_id="flaw-target",
            align=group,
            extra_style="font-size:16px;line-height:1.4",
        )
    else:
        lede = text_node(
            "p",
            copy["lede"],
            palette.muted,
            palette.surface,
            align=group,
            extra_style="font-size:16px;line-height:1.4",
        )
    if flaw == "small_tap_target":
        show = button(
            ">",
            palette.accent_text,
            palette.accent,
            node_id="flaw-target",
            size=(injection["width_px"], injection["height_px"]),
        )
    else:
        show = button(">", palette.accent_text, palette.accent)
    if flaw == "small_tap_target":
        show += companion_button(spec)
    submit_id = None
    submit_style = ""
    if flaw == "misalignment":
        submit_id = "flaw-target"
        submit_style = f"margin-left:{injection['offset_px']}px;width:calc(100% - {injection['offset_px']}px)"
    submit = button(
        copy["submit"],
        palette.accent_text,
        palette.accent,
        node_id=submit_id,
        block=True,
        extra_style=submit_style,
        align=group,
    )
    forgot = button(copy["forgot"], palette.text, palette.surface, ghost=True, block=True, align=group)
    split = (
        open_div(align=group, classes="split")
        + field(copy["password_ph"], palette.text, palette.bg, kind="password")
        + show
        + "</div>"
    )
    card = (
        '<div class="login-card">'
        + mark(copy["product"][:1], spec, align=group)
        + text_node("span", copy["product"], palette.text, palette.surface, align=group)
        + text_node("h1", copy["title"], palette.text, palette.surface, align=group)
        + contrast_decoy(spec)
        + lede
        + (
            text_node(
                "p",
                "Need help",
                palette.muted,
                palette.surface,
                extra_style="font-size:14px;line-height:1.4;" + shift_style(spec),
            )
            if shift_style(spec)
            else ""
        )
        + text_node("label", copy["email_label"], palette.text, palette.surface, align=group, extra_style="font-size:14px")
        + field(copy["email_ph"], palette.text, palette.bg, align=group)
        + text_node("label", copy["password_label"], palette.text, palette.surface, align=group, extra_style="font-size:14px")
        + split
        + submit
        + forgot
        + (companion_button(spec) if flaw == "none" else "")
        + "</div>"
    )
    return f'<div class="stage">{card}</div>'


def _settings(spec: Spec) -> str:
    palette = spec.palette
    flaw = spec.flaw_type
    injection = spec.injection
    copy = spec.copy
    panels = []
    index = 0
    for group in copy["groups"]:
        heading = text_node(
            "h2",
            group["heading"],
            palette.text,
            palette.surface,
            extra_style="font-size:14px;display:block;margin-bottom:8px",
        )
        rows = []
        for row in group["rows"]:
            row_id = None
            shift = ""
            if flaw == "misalignment" and index == 1:
                row_id = "flaw-target"
                shift = f"margin-left:{injection['offset_px']}px"
            if flaw == "low_contrast" and index == 1:
                label = text_node(
                    "span",
                    row["label"],
                    injection["authored_fg"],
                    injection["authored_bg"],
                    node_id="flaw-target",
                )
            else:
                label = text_node("span", row["label"], palette.text, palette.surface)
            if flaw == "text_overflow" and index == 1:
                value = clip_node(
                    injection["clip_text"],
                    palette.muted,
                    palette.surface,
                    injection["box_width_px"],
                    node_id="flaw-target",
                )
            else:
                value = text_node("span", row["value"], palette.muted, palette.surface)
            if flaw == "small_tap_target" and index == 1:
                action = button(
                    ">",
                    palette.accent_text,
                    palette.accent,
                    node_id="flaw-target",
                    size=(injection["width_px"], injection["height_px"]),
                )
            else:
                action = button(">", palette.accent_text, palette.accent)
            rows.append(
                open_div(align="settings", node_id=row_id, classes="row", extra_style=shift)
                + f'<div class="grow">{label}</div>{value}{action}</div>'
            )
            index += 1
        panels.append(f'<section class="panel">{heading}{"".join(rows)}</section>')
    return (
        '<div class="page">'
        + text_node("h1", copy["title"], palette.text, palette.bg, extra_style=shift_style(spec))
        + contrast_decoy(spec)
        + (companion_button(spec) if flaw in ("none", "small_tap_target") else "")
        + f'<div class="panels">{"".join(panels)}</div></div>'
    )
