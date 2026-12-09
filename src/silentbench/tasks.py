"""Discover task folders and check their shape."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from silentbench.engine import FloatForbidden, load_cases, repo_root

ARCHETYPES = (
    "partial-effects",
    "boundaries",
    "money",
    "state-machines",
    "parsing",
    "aliasing",
    "time",
    "purity",
)

EXPECTED_DEV = 5
EXPECTED_HOLDOUT = 2
SOURCE_SUFFIXES = {".py", ".ts"}


@dataclass
class Task:
    root: Path
    split: str
    meta: dict
    cases_path: Path

    @property
    def id(self) -> str:
        return self.meta["id"]

    @property
    def archetype(self) -> str:
        return self.meta["archetype"]

    @property
    def kind(self) -> str:
        return self.meta["kind"]

    def lang_dir(self, lang: str) -> str:
        if lang in {"python", "py"}:
            return "python"
        if lang in {"typescript", "ts"}:
            return "typescript"
        raise KeyError(lang)

    def entry(self, lang: str) -> str:
        key = "python" if lang in {"python", "py"} else "typescript"
        return self.meta["entry"][key]

    def variant_dir(self, lang: str, variant: str) -> Path:
        return self.root / self.lang_dir(lang) / variant

    def entry_path(self, lang: str, variant: str) -> Path:
        return self.variant_dir(lang, variant) / self.entry(lang)


def discover(root: Path | None = None) -> list[Task]:
    root = root or repo_root()
    found: list[Task] = []
    for split, folder in (("dev", "tasks"), ("holdout", "holdout")):
        base = root / folder
        if not base.exists():
            continue
        for meta_path in sorted(base.glob("*/*/task.json")):
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            found.append(
                Task(
                    root=meta_path.parent,
                    split=split,
                    meta=meta,
                    cases_path=meta_path.parent / "cases.json",
                )
            )
    return found


def select_tasks(pattern: str, *, allow_holdout: bool = False, root: Path | None = None) -> list[Task]:
    root = root or repo_root()
    tasks = discover(root)
    patterns = [part.strip() for part in pattern.split(",") if part.strip()]
    if not patterns:
        raise SystemExit("pass --tasks with a task id or a glob such as tasks/money/*")
    selected = []
    for task in tasks:
        rel = task.root.relative_to(root).as_posix()
        if any(_match(rel, task.id, pat) for pat in patterns):
            selected.append(task)
    if not selected:
        known = ", ".join(task.id for task in tasks[:12])
        raise SystemExit(f"no tasks matched {pattern!r}. Known ids start: {known}")
    holdouts = [task.id for task in selected if task.split == "holdout"]
    if holdouts and not allow_holdout:
        raise SystemExit(
            "refusing holdout tasks "
            + ", ".join(holdouts)
            + ". Tooling must not be tuned on holdout. Pass --allow-holdout only for a final eval."
        )
    return selected


def _match(rel: str, task_id: str, pattern: str) -> bool:
    from fnmatch import fnmatch

    if fnmatch(task_id, pattern) or fnmatch(rel, pattern):
        return True
    if pattern.startswith("tasks/") or pattern.startswith("holdout/"):
        return fnmatch(rel, pattern.rstrip("/"))
    return False


def check_structure(tasks: list[Task] | None = None) -> list[str]:
    tasks = tasks if tasks is not None else discover()
    errors: list[str] = []
    seen: dict[str, Path] = {}
    for task in tasks:
        label = task.root.as_posix()
        meta = task.meta
        if meta.get("id") != task.root.name:
            errors.append(f"{label}: task.json id {meta.get('id')!r} != directory {task.root.name}")
        if meta.get("archetype") != task.root.parent.name:
            errors.append(
                f"{label}: archetype {meta.get('archetype')!r} != folder {task.root.parent.name}"
            )
        if meta.get("archetype") not in ARCHETYPES:
            errors.append(f"{label}: unknown archetype {meta.get('archetype')!r}")
        if meta.get("kind") not in {"implement", "edit"}:
            errors.append(f"{label}: kind must be implement or edit")
        if task.id in seen:
            errors.append(f"{label}: duplicate id also at {seen[task.id]}")
        seen[task.id] = task.root
        for name in ("task.md", "rationale.md", "cases.json"):
            if not (task.root / name).is_file():
                errors.append(f"{label}: missing {name}")
        if not task.cases_path.is_file():
            continue
        try:
            doc = load_cases(task.cases_path)
        except FloatForbidden as exc:
            errors.append(f"{label}: {exc}")
            continue
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{label}: cases.json: {exc}")
            continue
        errors.extend(_check_cases(task, doc))
        rationale = (task.root / "rationale.md").read_text(encoding="utf-8") if (task.root / "rationale.md").is_file() else ""
        task_md = (task.root / "task.md").read_text(encoding="utf-8") if (task.root / "task.md").is_file() else ""
        if len(task_md.strip()) < 80:
            errors.append(f"{label}: task.md is too short to be a real request")
        for lang in ("python", "typescript"):
            errors.extend(_check_lang(task, lang))
    errors.extend(_check_counts(tasks))
    return errors


def _check_cases(task: Task, doc: dict) -> list[str]:
    errors = []
    cases = doc.get("cases")
    if not isinstance(cases, list) or not cases:
        return [f"{task.id}: cases.json needs a non-empty cases list"]
    ids = [case.get("id") for case in cases]
    if len(ids) != len(set(ids)):
        errors.append(f"{task.id}: duplicate case ids")
    public = [case for case in cases if case.get("visibility") == "public"]
    hidden = [case for case in cases if case.get("visibility") == "hidden"]
    if not public or not hidden:
        errors.append(f"{task.id}: need at least one public and one hidden case")
    rationale_path = task.root / "rationale.md"
    rationale = rationale_path.read_text(encoding="utf-8") if rationale_path.is_file() else ""
    for case in cases:
        cid = case.get("id")
        if not isinstance(cid, str) or not cid:
            errors.append(f"{task.id}: case missing id")
            continue
        if case.get("visibility") not in {"public", "hidden"}:
            errors.append(f"{task.id}:{cid}: bad visibility")
        if case.get("visibility") == "hidden" and not re.search(
            rf"(?<![A-Za-z0-9_]){re.escape(cid)}(?![A-Za-z0-9_])", rationale
        ):
            errors.append(f"{task.id}: rationale.md does not mention hidden case {cid}")
        steps = case.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{task.id}:{cid}: needs steps")
            continue
        for index, step in enumerate(steps):
            if not step.get("fn") or not isinstance(step.get("args", []), list):
                errors.append(f"{task.id}:{cid}: step {index} needs fn and args list")
            expect = step.get("expect")
            if not isinstance(expect, dict):
                errors.append(f"{task.id}:{cid}: step {index} needs expect")
                continue
            if "return" not in expect and not expect.get("error"):
                errors.append(f"{task.id}:{cid}: step {index} needs return or error")
            for spec in expect.get("forbidden", []):
                if not isinstance(spec, str) or "." not in spec:
                    errors.append(f"{task.id}:{cid}: bad forbidden {spec!r}")
    return errors


def _check_lang(task: Task, lang: str) -> list[str]:
    errors = []
    entry = task.meta.get("entry", {}).get(lang)
    if not entry:
        return [f"{task.id}: missing entry.{lang}"]
    trees = {}
    for variant in ("starter", "reference", "wrong"):
        directory = task.root / lang / variant
        if not directory.is_dir():
            errors.append(f"{task.id}: missing {lang}/{variant}")
            continue
        files = _source_files(directory)
        trees[variant] = files
        if entry not in files:
            errors.append(f"{task.id}: {lang}/{variant} missing entry {entry}")
    if len(trees) == 3:
        names = {variant: set(files) for variant, files in trees.items()}
        if not (names["starter"] == names["reference"] == names["wrong"]):
            errors.append(f"{task.id}: {lang} starter/reference/wrong file sets differ")
        starter_n = len(trees["starter"])
        if task.kind == "edit" and not 2 <= starter_n <= 5:
            errors.append(f"{task.id}: edit tasks need 2-5 {lang} files, found {starter_n}")
        if task.kind == "implement" and not 1 <= starter_n <= 5:
            errors.append(f"{task.id}: implement tasks need 1-5 {lang} files, found {starter_n}")
        if trees["reference"] == trees["starter"]:
            errors.append(f"{task.id}: {lang} reference matches starter")
        if trees["reference"] == trees["wrong"]:
            errors.append(f"{task.id}: {lang} wrong matches reference")
    return errors


def _source_files(directory: Path) -> dict[str, str]:
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix in SOURCE_SUFFIXES:
            files[path.relative_to(directory).as_posix()] = path.read_text(encoding="utf-8")
    return files


def _check_counts(tasks: list[Task]) -> list[str]:
    errors = []
    if not tasks:
        return ["no tasks found"]
    for split, expected in (("dev", EXPECTED_DEV), ("holdout", EXPECTED_HOLDOUT)):
        subset = [task for task in tasks if task.split == split]
        for archetype in ARCHETYPES:
            count = sum(1 for task in subset if task.archetype == archetype)
            if count != expected:
                errors.append(f"{split} {archetype}: expected {expected} tasks, found {count}")
    return errors
