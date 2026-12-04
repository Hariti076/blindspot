"""Question templates. Every answer is taken from a measured page, not from injection intent."""

from __future__ import annotations

import hashlib
import random

FORMATS = ("yes_no", "integer", "multiple_choice")

YES_NO = (
    "Does this screen contain a design or accessibility flaw? "
    "Count a flaw only when text is below 4.5:1 contrast, an item is offset by 20 pixels or more "
    "from its aligned group, a control is smaller than 44 by 44 pixels, or text is clipped by its box."
)

COUNT = (
    "How many design or accessibility flaws are in this screen? "
    "Count text below 4.5:1 contrast, an item offset by 20 pixels or more from its aligned group, "
    "a control smaller than 44 by 44 pixels, and text clipped by its box. Count each flaw once."
)

IDENTITY = "What is the design or accessibility flaw in this screen?"

IDENTITY_OPTIONS = [
    "Text is below 4.5:1 contrast",
    "An item is offset by 20 pixels or more",
    "A control is smaller than 44 by 44 pixels",
    "Text is clipped by its box",
    "There is no flaw",
]

IDENTITY_ANSWER = {
    "low_contrast": IDENTITY_OPTIONS[0],
    "misalignment": IDENTITY_OPTIONS[1],
    "small_tap_target": IDENTITY_OPTIONS[2],
    "text_overflow": IDENTITY_OPTIONS[3],
    "none": IDENTITY_OPTIONS[4],
}

WHICH = {
    "low_contrast": "Which text is below a 4.5:1 contrast ratio?",
    "misalignment": "Which item is offset by 20 pixels or more from its aligned group?",
    "small_tap_target": "Which control is smaller than 44 by 44 pixels?",
    "text_overflow": "Which text is clipped by its box?",
}


def format_for(task_id: str) -> str:
    digest = hashlib.sha256(task_id.encode()).hexdigest()
    return FORMATS[int(digest[:8], 16) % 3]


def build_task(row: dict) -> dict:
    flaw = row["flaw_type"]
    measured = {key: value for key, value in row["measured_values"].items() if key != "labels"}
    kind = format_for(row["id"])
    if kind == "yes_no":
        question = YES_NO
        options = ["yes", "no"]
        answer: str | int = "no" if flaw == "none" else "yes"
    elif kind == "integer":
        question = COUNT
        options = None
        answer = 0 if flaw == "none" else 1
    else:
        which = None if flaw == "none" else _which_item(row)
        if which is None:
            question = IDENTITY
            options = list(IDENTITY_OPTIONS)
            answer = IDENTITY_ANSWER[flaw]
            random.Random(row["id"]).shuffle(options)
        else:
            question, options, answer = which
    if kind != "integer" and answer not in options:
        raise RuntimeError(f"{row['id']} answer {answer!r} is not one of the options")
    if measured.get("flaw_type") != flaw:
        raise RuntimeError(f"{row['id']} measured flaw does not match the page")
    if flaw == "none" and row["answer"].get("has_flaw") is not False:
        raise RuntimeError(f"{row['id']} clean page has no measured pass")
    task = {
        "id": row["id"],
        "image": row["image"],
        "question": question,
        "options": options,
        "answer": answer,
        "flaw_type": flaw,
        "difficulty": row["difficulty"],
        "measured_values": measured,
        "format": kind,
    }
    return task


def _which_item(row: dict) -> tuple[str, list[str], str] | None:
    """Multiple choice over on-screen strings. Falls back when the label is not unique."""
    measured = row["measured_values"]
    target = " ".join((measured.get("target_text") or "").split())
    labels = measured.get("labels") or []
    if not target or len(target) > 32:
        return None
    if sum(1 for label in labels if label == target) != 1:
        return None
    others: list[str] = []
    for label in labels:
        if label == target or label in others or len(label) > 32:
            continue
        others.append(label)
        if len(others) == 3:
            break
    if len(others) < 3:
        return None
    options = others + [target]
    random.Random(row["id"]).shuffle(options)
    return WHICH[row["flaw_type"]], options, target
