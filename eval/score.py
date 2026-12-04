"""Accuracy from saved replies. The gold answer is the measured task answer."""

from __future__ import annotations

from eval.parse import answers_match, parse_reply

FLAWS = ("low_contrast", "misalignment", "small_tap_target", "text_overflow", "none")
DIFFICULTIES = ("easy", "medium", "hard")
MOST_MISSED_LIMIT = 15


def _bucket() -> dict:
    return {"correct": 0, "total": 0, "accuracy": 0.0}


def _add(bucket: dict, correct: bool) -> None:
    bucket["total"] += 1
    if correct:
        bucket["correct"] += 1
    total = bucket["total"]
    bucket["accuracy"] = round(bucket["correct"] / total, 4) if total else 0.0


def score_models(tasks: list[dict], replies_by_model: dict[str, dict[str, dict]]) -> dict:
    """Score models that answered every task.

    replies_by_model[model][task_id] is {"raw": str, "error": str | None}.
    """
    task_ids = [task["id"] for task in tasks]
    expected = set(task_ids)
    complete = []
    skipped = []
    for model, replies in replies_by_model.items():
        missing = [task_id for task_id in expected if task_id not in replies or replies[task_id].get("error")]
        if not missing:
            complete.append(model)
        else:
            skipped.append({"model": model, "answered": len(expected) - len(missing), "total": len(expected)})
    if len(complete) < 2:
        detail = ", ".join(f"{item['model']} {item['answered']}/{item['total']}" for item in skipped) or "none saved"
        raise RuntimeError(f"need answers from at least 2 models before writing results ({detail})")

    summary = {}
    per_task = []
    for model in complete:
        summary[model] = {
            "correct": 0,
            "total": 0,
            "accuracy": 0.0,
            "by_flaw": {flaw: _bucket() for flaw in FLAWS},
            "by_difficulty": {difficulty: _bucket() for difficulty in DIFFICULTIES},
        }

    for task in tasks:
        predictions = {}
        correct_models = 0
        for model in complete:
            raw = replies_by_model[model][task["id"]].get("raw") or ""
            parsed_ok, parsed = parse_reply(task, raw)
            correct = answers_match(task, parsed)
            if correct:
                correct_models += 1
            predictions[model] = {
                "raw": raw,
                "parsed": parsed if parsed_ok else None,
                "correct": correct,
            }
            _add(summary[model], correct)
            _add(summary[model]["by_flaw"][task["flaw_type"]], correct)
            _add(summary[model]["by_difficulty"][task["difficulty"]], correct)
        per_task.append(
            {
                "id": task["id"],
                "image": task["image"],
                "flaw_type": task["flaw_type"],
                "difficulty": task["difficulty"],
                "format": task["format"],
                "question": task["question"],
                "answer": task["answer"],
                "correct_models": correct_models,
                "predictions": predictions,
            }
        )

    missed = [row for row in per_task if row["correct_models"] < len(complete)]
    missed.sort(key=lambda row: (row["correct_models"], row["id"]))
    return {
        "task_count": len(tasks),
        "models": complete,
        "skipped_models": skipped,
        "summary": summary,
        "most_missed": missed[:MOST_MISSED_LIMIT],
        "tasks": per_task,
    }
