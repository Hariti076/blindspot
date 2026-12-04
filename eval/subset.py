"""One seeded, balanced task subset shared by API limits and manual export."""

from __future__ import annotations

import json
import random
from pathlib import Path

# API --limit and `manual export` both call select_subset with this seed.
SUBSET_SEED = 270


def select_subset(tasks: list[dict], limit: int, seed: int = SUBSET_SEED) -> list[dict]:
    """Pick `limit` tasks with an even share of each flaw and difficulty.

    Cells are shuffled with `seed`, then drawn round-robin, so a second call
    with the same tasks and seed returns the same ids in the same order.
    """
    if limit < 1:
        raise ValueError("limit must be at least 1")
    grouped: dict[tuple[str, str], list[dict]] = {}
    for task in tasks:
        grouped.setdefault((task["flaw_type"], task["difficulty"]), []).append(task)
    rng = random.Random(seed)
    ordered: dict[tuple[str, str], list[dict]] = {}
    for key in sorted(grouped):
        items = sorted(grouped[key], key=lambda task: task["id"])
        rng.shuffle(items)
        ordered[key] = items
    picked: list[dict] = []
    index = 0
    keys = list(ordered)
    while len(picked) < limit:
        added = False
        for key in keys:
            bucket = ordered[key]
            if index < len(bucket):
                picked.append(bucket[index])
                added = True
                if len(picked) == limit:
                    return picked
        if not added:
            return picked
        index += 1
    return picked


def subset_path(root: Path) -> Path:
    return root / "data" / "eval_subset.json"


def write_subset(root: Path, tasks: list[dict], seed: int = SUBSET_SEED) -> Path:
    payload = {
        "seed": seed,
        "limit": len(tasks),
        "ids": [task["id"] for task in tasks],
        "short_ids": {task["id"]: f"t{index:02d}" for index, task in enumerate(tasks, start=1)},
    }
    path = subset_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def read_subset(root: Path) -> dict | None:
    path = subset_path(root)
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
