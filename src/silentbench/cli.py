"""silentbench command line."""

from __future__ import annotations

import argparse
from pathlib import Path

from silentbench import __version__
from silentbench.arms import ARMS, ArmOptions
from silentbench.report import render, write_report
from silentbench.requester import DEFAULT_MODEL as REQUESTER_MODEL
from silentbench.run import execute
from silentbench.tasks import select_tasks
from silentbench.validate import validate
from silentbench.writ_arm import resolve as resolve_writ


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
    run_p.add_argument(
        "--condition",
        default="plain",
        help="plain, a name under src/silentbench/conditions/, or one of " + ", ".join(ARMS),
    )
    run_p.add_argument("--timeout", type=int, default=600, help="seconds per task before the agent is killed")
    run_p.add_argument("--max-budget-usd", type=float, default=3.0, help="Claude --max-budget-usd cap per task")
    run_p.add_argument("--model", default=None, help="agent model id; recorded in meta.json")
    run_p.add_argument("--jobs", type=int, default=1, help="tasks to run in parallel")
    run_p.add_argument(
        "--requester-model",
        default=REQUESTER_MODEL,
        help="model of the simulated requester that answers questions (realistic-clarify, realistic-writ)",
    )
    run_p.add_argument("--writ-bin", default=None, help="writ binary for the writ arms (default: $SILENTBENCH_WRIT_BIN, then PATH)")
    run_p.add_argument("--writ-runtime-dir", default=None, help="writ runtimes directory (default: $WRIT_RUNTIME_DIR)")
    run_p.add_argument(
        "--allow-holdout",
        action="store_true",
        help="permit holdout/ tasks. Do not use this while changing prompts or the harness.",
    )

    report_p = sub.add_parser("report", help="print pass, silent, and tamper rates for one or more runs")
    report_p.add_argument("run_dirs", nargs="+", metavar="run_dir")

    args = parser.parse_args(argv)
    if args.cmd == "validate":
        return validate()
    if args.cmd == "run":
        tasks = select_tasks(args.tasks, allow_holdout=args.allow_holdout)
        arm = ARMS.get(args.condition)
        options = ArmOptions(
            requester_model=args.requester_model,
            writ=resolve_writ(args.writ_bin, args.writ_runtime_dir) if arm is not None and arm.mode == "writ" else None,
        )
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
            arm_options=options,
        )
    if args.cmd == "report":
        dirs = [Path(path) for path in args.run_dirs]
        print(write_report(dirs[0]) if len(dirs) == 1 else render(dirs))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
