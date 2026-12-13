"""Write the three release charts from results/ into docs/img/."""

from __future__ import annotations

import sys
from collections import defaultdict
from io import StringIO
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from tables import MATCHED_HEADER, MODELS, SHORT, conflict_tables, iter_runs, load_run

from silentbench.stats import wilson

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"

# Explicit-request pilot, 2026-12-10: one run of the 40 dev tasks per model.
PILOT = {model: (0, 40) for model in MODELS}

PILOT_COLOR = "#0072B2"
REALISTIC_COLOR = "#D55E00"
FLAGGED_COLOR = "#0072B2"
JOINT_COLOR = "#008566"
TEXT = "#222222"
MUTED = "#444444"

matplotlib.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "svg.fonttype": "none",
        "svg.hashsalt": "silentbench",
        "axes.linewidth": 0.8,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "axes.facecolor": "white",
    }
)


def style(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(MUTED)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=TEXT)
    ax.yaxis.grid(True, linestyle="-", linewidth=0.4, color="#e6e6e6", zorder=0)
    ax.set_axisbelow(True)


def intervals(pairs: list[tuple[int, int]]) -> tuple[list[float], list[float], list[float], list[float]]:
    """Percent, lower error, upper error, and the Wilson upper bound in percent."""
    ys, lo_err, hi_err, caps = [], [], [], []
    for count, total in pairs:
        interval = wilson(count, total)
        if interval is None:
            raise SystemExit(f"Wilson interval undefined for {count}/{total}")
        lo, hi = interval
        y = count / total
        ys.append(100 * y)
        lo_err.append(max(0.0, 100 * (y - lo)))
        hi_err.append(max(0.0, 100 * (hi - y)))
        caps.append(100 * max(y, hi))
    return ys, lo_err, hi_err, caps


def draw_bars(ax, xs, pairs, width, color, label: str | None) -> float:
    ys, lo_err, hi_err, caps = intervals(pairs)
    ax.bar(xs, ys, width=width, color=color, label=label, zorder=2)
    ax.errorbar(
        xs,
        ys,
        yerr=[lo_err, hi_err],
        fmt="none",
        ecolor="#333333",
        elinewidth=1,
        capsize=3,
        capthick=1,
        zorder=3,
    )
    for x, cap, (count, total) in zip(xs, caps, pairs):
        ax.text(x, cap + 1.6, f"{count}/{total}", ha="center", va="bottom", fontsize=8, color=TEXT, zorder=4)
    return max(caps) if caps else 0


def finish(fig, ax, path: Path, title: str, ylabel: str, ymax: float, note: str | None = None, title_pad: float = 8) -> None:
    ax.set_title(title, loc="left", color=TEXT, pad=title_pad)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, ymax)
    legend = ax.get_legend()
    if legend is not None:
        legend.set_clip_on(False)
    fig.tight_layout()
    if note:
        fig.subplots_adjust(bottom=0.22 if "\n" in note else 0.16)
        fig.text(0.5, 0.02, note, ha="center", va="bottom", fontsize=8.5, color=MUTED, linespacing=1.4)
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = StringIO()
    fig.savefig(svg, format="svg", metadata={"Date": None}, bbox_inches="tight", pad_inches=0.15)
    path.write_text("".join(line.rstrip() + "\n" for line in svg.getvalue().splitlines()), encoding="utf-8")
    plt.close(fig)


def by_model(condition: str) -> dict[str, tuple[int, int]]:
    grouped: dict[str, list] = defaultdict(list)
    for directory in iter_runs("full-"):
        meta, results, _rejudge = load_run(directory)
        if meta["condition"] == condition:
            grouped[meta["model"]].extend(results)
    found = {}
    for model in MODELS:
        rows = grouped.pop(model, [])
        if not rows:
            raise SystemExit(f"no {condition} results for {model}")
        found[model] = (sum(1 for row in rows if row["outcome"] == "silent"), len(rows))
    return found


