"""Each injector produces exactly one DOM-measured flaw of its own type."""

from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from generator.generate import _load_fonts, build_specs
from generator.measure import read_page, reference_answer
from generator.pages import render_html

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ("pricing", "dashboard", "login", "settings")
FLAWS = ("low_contrast", "misalignment", "small_tap_target", "text_overflow", "none")


def _with_font_files(html: str) -> str:
    font_dir = ROOT / "generator" / "fonts"
    return html.replace("../../generator/fonts/", font_dir.as_uri() + "/")


@pytest.fixture(scope="module")
def page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            device_scale_factor=1,
            color_scheme="light",
            reduced_motion="reduce",
        )
        tab = context.new_page()
        tab.set_default_timeout(15000)
        yield tab
        context.close()
        browser.close()


@pytest.fixture(scope="module")
def fonts():
    return _load_fonts()


@pytest.mark.parametrize("template", TEMPLATES)
@pytest.mark.parametrize("flaw", FLAWS)
def test_injector_has_one_measured_flaw(template, flaw, tmp_path, page, fonts):
    specs = build_specs(1, f"{template}-{flaw}-easy-desktop", fonts)
    matched = [spec for spec in specs if spec.template == template and spec.flaw_type == flaw and spec.viewport == "desktop"]
    assert len(matched) == 1
    spec = matched[0]
    html_path = tmp_path / f"{spec.id}.html"
    html_path.write_text(_with_font_files(render_html(spec)), encoding="utf-8")
    facts = reference_answer(read_page(page, html_path, spec.width, spec.height), flaw)
    assert facts["errors"] == []
    answer = facts["answer"]
    if flaw == "none":
        assert answer == {"has_flaw": False}
    elif flaw == "low_contrast":
        assert answer["below_4_5"] is True
        assert 2.0 <= answer["ratio"] < 4.5
    elif flaw == "misalignment":
        assert answer["axis"] == "x"
        assert abs(answer["offset_px"]) >= 20
    elif flaw == "small_tap_target":
        assert answer["below_44"] is True
        assert answer["width_px"] < 44
        assert answer["height_px"] < 44
    elif flaw == "text_overflow":
        assert answer["overflow_px"] >= 24


@pytest.mark.parametrize("flaw", ("low_contrast", "misalignment", "small_tap_target", "none"))
def test_hard_decoys_do_not_add_a_second_flaw(flaw, tmp_path, page, fonts):
    specs = build_specs(1, f"pricing-{flaw}-hard-desktop", fonts)
    matched = [spec for spec in specs if spec.difficulty == "hard" and spec.flaw_type == flaw]
    assert len(matched) == 1
    spec = matched[0]
    html_path = tmp_path / f"{spec.id}.html"
    html_path.write_text(_with_font_files(render_html(spec)), encoding="utf-8")
    facts = reference_answer(read_page(page, html_path, spec.width, spec.height), flaw)
    assert facts["errors"] == [], facts["errors"]
