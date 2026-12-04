"""Export a folder of images plus a CSV, and import answers pasted from chat UIs."""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

from eval.parse import build_prompt, parse_reply


def export_packet(tasks: list[dict], root: Path) -> tuple[Path, Path]:
    image_dir = root / "data" / "manual" / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    template_path = root / "data" / "manual" / "template.csv"
    prompt_path = root / "data" / "manual" / "README.txt"
    for task in tasks:
        source = root / task["image"]
        target = image_dir / f"{task['id']}.png"
        if not source.is_file():
            raise FileNotFoundError(f"missing {task['image']}")
        if not target.is_file() or target.stat().st_size != source.stat().st_size:
            shutil.copy2(source, target)
    with template_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["id", "image", "question", "options", "answer"])
        writer.writeheader()
        for task in tasks:
            options = task["options"] or []
            writer.writerow(
                {
                    "id": task["id"],
                    "image": f"data/manual/images/{task['id']}.png",
                    "question": task["question"],
                    "options": " || ".join(str(option) for option in options),
                    "answer": "",
                }
            )
    prompt_path.write_text(
        "\n".join(
            [
                "Blindspot manual eval",
                "",
                "Each PNG is one task. Paste the screenshot into a chat model with the question from template.csv.",
                "Ask for the answer alone. Copy that reply into the answer column of a copy of template.csv.",
                "The reply must be the answer by itself: an integer, yes or no, or one option copied exactly.",
                "Then import one filled file per model:",
                "",
                '  python -m eval import --model "ChatGPT" --file filled-chatgpt.csv',
                '  python -m eval import --model "Claude" --file filled-claude.csv',
                "  python -m eval score",
                "",
                "A paste file also works. Use one block per task:",
                "",
                "  id: pricing-low_contrast-easy-desktop-0001",
                "  1",
                "",
                "Blank answers are not filled in by the scorer.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return template_path, image_dir


def export_batches(
    tasks: list[dict],
    root: Path,
    batch_size: int,
) -> dict:
    """Copy a subset into batch folders of short image names and write the paste files.

    `tasks` is already the seeded subset, in subset order. Short ids follow that
    order: t01, t02, ...
    """
    if batch_size < 1:
        raise ValueError("batch size must be at least 1")
    manual_dir = root / "data" / "manual"
    manual_dir.mkdir(parents=True, exist_ok=True)
    for old in manual_dir.glob("batch_*"):
        if old.is_dir():
            shutil.rmtree(old)
        elif old.is_file():
            old.unlink()
    batches: list[list[tuple[str, dict]]] = []
    numbered = [(f"t{index:02d}", task) for index, task in enumerate(tasks, start=1)]
    for start in range(0, len(numbered), batch_size):
        batches.append(numbered[start : start + batch_size])
    paste_parts: list[str] = []
    for batch_index, batch in enumerate(batches, start=1):
        folder = manual_dir / f"batch_{batch_index:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        lines = [f"data/manual/batch_{batch_index:02d}", ""]
        for short_id, task in batch:
            source = root / task["image"]
            if not source.is_file():
                raise FileNotFoundError(f"missing {task['image']}")
            shutil.copy2(source, folder / f"{short_id}.png")
            lines.append(f"{short_id}.png")
            lines.append(build_prompt(task))
            lines.append("")
        text = "\n".join(lines).rstrip() + "\n"
        (manual_dir / f"batch_{batch_index:02d}.txt").write_text(text, encoding="utf-8")
        paste_parts.append(text.rstrip())
    template_path = manual_dir / "answers_TEMPLATE.csv"
    with template_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["task_id", "short_id", "model", "answer"])
        writer.writeheader()
        for short_id, task in numbered:
            writer.writerow({"task_id": task["id"], "short_id": short_id, "model": "", "answer": ""})
    prompt_path = manual_dir / "prompt.txt"
    prompt_path.write_text(_manual_prompt(len(batches), batch_size), encoding="utf-8")
    return {
        "template": template_path,
        "prompt": prompt_path,
        "batch_count": len(batches),
        "paste": "\n".join(paste_parts) + ("\n" if paste_parts else ""),
    }


def _manual_prompt(batch_count: int, batch_size: int) -> str:
    return (
        "\n".join(
            [
                "Blindspot manual eval",
                "",
                "Each PNG is one screenshot. Paste the image into the chat with the question under it.",
                "The question and the allowed options are printed for each batch, and saved beside the images.",
                f"Batches: {batch_count}, up to {batch_size} images each, named t01.png, t02.png, and so on.",
                "",
                "Reply with the answer alone. An integer is one integer. yes and no are the words yes or no.",
                "A multiple choice reply is one option copied exactly.",
                "",
                "Copy each reply into a copy of answers_TEMPLATE.csv. Columns are task_id, short_id, model, answer.",
                "Leave model blank or set it to the name you will pass to import.",
                "",
                "  python -m eval manual import --model chatgpt-free --file data/manual/answers_chatgpt.csv",
                "  python -m eval score",
                "",
                "Blank cells and replies that are not an allowed answer are flagged and left unscored.",
            ]
        )
        + "\n"
    )


def validate_manual_csv(path: Path, tasks: list[dict], short_ids: dict[str, str] | None, model: str) -> dict:
    """Check a filled answers CSV. Valid rows use the API reply shape.

    Blanks, typos, unknown ids, and short-id mismatches are flagged and omitted.
    """
    text = path.read_text(encoding="utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    fieldnames = [(name or "").strip() for name in (reader.fieldnames or [])]
    required = ("task_id", "short_id", "model", "answer")
    if any(name not in fieldnames for name in required):
        raise ValueError("CSV needs task_id, short_id, model, and answer columns")
    by_id = {task["id"]: task for task in tasks}
    flags: list[dict] = []
    rows: list[dict] = []
    seen: set[str] = set()
    for raw_row in reader:
        row = {(key or "").strip(): (value or "").strip() for key, value in raw_row.items()}
        task_id = row["task_id"]
        short_id = row["short_id"].removesuffix(".png")
        answer = row["answer"]
        if not task_id and not answer:
            continue
        if task_id in seen:
            flags.append({"kind": "duplicate", "task_id": task_id, "short_id": short_id, "detail": "repeated task_id"})
            continue
        seen.add(task_id)
        task = by_id.get(task_id)
        if task is None:
            flags.append({"kind": "unknown", "task_id": task_id, "short_id": short_id, "detail": "unknown task_id"})
            continue
        expected_short = (short_ids or {}).get(task_id)
        if expected_short and short_id and short_id != expected_short:
            flags.append(
                {
                    "kind": "short_id",
                    "task_id": task_id,
                    "short_id": short_id,
                    "detail": f"short_id is {expected_short}",
                }
            )
            continue
        filled_model = row["model"]
        if filled_model and filled_model != model:
            flags.append(
                {
                    "kind": "model",
                    "task_id": task_id,
                    "short_id": expected_short or short_id,
                    "detail": f"model column is {filled_model}",
                }
            )
            continue
        if answer == "":
            flags.append({"kind": "blank", "task_id": task_id, "short_id": expected_short or short_id, "detail": "blank answer"})
            continue
        parsed_ok, _parsed = parse_reply(task, answer)
        if not parsed_ok:
            flags.append(
                {
                    "kind": "invalid",
                    "task_id": task_id,
                    "short_id": expected_short or short_id,
                    "detail": _allowed_detail(task),
                }
            )
            continue
        rows.append({"id": task_id, "model": model, "raw": answer})
    expected_ids = list(short_ids) if short_ids else [task["id"] for task in tasks]
    for task_id in expected_ids:
        if task_id not in seen:
            flags.append(
                {
                    "kind": "missing",
                    "task_id": task_id,
                    "short_id": (short_ids or {}).get(task_id, ""),
                    "detail": "no row for this task",
                }
            )
    return {"rows": rows, "flags": flags}


def _allowed_detail(task: dict) -> str:
    if task["format"] == "integer":
        return "answer must be one integer"
    options = task.get("options") or []
    return "allowed: " + ", ".join(str(option) for option in options)


def read_answer_file(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    sample = text.lstrip()
    if path.suffix.lower() == ".csv" or sample.startswith("id,"):
        return _read_csv(text)
    return _read_paste(text)


def _read_csv(text: str) -> dict[str, str]:
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames is None or "id" not in reader.fieldnames or "answer" not in reader.fieldnames:
        raise ValueError("CSV needs id and answer columns")
    found = {}
    for row in reader:
        ident = (row.get("id") or "").strip()
        if not ident:
            continue
        found[ident] = (row.get("answer") or "").strip()
    return found


def _read_paste(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    current: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lowered = stripped.lower()
        if lowered.startswith("id:"):
            current = stripped.split(":", 1)[1].strip()
            found.setdefault(current, "")
            continue
        if lowered.startswith("answer:"):
            if current is None:
                raise ValueError("answer appears before an id")
            found[current] = stripped.split(":", 1)[1].strip()
            current = None
            continue
        if "\t" in stripped:
            ident, answer = stripped.split("\t", 1)
            found[ident.strip()] = answer.strip()
            current = None
            continue
        if current is not None and found.get(current, "") == "":
            found[current] = stripped
            current = None
            continue
        raise ValueError(f"unreadable paste line: {stripped[:80]}")
    return found
