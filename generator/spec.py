from __future__ import annotations

from dataclasses import dataclass

from generator.palette import Palette


@dataclass
class Spec:
    id: str
    template: str
    flaw_type: str
    difficulty: str
    viewport: str
    width: int
    height: int
    seed: int
    child_seed: int
    font_name: str
    font_file: str
    font_format: str
    font_weight: str
    palette: Palette
    space: int
    pad: int
    copy: dict
    injection: dict
