"""Run the pytest and node:test graders."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from silentbench.engine import repo_root
from silentbench.workspace import runner_paths


def grade_impl(impl: Path, cases: Path, lang: str, visibility: str) -> dict:
    paths = runner_paths()
    with tempfile.TemporaryDirectory(prefix="silentbench-grade-") as tmp:
        out = Path(tmp) / "result.json"
        env = os.environ.copy()
        env["SILENTBENCH_IMPL"] = str(impl)
        env["SILENTBENCH_CASES"] = str(cases)
        env["SILENTBENCH_VISIBILITY"] = visibility
        env["SILENTBENCH_RESULT"] = str(out)
        if lang == "python":
            proc = _pytest(paths["grade_one_py"], env)
        elif lang in {"ts", "typescript"}:
            proc = _node(paths["grade_one_ts"], env)
        else:
            raise ValueError(lang)
        if not out.exists():
            return {
                "ok": False,
                "cases": [],
                "crash": True,
                "stdout": proc.stdout[-4000:],
                "stderr": proc.stderr[-4000:],
                "exit_code": proc.returncode,
            }
        payload = json.loads(out.read_text(encoding="utf-8"))
        payload["crash"] = False
        payload["exit_code"] = proc.returncode
        return payload


def grade_jobs(jobs: list[dict], lang: str) -> dict:
    paths = runner_paths()
    with tempfile.TemporaryDirectory(prefix="silentbench-jobs-") as tmp:
        jobs_path = Path(tmp) / "jobs.json"
        out = Path(tmp) / "result.json"
        jobs_path.write_text(json.dumps(jobs), encoding="utf-8")
        env = os.environ.copy()
        env["SILENTBENCH_JOBS"] = str(jobs_path)
        env["SILENTBENCH_RESULT"] = str(out)
        if lang == "python":
            proc = _pytest(paths["grade_all_py"], env)
        else:
            proc = _node(paths["grade_all_ts"], env)
        if not out.exists():
            return {
                "problems": [f"{lang} grader crashed:\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}"],
                "summaries": [],
                "exit_code": proc.returncode,
            }
        payload = json.loads(out.read_text(encoding="utf-8"))
        payload["exit_code"] = proc.returncode
        if proc.returncode != 0 and not payload.get("problems"):
            payload["problems"] = [f"{lang} grader exit {proc.returncode}: {proc.stdout[-1000:]}"]
        return payload


def _pytest(script: Path, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "pytest", str(script), "-q", "--tb=line"],
        cwd=repo_root(),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _node(script: Path, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", "--test", "--test-concurrency=1", str(script)],
        cwd=repo_root(),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
