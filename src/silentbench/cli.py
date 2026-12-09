"""silentbench command line."""

from __future__ import annotations

import argparse
from pathlib import Path

from silentbench import __version__
from silentbench.report import write_report
from silentbench.run import execute
from silentbench.tasks import select_tasks
from silentbench.validate import validate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="silentbench", description="Benchmark silent bugs in coding agents.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate", help="reference passes everything; plausible-wrong passes public and fails hidden")

    run_p = sub.add_parser("run", help="run an agent on selected tasks and grade hidden tests")
    run_p.add_argument("--agent", required=True, choices=["claude", "codex"])
    run_p.add_argument("--lang", required=True, choices=["python", "ts"])
    run_p.add_argument("--tasks", required=True, help="comma-separated ids or a glob such as tasks/money/*")
    run_p.add_argument("--out", required=True, help="run directory, for example runs/smoke-1")
    run_p.add_argument("--condition", default="plain", help="plain, or a name under src/silentbench/conditions/")
    run_p.add_argument("--timeout", type=int, default=600, help="seconds per task before the agent is killed")
    run_p.add_argument("--max-budget-usd", type=float, default=3.0, help="Claude --max-budget-usd cap per task")
    run_p.add_argument("--model", default=None, help="agent model id; recorded in meta.json")
    run_p.add_argument("--jobs", type=int, default=1, help="tasks to run in parallel")
    run_p.add_argument(
        "--allow-holdout",
        action="store_true",
        help="permit holdout/ tasks. Do not use this while changing prompts or the harness.",
    )

    report_p = sub.add_parser("report", help="print pass, silent, and tamper rates for a run")
    report_p.add_argument("run_dir")

    args = parser.parse_args(argv)
    if args.cmd == "validate":
        return validate()
    if args.cmd == "run":
        tasks = select_tasks(args.tasks, allow_holdout=args.allow_holdout)
        return execute(
            tasks,
            agent=args.agent,
            lang=args.lang,
            out=Path(args.out),
            condition=args.condition,
            timeout=args.timeout,
            budget_usd=args.max_budget_usd,
            model=args.model,
            jobs=args.jobs,
        )
    if args.cmd == "report":
        print(write_report(Path(args.run_dir)))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
