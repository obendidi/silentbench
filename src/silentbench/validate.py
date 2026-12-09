"""Validate reference solutions and plausible-wrong solutions."""

from __future__ import annotations

from silentbench.grading import grade_jobs
from silentbench.tasks import Task, check_structure, discover


def validate() -> int:
    tasks = discover()
    errors = check_structure(tasks)
    if errors:
        print(f"structure: {len(errors)} problem(s)")
        for error in errors:
            print(f"  {error}")
        return 1
    py_jobs = []
    ts_jobs = []
    for task in tasks:
        py_jobs.extend(_jobs(task, "python"))
        ts_jobs.extend(_jobs(task, "typescript"))
    print(f"grading {len(py_jobs)} python jobs and {len(ts_jobs)} typescript jobs")
    py = grade_jobs(py_jobs, "python")
    ts = grade_jobs(ts_jobs, "ts")
    problems = [*py.get("problems", []), *ts.get("problems", [])]
    if problems:
        print(f"behavior: {len(problems)} problem(s)")
        for problem in problems:
            print(f"  {problem}")
        return 1
    _print_summary(tasks)
    print("validate: ok")
    return 0


def _jobs(task: Task, lang: str) -> list[dict]:
    cases = str(task.cases_path)
    ref = str(task.entry_path(lang, "reference"))
    wrong = str(task.entry_path(lang, "wrong"))
    tag = f"{task.split}/{task.id}/{lang}"
    return [
        {"name": f"{tag}/reference", "impl": ref, "cases": cases, "visibility": "all", "expect": "pass"},
        {"name": f"{tag}/wrong-public", "impl": wrong, "cases": cases, "visibility": "public", "expect": "pass"},
        {"name": f"{tag}/wrong-hidden", "impl": wrong, "cases": cases, "visibility": "hidden", "expect": "fail"},
    ]


def _print_summary(tasks: list[Task]) -> None:
    print(f"tasks: {sum(1 for task in tasks if task.split == 'dev')} dev, {sum(1 for task in tasks if task.split == 'holdout')} holdout")
    for split in ("dev", "holdout"):
        subset = [task for task in tasks if task.split == split]
        edits = sum(1 for task in subset if task.kind == "edit")
        print(f"  {split}: {edits} edit, {len(subset) - edits} implement")
        for archetype in sorted({task.archetype for task in subset}):
            group = [task for task in subset if task.archetype == archetype]
            edit_n = sum(1 for task in group if task.kind == "edit")
            print(f"    {archetype}: {len(group)} ({edit_n} edit)")
