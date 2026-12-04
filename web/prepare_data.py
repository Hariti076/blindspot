"""Build the static site data and WebP thumbnails from measured tasks.

Model scores are copied only from data/results.json. If that file is missing,
the site data says so and does not invent accuracies.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web" / "public"
THUMBS = PUBLIC / "thumbs"
DATA_PATH = PUBLIC / "data" / "site.json"
HERO_ID = "pricing-low_contrast-easy-mobile-0001"
FINDING_IDS = (
    "pricing-low_contrast-easy-mobile-0001",
    "pricing-misalignment-easy-desktop-0001",
    "pricing-small_tap_target-easy-desktop-0001",
)


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _webp(source: Path, target: Path, width: int, quality: int) -> None:
    if target.is_file() and target.stat().st_mtime >= source.stat().st_mtime:
        return
    with Image.open(source) as image:
        image = image.convert("RGB")
        image.thumbnail((width, width * 2), Image.Resampling.LANCZOS)
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, "WEBP", quality=quality, method=6)


def _describe(task: dict) -> tuple[str, str]:
    measured = task["measured_values"]
    flaw = task["flaw_type"]
    if flaw == "low_contrast":
        return (
            "Low contrast",
            f"{measured['target_text']} measures {measured['ratio']}:1. The fail line is 4.5:1.",
        )
    if flaw == "misalignment":
        return (
            "Misalignment",
            f"One item sits {measured['offset_px']}px off the shared {measured['axis']} edge.",
        )
    if flaw == "small_tap_target":
        return (
            "Small target",
            f"The control is {measured['width_px']} by {measured['height_px']} pixels. The bar is 44.",
        )
    if flaw == "text_overflow":
        return (
            "Clipped text",
            f"{measured['overflow_px']}px of text runs past the box.",
        )
    return ("No flaw", "This page measured clean under every rule.")


def _results(tasks: list[dict]) -> dict:
    path = ROOT / "data" / "results.json"
    if not path.is_file():
        return {
            "placeholder": True,
            "models": [],
            "summary": None,
            "answers": {},
        }
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("placeholder") is True or "summary" not in report or len(report.get("models") or []) < 2:
        return {"placeholder": True, "models": [], "summary": None, "answers": {}}
    answers = {}
    for row in report.get("tasks") or []:
        answers[row["id"]] = row.get("predictions") or {}
        known = {task["id"] for task in tasks if task["id"] in answers}
    if len(known) == 0:
        return {"placeholder": True, "models": [], "summary": None, "answers": {}}
    return {
        "placeholder": False,
        "models": report["models"],
        "summary": report["summary"],
        "answers": {task_id: answers[task_id] for task_id in known},
    }


def main() -> None:
    tasks = _load_jsonl(ROOT / "data" / "tasks.jsonl")
    validation = json.loads((ROOT / "data" / "validation_report.json").read_text(encoding="utf-8"))
    by_id = {task["id"]: task for task in tasks}
    hero = by_id[HERO_ID]
    _webp(ROOT / hero["image"], PUBLIC / "hero.webp", 800, 78)
    slim = []
    by_flaw: dict[str, int] = {}
    by_difficulty: dict[str, int] = {}
    for task in tasks:
        thumb = THUMBS / f"{task['id']}.webp"
        _webp(ROOT / task["image"], thumb, 520, 68)
        measured = {key: value for key, value in task["measured_values"].items() if key != "labels"}
        by_flaw[task["flaw_type"]] = by_flaw.get(task["flaw_type"], 0) + 1
        by_difficulty[task["difficulty"]] = by_difficulty.get(task["difficulty"], 0) + 1
        slim.append(
            {
                "id": task["id"],
                "thumb": f"thumbs/{task['id']}.webp",
                "flaw_type": task["flaw_type"],
                "difficulty": task["difficulty"],
                "question": task["question"],
                "options": task["options"],
                "answer": task["answer"],
                "measured_values": measured,
                "format": task["format"],
            }
        )
    hero_measured = hero["measured_values"]
    findings = []
    for ident in FINDING_IDS:
        task = by_id[ident]
        title, body = _describe(task)
        findings.append(
            {
                "id": ident,
                "image": f"thumbs/{ident}.webp",
                "title": title,
                "body": body,
            }
        )
    site = {
        "placeholder": True,
        "validation": {
            "pages": validation["pages"],
            "passed": validation["passed"],
            "failed": validation["failed"],
        },
        "hero": {
            "image": "hero.webp",
            "id": hero["id"],
            "callouts": [
                {"kicker": "Measured text", "label": str(hero_measured["target_text"])},
                {"kicker": "Contrast", "label": f"{hero_measured['ratio']}:1"},
                {"kicker": "Fail line", "label": "Below 4.5:1"},
            ],
        },
        "pipeline": {
            "id": hero["id"],
            "price": hero_measured["target_text"],
            "fg": hero_measured["fg"],
            "bg": hero_measured["bg"],
            "json_text": json.dumps(
                {
                    "id": hero["id"],
                    "ratio": hero_measured["ratio"],
                    "below_4_5": hero_measured["below_4_5"],
                    "fg": hero_measured["fg"],
                    "bg": hero_measured["bg"],
                },
                indent=2,
            ),
        },
        "findings": findings,
        "counts": {"by_flaw": by_flaw, "by_difficulty": by_difficulty},
        "tasks": slim,
        "results": _results(tasks),
    }
    site["placeholder"] = site["results"]["placeholder"]
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(site, separators=(",", ":")), encoding="utf-8")
    print(f"site data {DATA_PATH.relative_to(ROOT).as_posix()}")
    print(f"tasks {len(slim)}  thumbs {len(list(THUMBS.glob('*.webp')))}  placeholder {site['placeholder']}")


if __name__ == "__main__":
    main()
