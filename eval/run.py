"""Blindspot eval: API calls, manual import, and the scorer.

results.json is written only from saved model replies. Missing replies stay missing.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from eval.api import PROVIDERS, ImageRejected, call_model, fetch_model_catalog, free_vision_ids, provider_key
from eval.manual import export_batches, export_packet, read_answer_file, validate_manual_csv
from eval.parse import build_prompt
from eval.score import score_models
from eval.subset import SUBSET_SEED, read_subset, select_subset, subset_path, write_subset

ROOT = Path(__file__).resolve().parents[1]
TASKS_PATH = ROOT / "data" / "tasks.jsonl"
PREDICTIONS_DIR = ROOT / "data" / "predictions"
RESULTS_PATH = ROOT / "data" / "results.json"


def load_tasks() -> list[dict]:
    if not TASKS_PATH.is_file():
        raise SystemExit("data/tasks.jsonl is missing. Run make validate first.")
    rows = [json.loads(line) for line in TASKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) < 2:
        raise SystemExit("data/tasks.jsonl does not contain a task set.")
    return rows


def load_score_tasks() -> list[dict]:
    """Score the seeded subset when one has been exported or requested with --limit."""
    tasks = load_tasks()
    payload = read_subset(ROOT)
    if payload is None:
        return tasks
    by_id = {task["id"]: task for task in tasks}
    missing = [ident for ident in payload["ids"] if ident not in by_id]
    if missing:
        raise SystemExit(f"eval subset has unknown ids: {', '.join(missing[:5])}")
    chosen = [by_id[ident] for ident in payload["ids"]]
    print(f"scoring subset {len(chosen)} tasks  seed {payload.get('seed', SUBSET_SEED)}")
    return chosen


def _slug(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return cleaned or "model"


def _prediction_path(model: str) -> Path:
    return PREDICTIONS_DIR / f"{_slug(model)}.jsonl"


def load_replies() -> dict[str, dict[str, dict]]:
    if not PREDICTIONS_DIR.is_dir():
        return {}
    grouped: dict[str, dict[str, dict]] = {}
    for path in sorted(PREDICTIONS_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            model = row["model"]
            grouped.setdefault(model, {})[row["id"]] = row
    return grouped


def _write_replies(model: str, rows: list[dict]) -> Path:
    PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    path = _prediction_path(model)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")
    return path


def _print_summary(report: dict) -> None:
    print(f"Blindspot eval  {report['task_count']} tasks  {len(report['models'])} models")
    print(f"{'model':<22} {'correct':>10}  {'accuracy':>8}  by flaw")
    for model in report["models"]:
        summary = report["summary"][model]
        flaws = "  ".join(
            f"{flaw[:4]} {summary['by_flaw'][flaw]['correct']}/{summary['by_flaw'][flaw]['total']}"
            for flaw in ("low_contrast", "misalignment", "small_tap_target", "text_overflow", "none")
        )
        print(f"{model:<22} {summary['correct']:>4}/{summary['total']:<5}  {summary['accuracy']:>8.4f}  {flaws}")
        difficulty = "  ".join(
            f"{name} {summary['by_difficulty'][name]['correct']}/{summary['by_difficulty'][name]['total']}"
            for name in ("easy", "medium", "hard")
        )
        print(f"{'':<22} difficulty  {difficulty}")
    print("most missed")
    if not report["most_missed"]:
        print("  every scored task was answered correctly by every model")
        return
    for row in report["most_missed"]:
        print(f"  {row['correct_models']}/{len(report['models'])}  {row['id']}  gold {row['answer']!r}")


def score_saved(tasks: list[dict] | None = None) -> int:
    tasks = tasks if tasks is not None else load_score_tasks()
    replies = load_replies()
    try:
        report = score_models(tasks, replies)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    _print_summary(report)
    print(f"results {RESULTS_PATH.relative_to(ROOT).as_posix()}")
    return 0


def export_manual(tasks: list[dict] | None = None) -> int:
    tasks = tasks if tasks is not None else load_tasks()
    template, image_dir = export_packet(tasks, ROOT)
    print(f"Exported {len(tasks)} images to {image_dir.relative_to(ROOT).as_posix()}")
    print(f"template {template.relative_to(ROOT).as_posix()}")
    print("instructions data/manual/README.txt")
    print("The answer column is empty. Fill it from a chat UI, then import each model.")
    return 0


def import_file(model: str, file_path: Path, tasks: list[dict] | None = None) -> int:
    tasks = tasks if tasks is not None else load_tasks()
    known = {task["id"] for task in tasks}
    found = read_answer_file(file_path)
    unknown = sorted(set(found) - known)
    if unknown:
        print(f"unknown task ids: {', '.join(unknown[:5])}", file=sys.stderr)
        return 1
    rows = []
    blank = 0
    for task in tasks:
        if task["id"] not in found:
            continue
        raw = found[task["id"]]
        if raw == "":
            blank += 1
            continue
        rows.append({"id": task["id"], "model": model, "raw": raw})
    if not rows:
        print("no answers found in that file", file=sys.stderr)
        return 1
    path = _write_replies(model, rows)
    print(f"imported {len(rows)}/{len(tasks)} answers for {model}")
    if blank:
        print(f"skipped {blank} blank rows")
    if len(rows) < len(tasks):
        print("this model is incomplete, so it will not be scored yet")
    print(f"saved {path.relative_to(ROOT).as_posix()}")
    return 0


def run_api(specs: list[tuple[str, str]], limit: int | None) -> int:
    tasks = load_tasks()
    if limit is not None:
        tasks = select_subset(tasks, limit, SUBSET_SEED)
        write_subset(ROOT, tasks, SUBSET_SEED)
        print(f"subset {len(tasks)} tasks  seed {SUBSET_SEED}")
    elif subset_path(ROOT).is_file():
        subset_path(ROOT).unlink()
    for provider, _model in specs:
        if provider not in PROVIDERS:
            print(f"unknown provider {provider}", file=sys.stderr)
            return 1
        if provider_key(provider) is None:
            names = ", ".join(PROVIDERS[provider]["env"])
            print(f"{provider} needs {names}", file=sys.stderr)
            return 1
        if provider == "compat" and not os.environ.get("COMPAT_BASE_URL", "").strip():
            print("compat needs COMPAT_BASE_URL", file=sys.stderr)
            return 1
    for provider, model in specs:
        label = model
        existing = {}
        path = _prediction_path(label)
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    if row.get("model") == label and not row.get("error"):
                        existing[row["id"]] = row
        rows = [existing[task["id"]] for task in tasks if task["id"] in existing]
        done = {row["id"] for row in rows}
        print(f"{label}  {len(done)}/{len(tasks)} already saved  temperature 0")
        for index, task in enumerate(tasks, start=1):
            if task["id"] in done:
                continue
            image = (ROOT / task["image"]).read_bytes()
            prompt = build_prompt(task)
            try:
                raw = call_model(provider, model, prompt, image)
                rows.append({"id": task["id"], "model": label, "raw": raw})
                status = "ok"
            except ImageRejected as exc:
                print(str(exc), file=sys.stderr)
                return 1
            except RuntimeError as exc:
                rows.append({"id": task["id"], "model": label, "raw": "", "error": str(exc)})
                status = "error"
                print(f"  {task['id']} {status}: {exc}", file=sys.stderr)
            _write_replies(label, rows)
            if status == "ok" and index % 10 == 0:
                print(f"  {index}/{len(tasks)}")
            if provider == "gemini":
                time.sleep(5)
        errors = sum(1 for row in rows if row.get("error"))
        print(f"{label} saved {len(rows) - errors} replies, {errors} errors")
    return 0


def export_manual_batches(limit: int, batch_size: int) -> int:
    if limit < 1 or batch_size < 1:
        print("limit and batch size must be at least 1", file=sys.stderr)
        return 1
    tasks = select_subset(load_tasks(), limit, SUBSET_SEED)
    write_subset(ROOT, tasks, SUBSET_SEED)
    try:
        written = export_batches(tasks, ROOT, batch_size)
    except (ValueError, FileNotFoundError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"subset {len(tasks)} tasks  seed {SUBSET_SEED}  batches {written['batch_count']}  batch size {batch_size}")
    print(f"prompt {written['prompt'].relative_to(ROOT).as_posix()}")
    print(f"template {written['template'].relative_to(ROOT).as_posix()}")
    print(written["paste"], end="" if written["paste"].endswith("\n") or not written["paste"] else "\n")
    return 0


def import_manual_file(model: str, file_path: Path) -> int:
    if not file_path.is_file():
        print(f"missing {file_path}", file=sys.stderr)
        return 1
    payload = read_subset(ROOT)
    tasks = load_tasks()
    if payload is not None:
        by_id = {task["id"]: task for task in tasks}
        missing = [ident for ident in payload["ids"] if ident not in by_id]
        if missing:
            print(f"eval subset has unknown ids: {', '.join(missing[:5])}", file=sys.stderr)
            return 1
        tasks = [by_id[ident] for ident in payload["ids"]]
        short_ids = payload["short_ids"]
    else:
        short_ids = None
    try:
        checked = validate_manual_csv(file_path, tasks, short_ids, model)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    for flag in checked["flags"]:
        print(f"  {flag['kind']}  {flag['short_id'] or '-'}  {flag['task_id']}  {flag['detail']}")
    rows = checked["rows"]
    counts: dict[str, int] = {}
    for flag in checked["flags"]:
        counts[flag["kind"]] = counts.get(flag["kind"], 0) + 1
    detail = "  ".join(f"{kind} {count}" for kind, count in sorted(counts.items()))
    print(f"{model}  accepted {len(rows)}/{len(tasks)}" + (f"  {detail}" if detail else ""))
    if rows:
        path = _write_replies(model, rows)
        print(f"saved {path.relative_to(ROOT).as_posix()}")
    else:
        print("no valid answers saved")
    if len(rows) < len(tasks) or checked["flags"]:
        print("this model is incomplete, so it will not be scored yet")
        return 1
    return 0


def default_command() -> int:
    tasks = load_score_tasks()
    replies = load_replies()
    try:
        report = score_models(tasks, replies)
    except RuntimeError as exc:
        print(str(exc))
        report = None
    if report is not None:
        RESULTS_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        _print_summary(report)
        print(f"results {RESULTS_PATH.relative_to(ROOT).as_posix()}")
        return 0
    if RESULTS_PATH.is_file():
        RESULTS_PATH.unlink()
        print("Removed data/results.json because two complete model files are not on disk.")
    print("No model answers to score. results.json was not written.")
    export_manual(tasks)
    print("API mode, when keys are set:")
    print("  python -m eval api --model compat:<model-name> --limit 60")
    print("  python -m eval api --model gemini:gemini-3.8-flash --model gemini:gemini-3.5-flash-lite")
    print("  python -m eval api --model openai:gpt-4o --model anthropic:claude-sonnet-4-5")
    return 0


def list_models() -> int:
    try:
        ids = free_vision_ids(fetch_model_catalog())
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if not ids:
        print("no free vision models", file=sys.stderr)
        return 1
    for model_id in ids:
        print(model_id)
    return 0


def _split_model(value: str) -> tuple[str, str]:
    if ":" not in value:
        raise SystemExit(f"model must look like provider:model-id, got {value}")
    provider, model = value.split(":", 1)
    if provider not in PROVIDERS or not model:
        raise SystemExit(f"unknown model spec {value}")
    return provider, model


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score Blindspot against model replies.")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("export", help="write the image folder and blank CSV template")
    sub.add_parser("score", help="write results.json from at least two complete model files")
    import_parser = sub.add_parser("import", help="import a filled CSV or a pasted answer file")
    import_parser.add_argument("--model", required=True)
    import_parser.add_argument("--file", required=True, type=Path)
    api_parser = sub.add_parser("api", help="call models at temperature 0")
    api_parser.add_argument("--model", action="append", required=True, help="provider:model-id")
    api_parser.add_argument("--limit", type=int, default=None, help="balanced subset size; same seed as manual export")
    manual_parser = sub.add_parser("manual", help="export image batches and import filled answer CSVs")
    manual_sub = manual_parser.add_subparsers(dest="manual_command")
    manual_export = manual_sub.add_parser("export", help="copy a balanced subset into batch folders")
    manual_export.add_argument("--limit", type=int, required=True)
    manual_export.add_argument("--batch-size", type=int, required=True)
    manual_import = manual_sub.add_parser("import", help="validate a filled answers CSV and save it like an API reply")
    manual_import.add_argument("--model", required=True)
    manual_import.add_argument("--file", required=True, type=Path)
    models_parser = sub.add_parser("models", help="list free vision models from COMPAT_BASE_URL")
    models_sub = models_parser.add_subparsers(dest="models_command")
    models_sub.add_parser("list", help="print free image-model ids, one per line")
    args = parser.parse_args(argv)
    if args.command is None:
        return default_command()
    if args.command == "export":
        return export_manual()
    if args.command == "score":
        return score_saved()
    if args.command == "import":
        return import_file(args.model, args.file)
    if args.command == "manual":
        if args.manual_command == "export":
            return export_manual_batches(args.limit, args.batch_size)
        if args.manual_command == "import":
            return import_manual_file(args.model, args.file)
        manual_parser.print_help()
        return 1
    if args.command == "models":
        if args.models_command == "list":
            return list_models()
        models_parser.print_help()
        return 1
    if args.command == "api":
        specs = [_split_model(value) for value in args.model]
        if len(specs) < 2 and args.limit is None:
            print("pass at least two --model values for a full run", file=sys.stderr)
            return 1
        return run_api(specs, args.limit)
    return 1
