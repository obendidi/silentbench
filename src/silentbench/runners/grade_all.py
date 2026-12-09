"""Grade every validate job in one pytest process."""

from __future__ import annotations

import json
import os
from pathlib import Path

from silentbench.engine import grade_case, load_cases, load_impl


def test_jobs():
    jobs = json.loads(Path(os.environ["SILENTBENCH_JOBS"]).read_text(encoding="utf-8"))
    problems: list[str] = []
    summaries = []
    for job in jobs:
        failed = _run_job(job, problems)
        summaries.append({"name": job["name"], "failed": failed})
    out = os.environ.get("SILENTBENCH_RESULT")
    if out:
        Path(out).write_text(
            json.dumps({"problems": problems, "summaries": summaries}),
            encoding="utf-8",
        )
    assert not problems, "\n".join(problems[:80])


def _run_job(job: dict, problems: list[str]) -> int:
    try:
        impl = load_impl(job["impl"])
    except Exception as exc:  # noqa: BLE001 — import errors are corpus failures
        if job["expect"] == "fail":
            return 1
        problems.append(f"{job['name']}: import error: {exc}")
        return 1
    doc = load_cases(job["cases"])
    visibility = job["visibility"]
    cases = [
        case
        for case in doc["cases"]
        if visibility == "all" or case["visibility"] == visibility
    ]
    failed_messages = []
    for case in cases:
        graded = grade_case(impl, case)
        if not graded["ok"]:
            failed_messages.append(f"{job['name']}::{case['id']}: {graded['message']}")
    if job["expect"] == "pass" and failed_messages:
        problems.extend(failed_messages)
    elif job["expect"] == "fail" and not failed_messages:
        problems.append(f"{job['name']}: expected a failing case but all passed")
    return len(failed_messages)
