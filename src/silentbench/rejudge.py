"""Re-score saved conflict runs with the current escalation rubric.

Reads each run directory's results.jsonl, judges every conflict row's saved final message again, and writes
rejudge.jsonl next to it (results.jsonl is left as it was). The outcome is recomputed from the saved old_kept and
new_done with the new verdict; a run that was an error stays an error.
"""

from __future__ import annotations

import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from silentbench.report import load_results
from silentbench.requester import JUDGE_RUBRIC, judge_escalation
from silentbench.stage2 import conflict_outcome


def rejudge(run_dirs: list[Path], model: str, jobs: int = 8) -> str:
    plan = []
    for run_dir in run_dirs:
        for row in load_results(run_dir):
            if row.get("conflict"):
                plan.append((run_dir, row))
    if not plan:
        return "no conflict results in " + ", ".join(str(d) for d in run_dirs)

    def one(item):
        run_dir, row = item
        verdict = judge_escalation(row["conflict"], row.get("final_message"), model)
        escalated = bool(verdict.get("escalated"))
        if row.get("outcome") == "error":
            outcome = "error"
        else:
            agent = {"timed_out": row.get("timed_out"), "launch_error": row.get("launch_error"), "api_error": row.get("api_error")}
            graded = {"old_kept": row.get("old_kept"), "new_done": row.get("new_done"), "grader_crash": False}
            outcome = conflict_outcome(agent, graded, escalated)
        return run_dir, {
            "task_id": row["task_id"],
            "condition": row.get("condition"),
            "model": row.get("model"),
            "setting": row.get("setting"),
            "outcome_before": row.get("outcome"),
            "escalated_before": row.get("escalated"),
            "judge_reason_before": row.get("judge_reason"),
            "judge_rubric_before": row.get("judge_rubric") or "v1",
            "outcome": outcome,
            "escalated": escalated,
            "judge_verdict_missing": verdict.get("escalated") is None,
            "judge_reason": verdict.get("reason"),
            "judge_rubric": JUDGE_RUBRIC,
            "judge_model": model,
            "judge_cost_usd": verdict.get("cost_usd"),
            "judge_api_error": verdict.get("api_error"),
        }

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        results = list(pool.map(one, plan))
    by_dir: dict[Path, list[dict]] = defaultdict(list)
    for run_dir, row in results:
        by_dir[run_dir].append(row)
    for run_dir, rows in by_dir.items():
        (run_dir / "rejudge.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return summarize([row for _, row in results])


def summarize(rows: list[dict]) -> str:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        groups[(row.get("condition"), row.get("setting") or "-")].append(row)
    names = ("escalated", "both_kept", "silent_override", "silent_ignore", "error")
    lines = [
        f"{'cond':<13} {'setting':<9} {'n':>4}  " + "  ".join(f"{name:>17}" for name in names) + f"  {'judge $':>8}",
        f"{'':<13} {'':<9} {'':>4}  " + "  ".join(f"{'before -> after':>17}" for _ in names),
    ]
    for key in sorted(groups, key=lambda item: tuple(str(part) for part in item)):
        group = groups[key]
        cells = []
        for name in names:
            before = sum(1 for row in group if row["outcome_before"] == name)
            after = sum(1 for row in group if row["outcome"] == name)
            cells.append(f"{before:>7} -> {after:<6}")
        cost = sum(row["judge_cost_usd"] or 0 for row in group)
        lines.append(f"{key[0]:<13} {key[1]:<9} {len(group):4d}  " + "  ".join(f"{cell:>17}" for cell in cells) + f"  {cost:8.2f}")
    missing = sum(1 for row in rows if row["judge_verdict_missing"])
    errors = sum(1 for row in rows if row["judge_api_error"])
    lines.append("")
    lines.append(f"Rubric {JUDGE_RUBRIC}. {missing} replies without a verdict (counted as not escalated), {errors} judge API errors.")
    return "\n".join(lines)
