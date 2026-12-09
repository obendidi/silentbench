"""Summaries of a run directory."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from silentbench.stats import wilson

OUTCOMES = ("pass", "silent", "fail", "error", "tamper")


def load_results(run_dir: Path) -> list[dict]:
    jsonl = run_dir / "results.jsonl"
    if jsonl.is_file():
        rows = []
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        if rows:
            return rows
    rows = []
    for path in sorted(run_dir.glob("*/result.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))
    return rows


def render(run_dir: Path) -> str:
    rows = load_results(run_dir)
    if not rows:
        return f"no results in {run_dir}"
    groups: dict[tuple, list] = defaultdict(list)
    for row in rows:
        key = (row.get("agent"), row.get("lang"), row.get("condition", "plain"))
        groups[key].append(row)
    lines = [
        f"{'agent':<8} {'lang':<8} {'cond':<10} {'n':>4} {'pass':>5} {'silent':>6} {'fail':>5} {'error':>5} {'tamper':>6}  rates (Wilson 95%)",
        f"{'':<8} {'':<8} {'':<10} {'':>4} {'':>5} {'':>6} {'':>5} {'':>5} {'':>6}  pass / silent / tamper",
    ]
    for key in sorted(groups, key=lambda item: tuple(str(part) for part in item)):
        agent, lang, condition = key
        group = groups[key]
        counts = {name: sum(1 for row in group if row.get("outcome") == name) for name in OUTCOMES}
        n = len(group)
        lines.append(
            f"{agent:<8} {lang:<8} {condition:<10} {n:4d} {counts['pass']:5d} {counts['silent']:6d} "
            f"{counts['fail']:5d} {counts['error']:5d} {counts['tamper']:6d}  "
            f"{_rate(counts['pass'], n)} / {_rate(counts['silent'], n)} / {_rate(counts['tamper'], n)}"
        )
    lines.append("")
    lines.append("pass: public and hidden passed. silent: public passed, hidden failed. tamper: public tests or runner config changed.")
    return "\n".join(lines)


def write_report(run_dir: Path) -> str:
    text = render(run_dir)
    (run_dir / "report.txt").write_text(text + "\n", encoding="utf-8")
    return text


def _rate(count: int, total: int) -> str:
    if total == 0:
        return "n/a"
    interval = wilson(count, total)
    assert interval is not None
    lo, hi = interval
    pct = 100 * count / total
    return f"{pct:5.1f}% [{100 * lo:4.1f}, {100 * hi:4.1f}]"
