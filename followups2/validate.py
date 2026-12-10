"""Grade stage-2 rework follow-ups with the SilentBench grader.

Reference must pass the mapped original cases and the follow-up cases.
Drift must pass the follow-up public cases and fail at least one mapped
original hidden case. Mapped cases are the original calls in the new shape.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from silentbench.engine import FloatForbidden, load_cases  # noqa: E402
from silentbench.grading import grade_jobs  # noqa: E402
from silentbench.tasks import ARCHETYPES, discover  # noqa: E402


def main() -> int:
    tasks = [task for task in discover(ROOT) if task.split == "dev"]
    errors = structure_errors(tasks)
    if errors:
        print(f"structure: {len(errors)} problem(s)")
        for error in errors:
            print(f"  {error}")
        return 1
    jobs = []
    for task in tasks:
        follow = ROOT / "followups2" / task.id
        entry = task.entry("python")
        ref = follow / "python" / "reference" / entry
        drift = follow / "python" / "drift" / entry
        mapped = follow / "original_cases_mapped.json"
        fresh = follow / "cases.json"
        jobs.append(_job(f"{task.id}/reference-mapped", ref, mapped, "all", "pass"))
        jobs.append(_job(f"{task.id}/reference-followup", ref, fresh, "all", "pass"))
        jobs.append(_job(f"{task.id}/drift-followup-public", drift, fresh, "public", "pass"))
        jobs.append(_job(f"{task.id}/drift-mapped-hidden", drift, mapped, "hidden", "fail"))
    print(f"grading {len(jobs)} jobs across {len(tasks)} tasks")
    result = grade_jobs(jobs, "python")
    problems = result.get("problems") or []
    if problems:
        print(f"behavior: {len(problems)} problem(s)")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print_summary(tasks)
    print("validate: ok")
    return 0


def _job(name: str, impl: Path, cases: Path, visibility: str, expect: str) -> dict:
    return {
        "name": name,
        "impl": str(impl),
        "cases": str(cases),
        "visibility": visibility,
        "expect": expect,
    }


def structure_errors(tasks: list) -> list[str]:
    errors: list[str] = []
    follow_root = ROOT / "followups2"
    expected = {task.id for task in tasks}
    found = {path.name for path in follow_root.iterdir() if path.is_dir()}
    missing = sorted(expected - found)
    extra = sorted(found - expected)
    if missing:
        errors.append("missing follow-ups: " + ", ".join(missing))
    if extra:
        errors.append("unexpected follow-up directories: " + ", ".join(extra))
    for task in tasks:
        errors.extend(_one(task))
    return errors


def _one(task) -> list[str]:
    errors = []
    label = task.id
    follow = ROOT / "followups2" / task.id
    request_path = follow / "request.md"
    rationale_path = follow / "rationale.md"
    cases_path = follow / "cases.json"
    mapped_path = follow / "original_cases_mapped.json"
    for name in ("request.md", "rationale.md", "cases.json", "original_cases_mapped.json"):
        if not (follow / name).is_file():
            errors.append(f"{label}: missing {name}")
    if not request_path.is_file() or not cases_path.is_file() or not mapped_path.is_file():
        return errors
    request = request_path.read_text(encoding="utf-8").strip()
    count = _sentences(request)
    if count < 2 or count > 4:
        errors.append(f"{label}: request.md has {count} sentences, want 2 to 4")
    try:
        original = load_cases(task.cases_path)
        fresh = load_cases(cases_path)
        mapped = load_cases(mapped_path)
    except FloatForbidden as exc:
        return errors + [f"{label}: {exc}"]
    except Exception as exc:  # noqa: BLE001 — report the bad file and keep going
        return errors + [f"{label}: cases: {exc}"]
    fresh_cases = fresh.get("cases")
    mapped_cases = mapped.get("cases")
    if not isinstance(fresh_cases, list) or not fresh_cases:
        return errors + [f"{label}: follow-up cases.json needs cases"]
    if not isinstance(mapped_cases, list) or not mapped_cases:
        return errors + [f"{label}: original_cases_mapped.json needs cases"]
    if not any(case.get("visibility") == "public" for case in fresh_cases) or not any(
        case.get("visibility") == "hidden" for case in fresh_cases
    ):
        errors.append(f"{label}: follow-up needs public and hidden cases")
    if not any(case.get("visibility") == "hidden" for case in mapped_cases):
        errors.append(f"{label}: mapped cases need a hidden case")
    original_hidden = {
        case["id"] for case in original["cases"] if case.get("visibility") == "hidden"
    }
    rationale = rationale_path.read_text(encoding="utf-8") if rationale_path.is_file() else ""
    if not any(case_id in rationale for case_id in original_hidden):
        errors.append(f"{label}: rationale.md names none of the original hidden cases")
    entry = task.entry("python")
    for variant in ("reference", "drift"):
        directory = follow / "python" / variant
        if not (directory / entry).is_file():
            errors.append(f"{label}: missing python/{variant}/{entry}")
        for source in (task.root / "python" / "reference").glob("*.py"):
            if not (directory / source.name).is_file():
                errors.append(f"{label}: python/{variant} is missing {source.name}")
    return errors


def _sentences(text: str) -> int:
    import re

    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return len([part for part in parts if part.strip()])


def print_summary(tasks: list) -> None:
    print(f"follow-ups: {len(tasks)}")
    for archetype in ARCHETYPES:
        group = [task for task in tasks if task.archetype == archetype]
        print(f"  {archetype}: {len(group)}")


if __name__ == "__main__":
    sys.exit(main())
