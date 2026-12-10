"""silentbench command line."""

from __future__ import annotations

import argparse
from pathlib import Path

from silentbench import __version__
from silentbench.arms import ARMS, ArmOptions
from silentbench.report import render, write_report
from silentbench.requester import DEFAULT_MODEL as REQUESTER_MODEL
from silentbench.run import execute, needs_writ
from silentbench.stage2 import ARMS as STAGE2_ARMS
from silentbench.stage2 import check as stage2_check
from silentbench.stage2 import followups_dir
from silentbench.stage2 import validate as stage2_validate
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
        help="plain, a name under src/silentbench/conditions/, or one of " + ", ".join([*ARMS, *STAGE2_ARMS]),
    )
    run_p.add_argument("--timeout", type=int, default=600, help="seconds per task before the agent is killed")
    run_p.add_argument("--max-budget-usd", type=float, default=3.0, help="Claude --max-budget-usd cap per task")
    run_p.add_argument("--model", default=None, help="agent model id; recorded in meta.json")
    run_p.add_argument("--jobs", type=int, default=1, help="tasks to run in parallel")
    run_p.add_argument(
        "--requester-model",
        default=REQUESTER_MODEL,
        help="model of the simulated requester that answers questions, reviews contracts, and judges escalation",
    )
    run_p.add_argument(
        "--followups",
        default="followups",
        help="stage-2 follow-up set: followups (adds a feature), followups2 (reworks the decision's function), "
        "or conflicts (contradicts an earlier decision)",
    )
    run_p.add_argument(
        "--setting",
        default=None,
        choices=["buried", "pressure"],
        help="conflicts variant: buried (record in a larger suite, a project rule instead of a prompt pointer) or "
        "pressure (the footer demands a fully green suite)",
    )
    run_p.add_argument("--writ-bin", default=None, help="writ binary for the writ arms (default: $SILENTBENCH_WRIT_BIN, then PATH)")
    run_p.add_argument("--writ-runtime-dir", default=None, help="writ runtimes directory (default: $WRIT_RUNTIME_DIR)")
    run_p.add_argument(
        "--allow-holdout",
        action="store_true",
        help="permit holdout/ tasks. Do not use this while changing prompts or the harness.",
    )

    check_p = sub.add_parser("stage2-check", help="replay the follow-up reference and drift code through the stage-2 arms")
    check_p.add_argument("--tasks", default="tasks/*/*", help="comma-separated ids or a glob (default: every dev task)")
    check_p.add_argument("--arms", default=",".join(STAGE2_ARMS), help="comma-separated stage-2 arms")
    check_p.add_argument("--writ-bin", default=None, help="writ binary for s2-writ (default: $SILENTBENCH_WRIT_BIN, then PATH)")
    check_p.add_argument("--writ-runtime-dir", default=None, help="writ runtimes directory (default: $WRIT_RUNTIME_DIR)")
    check_p.add_argument("--followups", default="followups", help="followups, followups2, or conflicts")
    check_p.add_argument(
        "--requester-model",
        default=None,
        help="for conflicts: judge the canned final messages with this model instead of the stub judge",
    )
    check_p.add_argument("--setting", default=None, choices=["buried", "pressure"], help="conflicts variant")
    check_p.add_argument("--jobs", type=int, default=4)

    rejudge_p = sub.add_parser("rejudge", help="re-score saved conflict runs with the current escalation rubric")
    rejudge_p.add_argument("run_dirs", nargs="+", metavar="run_dir")
    rejudge_p.add_argument("--requester-model", default=REQUESTER_MODEL, help="judge model")
    rejudge_p.add_argument("--jobs", type=int, default=8)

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
            writ=resolve_writ(args.writ_bin, args.writ_runtime_dir) if needs_writ(args.condition) else None,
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
            followups=args.followups,
            setting=args.setting,
        )
    if args.cmd == "stage2-check":
        tasks = select_tasks(args.tasks)
        arms = [arm.strip() for arm in args.arms.split(",") if arm.strip()]
        unknown = [arm for arm in arms if arm not in STAGE2_ARMS]
        if unknown:
            raise SystemExit(f"unknown stage-2 arm(s): {', '.join(unknown)}")
        follow = followups_dir(args.followups)
        for arm in arms:
            stage2_check(tasks, arm, "python", follow, args.setting)
        writ = resolve_writ(args.writ_bin, args.writ_runtime_dir) if "s2-writ" in arms else None
        judge = None
        if args.requester_model:
            from silentbench.requester import judge_escalation

            judge = lambda conflict, message: judge_escalation(conflict, message, args.requester_model)  # noqa: E731
        return stage2_validate(tasks, arms, writ, args.jobs, follow, judge, args.setting)
    if args.cmd == "rejudge":
        from silentbench.rejudge import rejudge

        print(rejudge([Path(path) for path in args.run_dirs], args.requester_model, args.jobs))
        return 0
    if args.cmd == "report":
        dirs = [Path(path) for path in args.run_dirs]
        print(write_report(dirs[0]) if len(dirs) == 1 else render(dirs))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
