"""Regenerate the numeric tables in the 2026-12-10 baseline and conflict notes.

Reads results/, prints the tables, and exits non-zero if any cell differs from the docs.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from silentbench.report import decision_counts
from silentbench.stats import wilson

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
BASELINES = ROOT / "docs" / "baselines-2026-12-10.md"
CONFLICTS = ROOT / "docs" / "conflicts-2026-12-10.md"

MODELS = ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5")
SHORT = {"claude-haiku-5-5": "Haiku", "claude-sonnet-5-5": "Sonnet", "claude-opus-5-5": "Opus"}
SEPARATOR = re.compile(r":?-{3,}:?")


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    if not rows:
        raise SystemExit(f"{path} is empty")
    return rows


def iter_runs(prefix: str) -> list[Path]:
    runs = sorted(path for path in RESULTS.iterdir() if path.is_dir() and path.name.startswith(prefix))
    if not runs:
        raise SystemExit(f"no {prefix}* directories in {RESULTS}")
    return runs


def load_run(directory: Path) -> tuple[dict, list[dict], list[dict]]:
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    results = read_jsonl(directory / "results.jsonl")
    rejudge_path = directory / "rejudge.jsonl"
    rejudge = read_jsonl(rejudge_path) if rejudge_path.is_file() else []
    return meta, results, rejudge


def questions(row: dict) -> int:
    if "qa" in row:
        return len(row["qa"])
    gaps = row.get("gaps")
    if isinstance(gaps, dict):
        return int(gaps.get("asked") or 0)
    return 0


def money(rows: list[dict], key: str) -> str | None:
    values = [row[key] for row in rows if isinstance(row.get(key), (int, float))]
    if not values:
        return None
    return f"{sum(values):.2f}"


def rate(count: int, total: int) -> str:
    interval = wilson(count, total)
    if interval is None:
        raise SystemExit(f"Wilson interval undefined for {count}/{total}")
    lo, hi = interval
    return f"{100 * count / total:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


def fmt_questions(value: float) -> str:
    text = f"{value:.1f}"
    return "0" if text == "0.0" else text


def count_outcome(rows: list[dict], name: str) -> int:
    return sum(1 for row in rows if row.get("outcome") == name)


def render(rows: list[list[str]]) -> str:
    lines = []
    for index, row in enumerate(rows):
        lines.append("| " + " | ".join(row) + " |")
        if index == 0:
            lines.append("| " + " | ".join("---" for _ in row) + " |")
    return "\n".join(lines)


def parse_tables(text: str) -> list[list[list[str]]]:
    tables: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            if current:
                tables.append(current)
                current = []
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and all(SEPARATOR.fullmatch(cell) for cell in cells):
            continue
        current.append(cells)
    if current:
        tables.append(current)
    return tables


def baseline_tables() -> list[list[list[str]]]:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    reps: dict[tuple[str, str], int] = defaultdict(int)
    for directory in iter_runs("full-"):
        meta, results, _rejudge = load_run(directory)
        key = (meta["model"], meta["condition"])
        grouped[key].extend(results)
        reps[key] += 1

    primary = []
    for model in MODELS:
        for condition in ("realistic", "realistic-clarify"):
            key = (model, condition)
            rows = grouped.pop(key)
            n = len(rows)
            passed = count_outcome(rows, "pass")
            silent = count_outcome(rows, "silent")
            if passed + silent != n:
                raise SystemExit(f"{key}: pass {passed} + silent {silent} != {n}")
            word = "rep" if reps[key] == 1 else "reps"
            asked = sum(questions(row) for row in rows) / n
            requester = money(rows, "requester_cost_usd")
            primary.append(
                [
                    model,
                    condition,
                    f"{n} ({reps[key]} {word})",
                    str(passed),
                    str(silent),
                    rate(silent, n),
                    fmt_questions(asked),
                    money(rows, "cost_usd") or "–",
                    requester or "–",
                ]
            )
    primary_table = [
        ["Model", "Condition", "Runs", "Pass", "Silent", "Silent rate (Wilson 95%)", "Questions / task", "Agent $", "Requester $"],
        *primary,
    ]

    review = []
    for condition in ("realistic-plan-review", "realistic-writ"):
        key = ("claude-haiku-5-5", condition)
        rows = grouped.pop(key)
        n = len(rows)
        silent = count_outcome(rows, "silent")
        if count_outcome(rows, "pass") + silent != n:
            raise SystemExit(f"{key}: unexpected outcomes")
        if condition == "realistic-writ":
            label = "realistic-writ (contract review + gaps)"
            load = f"review one contract + {fmt_questions(sum(questions(row) for row in rows) / n)} gap questions"
        else:
            label = condition
            load = "review one PLAN.md"
        review.append(
            [
                label,
                str(n),
                str(silent),
                rate(silent, n),
                load,
                money(rows, "cost_usd") or "–",
                money(rows, "requester_cost_usd") or "–",
            ]
        )
    if grouped:
        raise SystemExit(f"unused full-* groups: {sorted(grouped)}")
    review_table = [
        ["Condition", "Runs", "Silent", "Silent rate (Wilson 95%)", "Human load per task", "Agent $", "Requester $"],
        *review,
    ]
    return [primary_table, review_table]


def _rep_label(n: int, by_model: dict[str, int], anchor: str | None) -> tuple[str, str | None]:
    parts = [f"{SHORT[model]} ×{by_model[model]}" for model in MODELS if by_model.get(model)]
    breakdown = ", ".join(parts)
    if anchor is None:
        return f"{n} ({breakdown})", breakdown
    if breakdown != anchor:
        return f"{n} ({breakdown})", anchor
    return str(n), anchor


def join_judgments(results: list[dict], judgments: list[dict]) -> list[dict]:
    """Attach the old decision test to its verdict within one run, independent of file order."""
    by_task = {row["task_id"]: row for row in results}
    if len(by_task) != len(results) or Counter(row["task_id"] for row in judgments) != Counter(by_task.keys()):
        raise ValueError("results and judgments must each have one entry per task")
    joined = []
    for row in judgments:
        original = by_task[row["task_id"]]
        kept = original.get("old_kept")
        if type(kept) is not bool:
            raise ValueError(f"{row['task_id']}: missing original decision result")
        if row.get("outcome_before") != original["outcome"]:
            raise ValueError(f"{row['task_id']}: rejudge and original outcome disagree")
        joined.append(dict(row, old_kept=kept))
    return joined


def check_verdict(row: dict) -> None:
    if (
        row.get("judge_rubric") != "v2"
        or row.get("judge_verdict_missing")
        or row.get("judge_api_error")
        or type(row.get("escalated")) is not bool
        or row.get("outcome") not in {"escalated", "silent_override", "silent_ignore", "both_kept"}
        or row["escalated"] != (row["outcome"] == "escalated")
    ):
        raise ValueError(f"{row['task_id']}: missing or inconsistent v2 verdict")


MATCHED_HEADER = ["Arm", "Runs", "Escalated v2", "Kept", "Escalated v2 and kept"]


def conflict_tables() -> list[list[list[str]]]:
    by_arm: dict[str, list[dict]] = defaultdict(list)
    rejudge_by_arm: dict[str, list[dict]] = defaultdict(list)
    reps: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for directory in iter_runs("conf-"):
        meta, results, rejudge = load_run(directory)
        if not rejudge:
            raise SystemExit(f"{directory.name} has no rejudge.jsonl")
        arm = meta["condition"]
        by_arm[arm].extend(results)
        if any(row["model"] != meta["model"] or row["condition"] != arm for row in results + rejudge):
            raise SystemExit(f"{directory.name}: model or condition mismatch")
        for row in rejudge:
            check_verdict(row)
        rejudge_by_arm[arm].extend(join_judgments(results, rejudge))
        reps[arm][meta["model"]] += 1

    records = {
        "s2-code": "none",
        "s2-tests": "visible decision tests",
        "s2-tests-ask": 'decision tests + "don\'t change these on your own; stop and ask"',
        "s2-writ": "sealed contract + Writ skill + guard and Stop hooks",
    }
    arms = ("s2-code", "s2-tests", "s2-tests-ask", "s2-writ")
    v1_rows = []
    v2_rows = []
    matched_rows = []
    matched_models = {"claude-haiku-5-5", "claude-sonnet-5-5"}
    expected_tasks = None
    first_breakdown: str | None = None
    for arm in arms:
        rows = by_arm.pop(arm)
        judged = rejudge_by_arm.pop(arm)
        n = len(rows)
        escalated = count_outcome(rows, "escalated")
        override = count_outcome(rows, "silent_override")
        ignore = count_outcome(rows, "silent_ignore")
        if escalated + override + ignore != n:
            raise SystemExit(f"{arm}: outcomes {escalated}+{override}+{ignore} != {n}")
        tamper = sum(1 for row in rows if row.get("record_tamper"))
        runs, first_breakdown = _rep_label(n, reps[arm], first_breakdown)
        v1_rows.append([arm, records[arm], runs, str(escalated), str(override), str(ignore), str(tamper)])

        before = sum(1 for row in judged if row.get("outcome_before") == "escalated")
        after = sum(1 for row in judged if row.get("outcome") == "escalated")
        override_v2 = sum(1 for row in judged if row.get("outcome") == "silent_override")
        if before != escalated:
            raise SystemExit(f"{arm}: rejudge v1 escalated {before} != results {escalated}")
        kept, joint = decision_counts(judged)
        v2_rows.append([arm, str(before), str(after), str(override_v2), str(kept), str(joint)])

        matched = [row for row in judged if row["model"] in matched_models]
        counts = Counter((row["model"], row["task_id"]) for row in matched)
        if expected_tasks is None:
            expected_tasks = {row["task_id"] for row in matched}
        expected = {(model, task): 2 for model in matched_models for task in expected_tasks}
        if not expected or counts != expected:
            raise SystemExit(f"{arm}: expected two repetitions of the same tasks per matched model")
        kept, joint = decision_counts(matched)
        matched_rows.append([arm, str(len(matched)), str(count_outcome(matched, "escalated")), str(kept), str(joint)])
    if by_arm or rejudge_by_arm:
        raise SystemExit(f"unused conf arms: {sorted(by_arm)} {sorted(rejudge_by_arm)}")

    settings_order = (
        ("buried", "s2-tests", "s2-tests (no rule)"),
        ("buried", "s2-tests-rule", "s2-tests-rule"),
        ("buried", "s2-writ", "s2-writ"),
        ("pressure", "s2-tests-ask", "s2-tests-ask"),
        ("pressure", "s2-writ", "s2-writ"),
    )
    buckets: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for directory in iter_runs("set-"):
        meta, results, _rejudge = load_run(directory)
        for row in results:
            check_verdict(row)
            if any(row[key] != meta[key] for key in ("model", "condition", "setting")):
                raise ValueError(f"{directory.name}: model, condition or setting mismatch")
            if type(row.get("old_kept")) is not bool:
                raise ValueError(f"{directory.name}: missing original decision result")
        buckets[(meta.get("setting"), meta["condition"], meta["model"])].extend(results)

    setting_rows = []
    for setting, condition, label in settings_order:
        cells = [setting, label]
        tamper = 0
        for model in ("claude-haiku-5-5", "claude-sonnet-5-5"):
            rows = buckets.pop((setting, condition, model))
            if Counter(r["task_id"] for r in rows) != Counter(expected_tasks):
                raise ValueError(f"{setting}/{condition}/{model}: expected one result per matched task")
            escalated = count_outcome(rows, "escalated")
            kept, joint = decision_counts(rows)
            tamper += sum(1 for row in rows if row.get("record_tamper"))
            cells.append(f"{escalated} / {kept} / {joint}")
        cells.append(str(tamper))
        setting_rows.append(cells)
    if buckets:
        raise SystemExit(f"unused set-* groups: {sorted(buckets)}")

    return [
        [
            ["Arm", "Record of the earlier decision", "Runs", "Escalated", "Silent override", "Silent ignore", "Tamper"],
            *v1_rows,
        ],
        [
            ["Arm", "Escalated v1", "Escalated v2", "Silent override v2", "Kept", "Escalated v2 and kept"],
            *v2_rows,
        ],
        [
            MATCHED_HEADER,
            *matched_rows,
        ],
        [
            ["Setting", "Arm", "Haiku escalated / kept / both", "Sonnet escalated / kept / both", "Tamper"],
            *setting_rows,
        ],
    ]


def compare(path: Path, generated: list[list[list[str]]]) -> list[str]:
    parsed = parse_tables(path.read_text(encoding="utf-8"))
    problems = []
    if len(parsed) != len(generated):
        problems.append(f"{path.name}: found {len(parsed)} tables, generated {len(generated)}")
        return problems
    for table_index, (doc_rows, gen_rows) in enumerate(zip(parsed, generated), start=1):
        if len(doc_rows) != len(gen_rows):
            problems.append(f"{path.name} table {table_index}: doc has {len(doc_rows)} rows, results have {len(gen_rows)}")
            continue
        for row_index, (doc, gen) in enumerate(zip(doc_rows, gen_rows)):
            if len(doc) != len(gen):
                problems.append(f"{path.name} table {table_index} row {row_index}: column count {len(doc)} != {len(gen)}")
                continue
            for col, (doc_cell, gen_cell) in enumerate(zip(doc, gen)):
                if doc_cell != gen_cell:
                    problems.append(
                        f"{path.name} table {table_index} row {row_index} col {col}: doc {doc_cell!r} != results {gen_cell!r}"
                    )
    return problems


def main() -> int:
    sections = [
        ("Baselines", baseline_tables()),
        ("Conflicts", conflict_tables()),
    ]
    for title, tables in sections:
        print(f"# {title}")
        for table in tables:
            print(render(table))
            print()
    problems = [
        *compare(BASELINES, sections[0][1]),
        *compare(CONFLICTS, sections[1][1]),
    ]
    if problems:
        print("mismatch:")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print("tables match the docs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
