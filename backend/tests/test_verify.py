from pathlib import Path

import pytest

from app.audit_routes import _render
from app.detectors import contrast_ratio, detect
from app.verify import inject_style, scope_fix_css, verification_label

ROOT = Path(__file__).resolve().parents[2]
PRICING = ROOT / "data" / "raw" / "pricing-low_contrast-easy-mobile-0001.html"


def test_verified_label_when_contrast_passes():
    issue = {"type": "low_contrast", "extra": {"mark": "n1"}}
    probe = {"nodes": [{"mark": "n1", "fg": [0, 0, 0], "bg": [255, 255, 255], "font_size": 16, "font_weight": 400}]}
    assert verification_label(issue, probe).startswith("Verified")


def test_not_verified_label_when_contrast_fails():
    issue = {"type": "low_contrast", "extra": {"mark": "n1"}}
    probe = {"nodes": [{"mark": "n1", "fg": [183, 183, 183], "bg": [255, 255, 255], "font_size": 16, "font_weight": 400}]}
    label = verification_label(issue, probe)
    assert label.startswith("Not verified")
    assert ":1" in label
    assert not label.startswith("Verified")


def _pricing_issue():
    html = PRICING.read_text(encoding="utf-8")
    probe, _shot, marked = _render(html, 390, 844)
    issue = next(item for item in detect(probe) if item.type == "low_contrast" and "$48 / month" in item.summary)
    return issue, marked


def test_pricing_low_contrast_fix_is_verified_above_4_5():
    issue, marked = _pricing_issue()
    assert issue.extra["ratio"] == pytest.approx(2.6, abs=0.05)
    css = next(fix.css for fix in issue.fixes if fix.id == "nearest")
    color = css.split(":")[1].strip().rstrip(";")
    assert contrast_ratio(_hex(color), tuple(issue.extra["bg"])) >= 4.5
    styled = inject_style(marked, scope_fix_css(css, issue.extra["mark"]))
    after, _shot, _html = _render(styled, 390, 844)
    label = verification_label(issue.dump(), after)
    assert label.startswith("Verified")
    node = next(item for item in after["nodes"] if item.get("mark") == issue.extra["mark"])
    assert contrast_ratio(tuple(node["fg"]), tuple(node["bg"])) >= 4.5


def test_pricing_low_contrast_failing_fix_is_not_verified():
    issue, marked = _pricing_issue()
    styled = inject_style(marked, scope_fix_css("color: #a39f9f;", issue.extra["mark"]))
    after, _shot, _html = _render(styled, 390, 844)
    label = verification_label(issue.dump(), after)
    assert label.startswith("Not verified")
    assert ":1" in label
    node = next(item for item in after["nodes"] if item.get("mark") == issue.extra["mark"])
    ratio = contrast_ratio(tuple(node["fg"]), tuple(node["bg"]))
    assert ratio < 4.5
    assert f"{ratio:.1f}:1" in label


def _hex(value: str) -> tuple[int, int, int]:
    text = value.strip().lstrip("#")
    return tuple(int(text[index : index + 2], 16) for index in (0, 2, 4))
