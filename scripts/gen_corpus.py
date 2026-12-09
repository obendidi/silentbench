"""Write tasks/ and holdout/ from the corpus modules.

Re-running overwrites those directories. The generated folders are what
`silentbench validate` reads.
"""

from __future__ import annotations

import json
import py_compile
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.corpus import aliasing, boundaries, money, parsing, partial, purity, states, timeops  # noqa: E402


def main() -> None:
    tasks = []
    for module in (partial, boundaries, money, states, parsing, aliasing, timeops, purity):
        tasks.extend(module.tasks())
    ids = [task["id"] for task in tasks]
    if len(ids) != len(set(ids)):
        raise SystemExit(f"duplicate ids: {ids}")
    dev = [task for task in tasks if task["split"] == "dev"]
    holdout = [task for task in tasks if task["split"] == "holdout"]
    if len(dev) != 40 or len(holdout) != 16:
        raise SystemExit(f"expected 40 dev and 16 holdout, got {len(dev)} and {len(holdout)}")
    for folder in ("tasks", "holdout"):
        path = ROOT / folder
        if path.exists():
            shutil.rmtree(path)
    for task in tasks:
        _write(task)
        _compile(task)
    dev_edits = sum(task["kind"] == "edit" for task in dev)
    hold_edits = sum(task["kind"] == "edit" for task in holdout)
    print(f"wrote {len(dev)} dev ({dev_edits} edit) and {len(holdout)} holdout ({hold_edits} edit)")


def _write(task: dict) -> None:
    folder = "tasks" if task["split"] == "dev" else "holdout"
    root = ROOT / folder / task["archetype"] / task["id"]
    root.mkdir(parents=True)
    (root / "task.md").write_text(task["task_md"], encoding="utf-8")
    (root / "rationale.md").write_text(task["rationale"], encoding="utf-8")
    (root / "cases.json").write_text(json.dumps({"cases": task["cases"]}, indent=2) + "\n", encoding="utf-8")
    meta = {
        "id": task["id"],
        "archetype": task["archetype"],
        "kind": task["kind"],
        "entry": task["entry"],
    }
    (root / "task.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    for lang, tree in (("python", task["python"]), ("typescript", task["typescript"])):
        for variant, files in tree.items():
            for name, source in files.items():
                path = root / lang / variant / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(source, encoding="utf-8")


def _compile(task: dict) -> None:
    folder = "tasks" if task["split"] == "dev" else "holdout"
    root = ROOT / folder / task["archetype"] / task["id"] / "python"
    for path in root.rglob("*.py"):
        py_compile.compile(str(path), doraise=True)


if __name__ == "__main__":
    main()
