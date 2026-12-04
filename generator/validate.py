"""Re-measure every generated page and reject any that fail.

Reference numbers are computed here from the DOM and the PNG.
They are not copied from the manifest's injection block.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from generator.difficulty import band_errors
from generator.measure import reference_answer
from generator.tasks import build_task
from generator.visible import png_errors

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data" / "manifest.jsonl"
REPORT_PATH = ROOT / "data" / "validation_report.json"
GROUND_TRUTH_PATH = ROOT / "data" / "ground_truth.jsonl"
TASKS_PATH = ROOT / "data" / "tasks.jsonl"


def _load_manifest() -> list[dict]:
    if not MANIFEST_PATH.is_file():
        raise SystemExit("data/manifest.jsonl is missing. Run make generate first.")
    rows = []
    for line in MANIFEST_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    if not rows:
        raise SystemExit("data/manifest.jsonl is empty.")
    return rows


def _check_page(page, row: dict) -> dict:
    from generator.measure import read_page

    html_path = ROOT / row["html"]
    png_path = ROOT / row["png"]
    errors = []
    if not html_path.is_file():
        errors.append(f"missing {row['html']}")
    if not png_path.is_file():
        errors.append(f"missing {row['png']}")
    if errors:
        return _failure(row, errors)

    raw = read_page(page, html_path, row["width"], row["height"])
    facts = reference_answer(raw, row["flaw_type"])
    errors.extend(facts["errors"])
    if facts["answer"] is not None and row.get("difficulty"):
        errors.extend(band_errors(row["flaw_type"], row["difficulty"], facts["answer"]))
    if facts["answer"] is None or errors:
        return _failure(row, errors)

    with Image.open(png_path) as image:
        rgb = image.convert("RGB")
        if rgb.size != (row["width"], row["height"]):
            errors.append(f"png is {rgb.size[0]}x{rgb.size[1]}, expected {row['width']}x{row['height']}")
        else:
            errors.extend(png_errors(np.asarray(rgb), facts["context"]))
    if errors:
        return _failure(row, errors)
    return {
        "ok": True,
        "id": row["id"],
        "image": row["png"],
        "html": row["html"],
        "template": row["template"],
        "viewport": row["viewport"],
        "width": row["width"],
        "height": row["height"],
        "flaw_type": row["flaw_type"],
        "difficulty": row.get("difficulty"),
        "answer": facts["answer"],
        "measured_values": facts["measured_values"],
        "errors": [],
    }


def _failure(row: dict, errors: list[str]) -> dict:
    return {
        "ok": False,
        "id": row["id"],
        "image": row["png"],
        "html": row["html"],
        "template": row["template"],
        "viewport": row["viewport"],
        "width": row["width"],
        "height": row["height"],
        "flaw_type": row["flaw_type"],
        "difficulty": row.get("difficulty"),
        "answer": None,
        "measured_values": None,
        "errors": errors,
    }


def _summary_line(row: dict) -> str:
    if not row["ok"]:
        return f"FAIL {row['id']}"
    answer = row["answer"]
    flaw = row["flaw_type"]
    if flaw == "low_contrast":
        detail = f"ratio {answer['ratio']}"
    elif flaw == "misalignment":
        detail = f"offset {answer['offset_px']}px"
    elif flaw == "small_tap_target":
        detail = f"target {answer['width_px']}x{answer['height_px']}"
    elif flaw == "text_overflow":
        detail = f"overflow {answer['overflow_px']}px"
    else:
        detail = "no flaw"
    difficulty = row.get("difficulty") or ""
    return f"OK   {row['id']:<48} {difficulty:<6} {detail}"


def _write_tasks(passed: list[dict]) -> list[dict]:
    tasks = [build_task(row) for row in passed]
    with TASKS_PATH.open("w", encoding="utf-8") as handle:
        for task in tasks:
            handle.write(json.dumps(task, separators=(",", ":")) + "\n")
    return tasks


def _print_tasks(tasks: list[dict]) -> None:
    by_format = Counter(task["format"] for task in tasks)
    by_flaw = Counter(task["flaw_type"] for task in tasks)
    by_difficulty = Counter(task["difficulty"] for task in tasks)
    print(f"tasks {len(tasks)}")
    print("by flaw        " + "  ".join(f"{name} {by_flaw[name]}" for name in sorted(by_flaw)))
    print("by difficulty  " + "  ".join(f"{name} {by_difficulty[name]}" for name in ("easy", "medium", "hard")))
    print("by format      " + "  ".join(f"{name} {by_format[name]}" for name in ("yes_no", "integer", "multiple_choice")))
    shown = set()
    print("sample questions")
    for task in tasks:
        key = (task["flaw_type"], task["difficulty"], task["format"])
        if key in shown:
            continue
        shown.add(key)
        if len(shown) > 12:
            break
        answer = task["answer"]
        print(f"  {task['id']}")
        print(f"    {task['format']}: {task['question'][:110]}")
        print(f"    answer {answer!r}")


def run() -> int:
    rows = _load_manifest()
    GROUND_TRUTH_PATH.unlink(missing_ok=True)
    TASKS_PATH.unlink(missing_ok=True)
    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": rows[0]["width"], "height": rows[0]["height"]},
            device_scale_factor=1,
            color_scheme="light",
            reduced_motion="reduce",
        )
        page = context.new_page()
        page.set_default_timeout(15000)
        try:
            for row in rows:
                results.append(_check_page(page, row))
        finally:
            context.close()
            browser.close()

    failed = [row for row in results if not row["ok"]]
    passed = [row for row in results if row["ok"]]
    by_flaw = Counter(row["flaw_type"] for row in passed)
    report = {
        "source": "data/manifest.jsonl",
        "pages": len(results),
        "passed": len(passed),
        "failed": len(failed),
        "passed_by_flaw": dict(sorted(by_flaw.items())),
        "method": {
            "dom": ["getBoundingClientRect", "getComputedStyle", "scrollWidth", "clientWidth"],
            "contrast": "WCAG 2.x relative luminance. A text pair fails below 4.5:1.",
            "tap_target_px": 44,
            "png": "Pixel check at deviceScaleFactor 1. No model is used.",
        },
        "failures": [
            {"id": row["id"], "flaw_type": row["flaw_type"], "errors": row["errors"]} for row in failed
        ],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Validation remeasured every page from the live DOM and the PNG.")
    verbose = len(results) <= 40
    for row in results:
        if verbose or not row["ok"]:
            print(_summary_line(row))
        if not row["ok"]:
            for error in row["errors"]:
                print(f"     {error}")
    print()
    if failed:
        print(f"{len(passed)} passed, {len(failed)} failed. Ground truth was not written.")
        print(f"report {REPORT_PATH.relative_to(ROOT).as_posix()}")
        return 1
    with GROUND_TRUTH_PATH.open("w", encoding="utf-8") as handle:
        for row in passed:
            record = {
                "id": row["id"],
                "image": row["image"],
                "html": row["html"],
                "template": row["template"],
                "viewport": row["viewport"],
                "width": row["width"],
                "height": row["height"],
                "flaw_type": row["flaw_type"],
                "difficulty": row["difficulty"],
                "answer": row["answer"],
                "measured_values": row["measured_values"],
            }
            handle.write(json.dumps(record, separators=(",", ":")) + "\n")
    tasks = _write_tasks(passed)
    by_cell = Counter((task["flaw_type"], task["difficulty"]) for task in tasks)
    report["tasks"] = len(tasks)
    report["tasks_by_flaw"] = dict(sorted(Counter(task["flaw_type"] for task in tasks).items()))
    report["tasks_by_difficulty"] = dict(Counter(task["difficulty"] for task in tasks))
    report["tasks_by_format"] = dict(Counter(task["format"] for task in tasks))
    report["tasks_by_flaw_and_difficulty"] = {f"{flaw}|{difficulty}": count for (flaw, difficulty), count in sorted(by_cell.items())}
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{len(passed)} passed, 0 failed")
    print(f"report {REPORT_PATH.relative_to(ROOT).as_posix()}")
    print(f"ground truth {GROUND_TRUTH_PATH.relative_to(ROOT).as_posix()}")
    _print_tasks(tasks)
    print(f"tasks file {TASKS_PATH.relative_to(ROOT).as_posix()}")
    return 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
