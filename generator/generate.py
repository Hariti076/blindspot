"""Generate Blindspot pages at easy, medium, and hard severity."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

from generator.contrast import color_for_ratio, parse_hex, rgb_hex, sanity
from generator.copytext import dashboard_copy, login_copy, pricing_copy, settings_copy
from generator.difficulty import (
    DECOY_CONTRAST,
    DECOY_SHIFT_PX,
    DECOY_TAP_PX,
    DIFFICULTIES,
    SEVERITY,
    clip_text,
)
from generator.pages import render_html
from generator.palette import Palette, build_palette, fuzz_palettes
from generator.spec import Spec

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "generator" / "fonts"
RAW_DIR = ROOT / "data" / "raw"
MANIFEST_PATH = ROOT / "data" / "manifest.jsonl"

TEMPLATES = ("pricing", "dashboard", "login", "settings")
FLAWS = ("low_contrast", "misalignment", "small_tap_target", "text_overflow", "none")
VIEWPORTS = {"desktop": (1280, 800), "mobile": (390, 844)}
FONTS = (
    {"name": "Inter", "file": "Inter.ttf"},
    {"name": "Source Sans 3", "file": "SourceSans3.ttf"},
    {"name": "IBM Plex Mono", "file": "IBMPlexMono.ttf"},
    {"name": "Source Serif 4", "file": "SourceSerif4.ttf"},
)
def _child_seed(master: int, template: str, flaw: str, difficulty: str, viewport: str) -> int:
    raw = f"{master}|{template}|{flaw}|{difficulty}|{viewport}"
    digest = hashlib.sha256(raw.encode()).hexdigest()
    return int(digest[:8], 16)


def _font_face(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    signature = data[:4]
    if signature == b"wOF2":
        font_format = "woff2"
    elif signature == b"wOFF":
        font_format = "woff"
    elif signature == b"OTTO":
        font_format = "opentype"
    elif signature in (b"\x00\x01\x00\x00", b"true", b"typ1"):
        font_format = "truetype"
    else:
        raise RuntimeError(f"{path.name} is not a font file")
    weight = "100 900" if b"fvar" in data else "400"
    return font_format, weight


def _load_fonts() -> list[dict]:
    loaded = []
    missing = []
    for font in FONTS:
        path = FONT_DIR / font["file"]
        if not path.is_file():
            missing.append(font["file"])
            continue
        font_format, weight = _font_face(path)
        loaded.append({**font, "format": font_format, "weight": weight})
    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(f"missing font files in generator/fonts: {joined}")
    return loaded


def _decoys(flaw: str, difficulty: str, palette: Palette) -> dict:
    if difficulty != "hard":
        return {}
    color, _ratio = color_for_ratio(
        parse_hex(palette.text),
        parse_hex(palette.surface),
        DECOY_CONTRAST["target"],
        DECOY_CONTRAST["low"],
        DECOY_CONTRAST["high"],
    )
    decoys = {
        "contrast": {"fg": rgb_hex(color), "bg": palette.surface, "text": "Draft"},
        "shift_px": DECOY_SHIFT_PX,
    }
    if flaw in ("small_tap_target", "none"):
        decoys["companion_px"] = DECOY_TAP_PX
    return decoys


def _injection(flaw: str, difficulty: str, palette: Palette, template: str, fallback_clip: str) -> dict:
    severity = SEVERITY[difficulty]
    decoys = _decoys(flaw, difficulty, palette)
    if flaw == "none":
        return {"target_id": None, "decoys": decoys}
    if flaw == "low_contrast":
        color, _ratio = color_for_ratio(
            parse_hex(palette.text),
            parse_hex(palette.surface),
            severity["contrast_target"],
            severity["contrast_low"],
            severity["contrast_high"],
        )
        return {
            "target_id": "flaw-target",
            "authored_fg": rgb_hex(color),
            "authored_bg": palette.surface,
            "target_ratio": severity["contrast_target"],
            "decoys": decoys,
        }
    if flaw == "misalignment":
        return {
            "target_id": "flaw-target",
            "offset_px": severity["offset_px"],
            "axis": "x",
            "decoys": decoys,
        }
    if flaw == "small_tap_target":
        size = severity["tap_px"]
        return {
            "target_id": "flaw-target",
            "width_px": size,
            "height_px": size,
            "decoys": decoys,
        }
    if flaw == "text_overflow":
        return {
            "target_id": "flaw-target",
            "box_width_px": 80,
            "overflow_px": severity["overflow_px"],
            "clip_text": clip_text(template, difficulty, fallback_clip),
            "white_space": "nowrap",
            "overflow": "hidden",
            "decoys": decoys,
        }
    raise RuntimeError(f"unknown flaw {flaw}")


def _copy_for(template: str, rng: random.Random, palette: Palette) -> dict:
    if template == "pricing":
        return pricing_copy(rng)
    if template == "dashboard":
        return dashboard_copy(rng)
    if template == "login":
        return login_copy(rng)
    if template == "settings":
        return settings_copy(rng, palette.mode)
    raise RuntimeError(f"unknown template {template}")


def _one_spec(
    seed: int,
    template: str,
    flaw: str,
    difficulty: str,
    viewport: str,
    fonts: list[dict],
    only: str,
) -> Spec | None:
    width, height = VIEWPORTS[viewport]
    ident = f"{template}-{flaw}-{difficulty}-{viewport}-{seed:04d}"
    if only and only not in ident:
        return None
    child = _child_seed(seed, template, flaw, difficulty, viewport)
    rng = random.Random(child)
    palette = build_palette(rng)
    font = rng.choice(fonts)
    copy = _copy_for(template, rng, palette)
    fallback_key = {
        "pricing": "overflow_plan",
        "dashboard": "overflow_row",
        "login": "overflow_lede",
        "settings": "overflow_email",
    }[template]
    fallback = copy[fallback_key]
    return Spec(
        id=ident,
        template=template,
        flaw_type=flaw,
        difficulty=difficulty,
        viewport=viewport,
        width=width,
        height=height,
        seed=seed,
        child_seed=child,
        font_name=font["name"],
        font_file=font["file"],
        font_format=font["format"],
        font_weight=font["weight"],
        palette=palette,
        space=rng.choice((8, 10, 12)),
        pad=rng.choice((14, 16, 18)),
        copy=copy,
        injection=_injection(flaw, difficulty, palette, template, fallback),
    )


def build_specs(
    seed: int,
    only: str,
    fonts: list[dict],
    difficulties: tuple[str, ...] = DIFFICULTIES,
) -> list[Spec]:
    specs = []
    for template in TEMPLATES:
        for flaw in FLAWS:
            for difficulty in difficulties:
                for viewport in VIEWPORTS:
                    spec = _one_spec(seed, template, flaw, difficulty, viewport, fonts, only)
                    if spec is not None:
                        specs.append(spec)
    return specs


def full_specs(fonts: list[dict], only: str = "") -> list[Spec]:
    """Two full passes plus two extra pages per flaw and difficulty. 270 pages."""
    specs = []
    for seed in (1, 2):
        specs.extend(build_specs(seed, only, fonts))
    slot = 0
    for flaw in FLAWS:
        for difficulty in DIFFICULTIES:
            for _extra in range(2):
                template = TEMPLATES[slot % len(TEMPLATES)]
                viewport = ("desktop", "mobile")[slot % 2]
                spec = _one_spec(3, template, flaw, difficulty, viewport, fonts, only)
                if spec is not None:
                    specs.append(spec)
                slot += 1
    return specs


def smoke_specs(fonts: list[dict]) -> list[Spec]:
    """20 pages that cover every flaw and every difficulty before the full run."""
    specs = []
    slot = 0
    pairs = [(flaw, difficulty) for flaw in FLAWS for difficulty in DIFFICULTIES]
    pairs.extend((flaw, DIFFICULTIES[index % 3]) for index, flaw in enumerate(FLAWS))
    for index, (flaw, difficulty) in enumerate(pairs):
        template = TEMPLATES[slot % len(TEMPLATES)]
        viewport = ("desktop", "mobile")[slot % 2]
        seed = 1 if index < 15 else 2
        spec = _one_spec(seed, template, flaw, difficulty, viewport, fonts, "")
        if spec is None:
            raise RuntimeError("smoke spec was filtered out")
        specs.append(spec)
        slot += 1
    return specs


def _clean() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.unlink(missing_ok=True)
    for name in ("ground_truth.jsonl", "validation_report.json", "tasks.jsonl"):
        (ROOT / "data" / name).unlink(missing_ok=True)
    for path in RAW_DIR.iterdir():
        if path.suffix in {".png", ".html", ".json"}:
            path.unlink()


def _record(spec: Spec) -> dict:
    palette = spec.palette
    return {
        "id": spec.id,
        "template": spec.template,
        "viewport": spec.viewport,
        "width": spec.width,
        "height": spec.height,
        "seed": spec.seed,
        "child_seed": spec.child_seed,
        "flaw_type": spec.flaw_type,
        "difficulty": spec.difficulty,
        "font": spec.font_name,
        "spacing_px": spec.space,
        "padding_px": spec.pad,
        "palette": {
            "mode": palette.mode,
            "bg": palette.bg,
            "surface": palette.surface,
            "text": palette.text,
            "muted": palette.muted,
            "accent": palette.accent,
            "accent_text": palette.accent_text,
            "border": palette.border,
        },
        "png": f"data/raw/{spec.id}.png",
        "html": f"data/raw/{spec.id}.html",
        "injection": spec.injection,
    }


def run(only: str, smoke: bool) -> int:
    sanity()
    fuzz_palettes()
    fonts = _load_fonts()
    specs = smoke_specs(fonts) if smoke else full_specs(fonts, only)
    if not specs:
        print("no images matched", file=sys.stderr)
        return 1
    _clean()
    html_paths = {}
    png_paths = {}
    for spec in specs:
        html_path = RAW_DIR / f"{spec.id}.html"
        html_path.write_text(render_html(spec), encoding="utf-8")
        html_paths[spec.id] = html_path
        png_paths[spec.id] = RAW_DIR / f"{spec.id}.png"
    label = "smoke" if smoke else "full"
    print(f"Blindspot generator  {label}  {len(specs)} images")
    print("Self-check measures the live DOM and blocks the manifest if a page is wrong.")
    print("It is not the reference answer.")
    from generator.render import render_all

    results = render_all(specs, html_paths, png_paths)
    failed = 0
    total_bytes = 0
    for result in results:
        spec = result.spec
        total_bytes += result.png_bytes
        status = "OK  " if result.check.ok else "FAIL"
        print(
            f"{status} {spec.id:<46} {spec.difficulty:<6} {spec.palette.mode:<5} "
            f"{spec.font_name:<16} {result.check.summary}"
        )
        if not result.check.ok:
            failed += 1
            for error in result.check.errors:
                print(f"     {error}")
    print()
    if failed:
        print(f"{len(results) - failed} passed, {failed} failed. Manifest not written.")
        return 1
    with MANIFEST_PATH.open("w", encoding="utf-8") as handle:
        for spec in specs:
            handle.write(json.dumps(_record(spec), separators=(",", ":")) + "\n")
    print(f"{len(results)} passed, 0 failed")
    print(f"png {len(results)}  html {len(results)}  {total_bytes / 1_000_000:.2f} MB")
    print(f"manifest {MANIFEST_PATH.relative_to(ROOT).as_posix()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Blindspot pages and screenshots.")
    parser.add_argument("--smoke", action="store_true", help="render 20 pages covering every flaw and difficulty")
    parser.add_argument("--only", default="", help="render ids containing this substring")
    args = parser.parse_args(argv)
    return run(args.only, args.smoke)
