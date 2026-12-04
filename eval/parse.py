"""Fixed prompt and strict answer parsing.

A reply counts only when it is the answer alone. Extra words are a parse failure.
"""

from __future__ import annotations

import re


def build_prompt(task: dict) -> str:
    lines = [
        "Look at the screenshot and answer the question. Use only what is visible.",
        "Reply with the answer alone. Do not explain.",
        "",
        task["question"],
    ]
    if task["format"] == "integer":
        lines.extend(["", "Reply with one integer and nothing else."])
    else:
        lines.extend(["", "Reply with one of these options, copied exactly:"])
        for option in task["options"]:
            lines.append(str(option))
    return "\n".join(lines)


def parse_reply(task: dict, raw: str) -> tuple[bool, object | None]:
    """Return (parsed_ok, value). value is None when the reply is not strict."""
    text = (raw or "").strip()
    kind = task["format"]
    if kind == "integer":
        if re.fullmatch(r"-?\d+", text):
            return True, int(text)
        return False, None
    if kind == "yes_no":
        lowered = text.lower()
        if lowered in ("yes", "no"):
            return True, lowered
        return False, None
    if kind == "multiple_choice":
        options = [str(option) for option in task["options"]]
        if text in options:
            return True, text
        return False, None
    return False, None


def answers_match(task: dict, parsed: object | None) -> bool:
    if parsed is None:
        return False
    gold = task["answer"]
    if task["format"] == "yes_no":
        return parsed == str(gold).strip().lower()
    return parsed == gold
