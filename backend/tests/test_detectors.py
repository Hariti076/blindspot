import json
from pathlib import Path

from app.detectors import closest_passing_color, contrast_ratio, detect, primary_flaw, probe_from_ground_truth
from app.ssrf import SsrfError, check_url

ROOT = Path(__file__).resolve().parents[2]
TRUTH = ROOT / "data" / "ground_truth.jsonl"


def test_contrast_matches_recorded_ratios():
    checked = 0
    for line in TRUTH.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["flaw_type"] != "low_contrast":
            continue
        measured = row["measured_values"]
        ratio = contrast_ratio(tuple(measured["fg"]), tuple(measured["bg"]))
        assert abs(ratio - measured["ratio"]) < 0.001
        checked += 1
    assert checked == 54


def test_closest_color_clears_threshold():
    color, ratio = closest_passing_color((163, 159, 159), (254, 254, 254), 4.5)
    assert ratio >= 4.5
    assert color != (163, 159, 159)


def test_tap_and_overflow_thresholds():
    tap = detect({"controls": [{"text": "Go", "w": 32, "h": 32}], "nodes": [], "groups": [], "images": [], "fields": []})
    assert tap[0].type == "small_tap_target"
    passing = detect({"controls": [{"text": "Go", "w": 44, "h": 44}], "nodes": [], "groups": [], "images": [], "fields": []})
    assert passing == []
    clipped = detect(
        {
            "nodes": [
                {
                    "text": "Professional workspace",
                    "fg": [10, 7, 20],
                    "bg": [255, 255, 255],
                    "font_size": 16,
                    "font_weight": 400,
                    "scroll_w": 211,
                    "client_w": 115,
                    "scroll_h": 24,
                    "client_h": 24,
                }
            ],
            "controls": [],
            "groups": [],
            "images": [],
            "fields": [],
        }
    )
    assert clipped[0].type == "text_overflow"
    assert len(clipped[0].fixes) >= 2


def test_detectors_match_ground_truth():
    matched = 0
    total = 0
    for line in TRUTH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        found = primary_flaw(detect(probe_from_ground_truth(row)))
        total += 1
        if found == row["flaw_type"]:
            matched += 1
    assert total == 270
    assert matched == 270


def test_ssrf_blocklist():
    blocked = [
        "file:///etc/passwd",
        "http://127.0.0.1/",
        "http://localhost/admin",
        "http://10.0.0.5/",
        "http://192.168.1.9/",
        "http://169.254.169.254/latest",
        "http://[::1]/",
        "http://0.0.0.0/",
        "http://user:pass@example.com/",
        "ftp://example.com/",
        "http://2130706433/",
    ]
    for url in blocked:
        try:
            check_url(url)
        except SsrfError:
            continue
        raise AssertionError(url)
