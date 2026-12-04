"""Severity bands for easy, medium, and hard pages.

Authoring uses these targets. Validation accepts a slightly wider measured band
so one channel of rounding does not reject a page.
"""

from __future__ import annotations

DIFFICULTIES = ("easy", "medium", "hard")

# contrast_low/high bound the color search. offset, tap, and overflow are what
# the injector aims at. overflow_max is the largest clip validation will accept.
SEVERITY = {
    "easy": {
        "contrast_target": 2.6,
        "contrast_low": 2.2,
        "contrast_high": 3.2,
        "offset_px": 28,
        "tap_px": 32,
        "overflow_px": 90,
        "overflow_min": 60,
        "overflow_max": 400,
    },
    "medium": {
        "contrast_target": 3.5,
        "contrast_low": 3.2,
        "contrast_high": 3.9,
        "offset_px": 22,
        "tap_px": 38,
        "overflow_px": 48,
        "overflow_min": 36,
        "overflow_max": 72,
    },
    "hard": {
        "contrast_target": 4.2,
        "contrast_low": 4.05,
        "contrast_high": 4.42,
        "offset_px": 21,
        "tap_px": 42,
        "overflow_px": 28,
        "overflow_min": 24,
        "overflow_max": 42,
    },
}

# A hard decoy sits just on the passing side of 4.5:1.
DECOY_CONTRAST = {"target": 4.8, "low": 4.65, "high": 5.0}
DECOY_SHIFT_PX = 10
DECOY_TAP_PX = 48

# Short enough that a near-threshold clip still fits the narrowest mobile row.
CLIP_TEXT = {
    "pricing": {
        "easy": "Professional workspace",
        "medium": "Professional plan",
        "hard": "Professional",
    },
    "dashboard": {
        "easy": "International transfer",
        "medium": "International wire",
        "hard": "International",
    },
    "login": {
        "easy": "Use your work email to continue today please",
        "medium": "Use your work email today",
        "hard": "Use your work email",
    },
    "settings": {
        "easy": "",
        "medium": "operations.desk",
        "hard": "operations",
    },
}


def clip_text(template: str, difficulty: str, fallback: str) -> str:
    authored = CLIP_TEXT[template][difficulty]
    return authored or fallback


def band_errors(flaw: str, difficulty: str, answer: dict) -> list[str]:
    """Reject a measured answer that landed outside its difficulty."""
    band = SEVERITY[difficulty]
    if flaw == "none":
        if answer.get("has_flaw") is not False:
            return ["clean page measured a flaw"]
        return []
    if flaw == "low_contrast":
        ratio = answer["ratio"]
        low = band["contrast_low"] - 0.08
        high = min(4.49, band["contrast_high"] + 0.08)
        if not low <= ratio <= high:
            return [f"contrast {ratio} is outside the {difficulty} band {low:.2f}-{high:.2f}"]
        return []
    if flaw == "misalignment":
        offset = abs(answer["offset_px"])
        if abs(offset - band["offset_px"]) > 1.5:
            return [f"offset {answer['offset_px']}px is outside the {difficulty} target {band['offset_px']}px"]
        return []
    if flaw == "small_tap_target":
        if abs(answer["width_px"] - band["tap_px"]) > 1.5 or abs(answer["height_px"] - band["tap_px"]) > 1.5:
            return [
                f"target {answer['width_px']}x{answer['height_px']} is outside the {difficulty} size {band['tap_px']}"
            ]
        return []
    if flaw == "text_overflow":
        overflow = answer["overflow_px"]
        if not band["overflow_min"] <= overflow <= band["overflow_max"]:
            return [
                f"overflow {overflow}px is outside the {difficulty} band "
                f"{band['overflow_min']}-{band['overflow_max']}"
            ]
        return []
    return [f"unknown flaw {flaw}"]
