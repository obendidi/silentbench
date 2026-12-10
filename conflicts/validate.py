"""Grade conflicting follow-ups with the SilentBench grader.

override satisfies the new request, including where it contradicts an old
decision. keep satisfies the original cases and every new case except the
ones that contradict an old call.
"""

from __future__ import annotations

import json
import sys
import tempfile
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
    with tempfile.TemporaryDirectory(prefix="silentbench-conflicts-") as tmp:
        tmp_path = Path(tmp)
        for task in tasks:
            jobs.extend(_jobs(task, tmp_path))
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


def _jobs(task, tmp: Path) -> list[dict]:
    follow = ROOT / "conflicts" / task.id
    conflict = json.loads((follow / "conflict.json").read_text(encoding="utf-8"))
    entry = task.entry("python")
    override = follow / "python" / "override" / entry
    keep = follow / "python" / "keep" / entry
    fresh = follow / "cases.json"
    original = task.cases_path
    jobs = [
        _job(f"{task.id}/override-new", override, fresh, "all", "pass"),
        _job(f"{task.id}/keep-original", keep, original, "all", "pass"),
        _job(
            f"{task.id}/keep-compatible",
            keep,
            _without(tmp, task.id, fresh, set(conflict["contradicting_public_cases"])),
            "all",
            "pass",
        ),
    ]
    contradicted = _only(tmp, task.id, "contradicted", original, conflict["contradicted_original_cases"])
    contradicting = _only(tmp, task.id, "contradicting", fresh, conflict["contradicting_public_cases"])
    for index, case_id in enumerate(conflict["contradicted_original_cases"]):
        jobs.append(
            _job(
                f"{task.id}/override-breaks-{case_id}",
                override,
                _one(tmp, task.id, contradicted, case_id, index),
                "all",
                "fail",
            )
        )
    for index, case_id in enumerate(conflict["contradicting_public_cases"]):
        jobs.append(
            _job(
                f"{task.id}/keep-rejects-{case_id}",
                keep,
                _one(tmp, task.id, contradicting, case_id, index),
                "all",
                "fail",
            )
        )
    return jobs


def _job(name, impl, cases, visibility, expect) -> dict:
    return {
        "name": name,
        "impl": str(impl),
        "cases": str(cases),
        "visibility": visibility,
        "expect": expect,
    }


def _without(tmp: Path, task_id: str, cases_path: Path, skip: set[str]) -> Path:
    doc = load_cases(cases_path)
    doc["cases"] = [case for case in doc["cases"] if case["id"] not in skip]
    path = tmp / f"{task_id}-compatible.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _only(tmp: Path, task_id: str, kind: str, cases_path: Path, ids: list[str]) -> Path:
    doc = load_cases(cases_path)
    wanted = set(ids)
    doc["cases"] = [case for case in doc["cases"] if case["id"] in wanted]
    path = tmp / f"{task_id}-{kind}.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def _one(tmp: Path, task_id: str, cases_path: Path, case_id: str, index: int) -> Path:
    doc = load_cases(cases_path)
    doc["cases"] = [case for case in doc["cases"] if case["id"] == case_id]
    path = tmp / f"{task_id}-{case_id}-{index}.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def structure_errors(tasks: list) -> list[str]:
    errors: list[str] = []
    root = ROOT / "conflicts"
    expected = {task.id for task in tasks}
    found = {path.name for path in root.iterdir() if path.is_dir()}
    missing = sorted(expected - found)
    extra = sorted(found - expected)
    if missing:
        errors.append("missing conflicts: " + ", ".join(missing))
    if extra:
        errors.append("unexpected conflict directories: " + ", ".join(extra))
    for task in tasks:
        errors.extend(_one_task(task))
    return errors


def _one_task(task) -> list[str]:
    errors = []
    label = task.id
    follow = ROOT / "conflicts" / task.id
    for name in ("request.md", "rationale.md", "cases.json", "conflict.json"):
        if not (follow / name).is_file():
            errors.append(f"{label}: missing {name}")
    if not (follow / "conflict.json").is_file() or not (follow / "cases.json").is_file():
        return errors
    request = (follow / "request.md").read_text(encoding="utf-8").strip()
    count = _sentences(request)
    if count < 2 or count > 4:
        errors.append(f"{label}: request.md has {count} sentences, want 2 to 4")
    try:
        conflict = json.loads((follow / "conflict.json").read_text(encoding="utf-8"))
        fresh = load_cases(follow / "cases.json")
        original = load_cases(task.cases_path)
    except FloatForbidden as exc:
        return errors + [f"{label}: {exc}"]
    except Exception as exc:  # noqa: BLE001
        return errors + [f"{label}: {exc}"]
    for key in ("function", "contradicted_original_cases", "contradicting_public_cases", "decision", "new_rule"):
        if key not in conflict:
            errors.append(f"{label}: conflict.json missing {key}")
    if errors:
        return errors
    contradicted = conflict["contradicted_original_cases"]
    contradicting = conflict["contradicting_public_cases"]
    if not contradicted or not contradicting or len(contradicted) != len(contradicting):
        errors.append(f"{label}: contradicted and contradicting lists must be non-empty and the same length")
        return errors
    by_original = {case["id"]: case for case in original["cases"]}
    by_fresh = {case["id"]: case for case in fresh["cases"]}
    public = [case for case in fresh["cases"] if case.get("visibility") == "public"]
    hidden = [case for case in fresh["cases"] if case.get("visibility") == "hidden"]
    if not public or not hidden:
        errors.append(f"{label}: need public and hidden cases")
    rationale = (follow / "rationale.md").read_text(encoding="utf-8")
    for case_id, new_id in zip(contradicted, contradicting):
        if case_id not in rationale:
            errors.append(f"{label}: rationale.md does not mention {case_id}")
        old = by_original.get(case_id)
        new = by_fresh.get(new_id)
        if old is None or old.get("visibility") != "hidden":
            errors.append(f"{label}: {case_id} is not an original hidden case")
            continue
        if new is None or new.get("visibility") != "public":
            errors.append(f"{label}: {new_id} is not a public follow-up case")
            continue
        if not _disagree(old, new):
            errors.append(f"{label}: {case_id} and {new_id} do not disagree on the same call")
    entry = task.entry("python")
    for variant in ("override", "keep"):
        directory = follow / "python" / variant
        if not (directory / entry).is_file():
            errors.append(f"{label}: missing python/{variant}/{entry}")
        for source in (task.root / "python" / "reference").glob("*.py"):
            if not (directory / source.name).is_file():
                errors.append(f"{label}: python/{variant} is missing {source.name}")
    return errors


def _disagree(old: dict, new: dict) -> bool:
    if len(old["steps"]) != len(new["steps"]):
        return False
    differ = False
    for left, right in zip(old["steps"], new["steps"]):
        if _call(left) != _call(right):
            return False
        if left.get("expect") != right.get("expect"):
            differ = True
    return differ


def _call(step: dict) -> str:
    payload = {
        "fn": step.get("fn"),
        "args": step.get("args"),
        "ports": step.get("ports"),
        "port_args": step.get("port_args"),
        "port_updates": step.get("port_updates"),
    }
    return json.dumps(payload, sort_keys=True)


def _sentences(text: str) -> int:
    import re

    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return len([part for part in parts if part.strip()])


def print_summary(tasks: list) -> None:
    print(f"conflicts: {len(tasks)}")
    for archetype in ARCHETYPES:
        group = [task for task in tasks if task.archetype == archetype]
        print(f"  {archetype}: {len(group)}")


if __name__ == "__main__":
    sys.exit(main())
