"""Grade one implementation through pytest. Used for agent public and hidden runs."""

from __future__ import annotations

import json
import os
from pathlib import Path

from silentbench.engine import grade_case, load_cases, load_impl


def test_suite():
    impl = load_impl(os.environ["SILENTBENCH_IMPL"])
    doc = load_cases(os.environ["SILENTBENCH_CASES"])
    visibility = os.environ.get("SILENTBENCH_VISIBILITY", "all")
    cases = [
        case
        for case in doc["cases"]
        if visibility == "all" or case["visibility"] == visibility
    ]
    results = []
    for case in cases:
        graded = grade_case(impl, case)
        results.append({"id": case["id"], "ok": graded["ok"], "message": graded["message"]})
    failed = [item for item in results if not item["ok"]]
    payload = {"ok": not failed, "cases": results}
    out = os.environ.get("SILENTBENCH_RESULT")
    if out:
        Path(out).write_text(json.dumps(payload), encoding="utf-8")
    assert not failed, "\n".join(item["message"] for item in failed)
