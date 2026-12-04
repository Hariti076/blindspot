"""Manual batches use the same seeded subset the API limit uses, and score the same way."""

import json
from collections import Counter
from pathlib import Path

from eval.manual import export_batches, validate_manual_csv
from eval.score import score_models
from eval.subset import SUBSET_SEED, select_subset

ROOT = Path(__file__).resolve().parents[1]


def _load_tasks() -> list[dict]:
    rows = []
    for line in (ROOT / "data" / "tasks.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def test_subset_is_balanced_and_stable():
    tasks = _load_tasks()
    first = select_subset(tasks, 60, SUBSET_SEED)
    second = select_subset(tasks, 60, SUBSET_SEED)
    assert [task["id"] for task in first] == [task["id"] for task in second]
    assert len(first) == 60
    counts = Counter((task["flaw_type"], task["difficulty"]) for task in first)
    assert len(counts) == 15
    assert set(counts.values()) == {4}


def test_export_writes_short_names_and_paste_text(tmp_path: Path):
    tasks = [
        {
            "id": "pricing-low_contrast-easy-desktop-0001",
            "image": "data/raw/a.png",
            "question": "How many flaws?",
            "options": None,
            "answer": 1,
            "flaw_type": "low_contrast",
            "difficulty": "easy",
            "format": "integer",
        },
        {
            "id": "login-none-hard-mobile-0001",
            "image": "data/raw/b.png",
            "question": "Is there a flaw?",
            "options": ["yes", "no"],
            "answer": "no",
            "flaw_type": "none",
            "difficulty": "hard",
            "format": "yes_no",
        },
        {
            "id": "settings-text_overflow-medium-desktop-0001",
            "image": "data/raw/c.png",
            "question": "Which flaw?",
            "options": ["Text is clipped by its box", "There is no flaw"],
            "answer": "Text is clipped by its box",
            "flaw_type": "text_overflow",
            "difficulty": "medium",
            "format": "multiple_choice",
        },
    ]
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    for name in ("a.png", "b.png", "c.png"):
        (raw / name).write_bytes(name.encode("ascii"))
    written = export_batches(tasks, tmp_path, batch_size=2)
    assert (tmp_path / "data" / "manual" / "batch_01" / "t01.png").read_bytes() == b"a.png"
    assert (tmp_path / "data" / "manual" / "batch_02" / "t03.png").is_file()
    template = (tmp_path / "data" / "manual" / "answers_TEMPLATE.csv").read_text(encoding="utf-8")
    assert template.splitlines()[0] == "task_id,short_id,model,answer"
    assert "t01" in template and "t02" in template
    assert (tmp_path / "data" / "manual" / "prompt.txt").is_file()
    assert "t01.png" in written["paste"]
    assert "How many flaws?" in written["paste"]
    assert "Text is clipped by its box" in written["paste"]
    assert "data/manual/batch_02" in written["paste"]


def test_import_flags_blanks_and_typos_and_scores_like_api():
    tasks = [
        {
            "id": "a",
            "image": "data/raw/a.png",
            "question": "How many flaws?",
            "options": None,
            "answer": 1,
            "flaw_type": "low_contrast",
            "difficulty": "easy",
            "format": "integer",
        },
        {
            "id": "b",
            "image": "data/raw/b.png",
            "question": "Is there a flaw?",
            "options": ["yes", "no"],
            "answer": "no",
            "flaw_type": "none",
            "difficulty": "hard",
            "format": "yes_no",
        },
    ]
    folder = Path(__file__).resolve().parent
    csv_path = folder / "_answers_sample.csv"
    csv_path.write_text(
        "task_id,short_id,model,answer\n"
        "a,t01,chatgpt-free,1\n"
        "b,t02,chatgpt-free,yess\n",
        encoding="utf-8",
    )
    try:
        checked = validate_manual_csv(csv_path, tasks, {"a": "t01", "b": "t02"}, "chatgpt-free")
    finally:
        csv_path.unlink()
    assert [row["raw"] for row in checked["rows"]] == ["1"]
    assert checked["rows"][0]["model"] == "chatgpt-free"
    kinds = [flag["kind"] for flag in checked["flags"]]
    assert kinds == ["invalid"]
    other = {
        "a": {"raw": "1"},
        "b": {"raw": "no"},
    }
    manual = {row["id"]: row for row in checked["rows"]}
    manual["b"] = {"raw": "no"}
    report = score_models(tasks, {"chatgpt-free": manual, "gemini-3.8-flash": other})
    assert report["models"] == ["chatgpt-free", "gemini-3.8-flash"]
    assert report["summary"]["chatgpt-free"]["correct"] == 2
    assert report["summary"]["gemini-3.8-flash"]["correct"] == 2