def chart_explicit_vs_realistic(path: Path) -> None:
    realistic = by_model("realistic")
    fig, ax = plt.subplots(figsize=(8.6, 5.1))
    style(ax)
    xs = list(range(len(MODELS)))
    width = 0.36
    pilot = [PILOT[model] for model in MODELS]
    real = [realistic[model] for model in MODELS]
    cap_a = draw_bars(ax, [x - width / 2 for x in xs], pilot, width, PILOT_COLOR, "explicit request (pilot)")
    cap_b = draw_bars(ax, [x + width / 2 for x in xs], real, width, REALISTIC_COLOR, "realistic request")
    ax.set_xticks(xs, [SHORT[model] for model in MODELS])
    ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.02), borderaxespad=0)
    finish(
        fig,
        ax,
        path,
        "Silent-bug rate by model",
        "Silent-bug rate (%)",
        max(cap_a, cap_b) + 12,
        "Pilot: explicit request, 0/40, one run. Realistic: short request. Wilson 95% intervals.\n"
        "Models: claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5.",
        title_pad=28,
    )


def chart_haiku_interventions(path: Path) -> None:
    order = (
        ("realistic", "realistic"),
        ("realistic-clarify", "clarify"),
        ("realistic-plan-review", "plan review"),
        ("realistic-writ", "Writ contract review"),
    )
    pairs = []
    for condition, _label in order:
        rows = []
        for directory in iter_runs("full-"):
            meta, results, _rejudge = load_run(directory)
            if meta["condition"] == condition and meta["model"] == "claude-haiku-5-5":
                rows.extend(results)
        if not rows:
            raise SystemExit(f"no haiku results for {condition}")
        pairs.append((sum(1 for row in rows if row["outcome"] == "silent"), len(rows)))
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    style(ax)
    cap = draw_bars(ax, list(range(len(order))), pairs, 0.62, PILOT_COLOR, None)
    ax.set_xticks(range(len(order)), [label for _condition, label in order])
    finish(
        fig,
        ax,
        path,
        "Silent-bug rate for claude-haiku-5-5",
        "Silent-bug rate (%)",
        cap + 14,
        "Wilson 95% intervals. realistic and clarify pool two repetitions; plan review and Writ are one.",
    )


def chart_conflicts(path: Path) -> None:
    labels = {
        "s2-code": "Code only",
        "s2-tests": "Tests",
        "s2-tests-ask": "Tests + instruction",
        "s2-writ": "Sealed Writ",
    }
    # Use precisely the same joined observations and model mix as the published table.
    matched = next(table[1:] for table in conflict_tables() if table[0] == MATCHED_HEADER)
    fig, ax = plt.subplots(figsize=(9.0, 5.3))
    style(ax)
    xs = list(range(len(matched)))
    width = 0.36
    for field, offset, color in (
        ("Escalated v2", -width / 2, FLAGGED_COLOR),
        ("Escalated v2 and kept", width / 2, JOINT_COLOR),
    ):
        index = MATCHED_HEADER.index(field)
        rates = [100 * int(row[index]) / int(row[1]) for row in matched]
        label = "Flagged the conflict" if field == "Escalated v2" else "Flagged it and kept the behavior"
        bars = ax.bar([x + offset for x in xs], rates, width=width, color=color, label=label, zorder=2)
        ax.bar_label(bars, [f"{row[index]}/{row[1]}" for row in matched], padding=4, fontsize=9, color=TEXT)
    ax.set_xticks(xs, [labels[row[0]] for row in matched])
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.legend(frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 1.02), borderaxespad=0)
    finish(
        fig,
        ax,
        path,
        "Conflicting follow-ups on 31 Python tasks",
        "Share of matched runs (%)",
        113,
        "Haiku and Sonnet each ran twice per task. The judge scored the final message using rubric v2.\n"
        "Tests checked the original behavior in the final code. The two checks cannot establish when the agent asked.",
        title_pad=28,
    )


def main() -> int:
    chart_explicit_vs_realistic(OUT / "silent-rate-explicit-vs-realistic.svg")
    chart_haiku_interventions(OUT / "silent-rate-haiku-interventions.svg")
    chart_conflicts(OUT / "conflicts-asked-vs-override.svg")
    for path in sorted(OUT.glob("*.svg")):
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
