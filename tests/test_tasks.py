"""Task questions stay tied to the measured answer."""

from generator.generate import _load_fonts, full_specs, smoke_specs
from generator.tasks import build_task


def _row(flaw: str, answer: dict, measured: dict, difficulty: str = "easy") -> dict:
    measured = {"flaw_type": flaw, **measured}
    return {
        "id": f"sample-{flaw}-{difficulty}-desktop-0001",
        "image": "data/raw/sample.png",
        "flaw_type": flaw,
        "difficulty": difficulty,
        "answer": answer,
        "measured_values": measured,
    }


def test_yes_no_integer_and_choice_follow_the_measurement():
    clean = _row("none", {"has_flaw": False}, {"has_flaw": False, "labels": ["Plans", "Studio"]})
    # Force each format by checking the builder against a row whose id hashes to that format.
    # The sample id is fixed, so just assert the answer agrees with the flaw.
    task = build_task(clean)
    if task["format"] == "yes_no":
        assert task["answer"] == "no"
    elif task["format"] == "integer":
        assert task["answer"] == 0
    else:
        assert task["answer"] == "There is no flaw"
        assert task["answer"] in task["options"]

    flawed = _row(
        "low_contrast",
        {"ratio": 2.6, "below_4_5": True},
        {"ratio": 2.6, "below_4_5": True, "target_text": "$18 / month", "labels": ["Starter", "Studio", "$18 / month", "Team"]},
    )
    task = build_task(flawed)
    assert task["measured_values"]["ratio"] == 2.6
    assert "labels" not in task["measured_values"]
    if task["format"] == "yes_no":
        assert task["answer"] == "yes"
    elif task["format"] == "integer":
        assert task["answer"] == 1
    else:
        assert task["answer"] in task["options"]


def test_full_set_is_balanced_and_smoke_covers_every_axis():
    fonts = _load_fonts()
    smoke = smoke_specs(fonts)
    assert len(smoke) == 20
    assert {spec.flaw_type for spec in smoke} == {"low_contrast", "misalignment", "small_tap_target", "text_overflow", "none"}
    assert {spec.difficulty for spec in smoke} == {"easy", "medium", "hard"}

    specs = full_specs(fonts)
    assert len(specs) >= 250
    counts = {}
    ids = set()
    for spec in specs:
        assert spec.id not in ids
        ids.add(spec.id)
        counts[(spec.flaw_type, spec.difficulty)] = counts.get((spec.flaw_type, spec.difficulty), 0) + 1
    assert len(counts) == 15
    assert min(counts.values()) == max(counts.values())
    assert min(counts.values()) >= 16
