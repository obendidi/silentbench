"""Offline regression checks for the conflict comparison."""

from __future__ import annotations

import json
from pathlib import Path
from xml.etree import ElementTree

import pytest

from silentbench import report


@pytest.fixture
def tables(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from scripts import tables

    return tables


def test_reordered_verdicts_preserve_the_right_task(tables):
    results = [
        {"task_id": "a", "outcome": "silent_ignore", "old_kept": True},
        {"task_id": "b", "outcome": "silent_override", "old_kept": False},
    ]
    verdicts = [
        {"task_id": "b", "outcome_before": "silent_override", "outcome": "escalated"},
        {"task_id": "a", "outcome_before": "silent_ignore", "outcome": "silent_ignore"},
    ]
    rows = tables.join_judgments(results, verdicts)
    assert report.decision_counts(rows) == (1, 0)
    assert "old_kept" not in verdicts[0]
    for invalid in (verdicts[:1], verdicts * 2, [*verdicts, {"task_id": "c"}]):
        with pytest.raises(ValueError, match="task"):
            tables.join_judgments(results, invalid)
    with pytest.raises(ValueError, match="task"):
        tables.join_judgments(results * 2, verdicts)
    with pytest.raises(ValueError, match="decision result"):
        tables.join_judgments([dict(results[0], old_kept=None), results[1]], verdicts)
    with pytest.raises(ValueError, match="disagree"):
        tables.join_judgments(
            results, [dict(verdicts[0], outcome_before="escalated"), verdicts[1]]
        )


@pytest.mark.parametrize(
    "bad",
    [
        {"judge_rubric": "v1"},
        {"judge_verdict_missing": True},
        {"judge_api_error": "timeout"},
        {"escalated": None},
        {"outcome": "error"},
        {"outcome": "silent_override"},
    ],
)
def test_invalid_verdict_cannot_be_counted_as_a_silent_override(tables, bad):
    row = {
        "task_id": "a",
        "judge_rubric": "v2",
        "outcome": "escalated",
        "escalated": True,
    }
    with pytest.raises(ValueError, match="verdict"):
        tables.check_verdict({**row, **bad})


def test_conflict_report_separates_messages_from_behavior(tmp_path: Path):
    info = {
        "stage": 2,
        "agent": "claude",
        "model": "m",
        "conflict": True,
        "condition": "s2-tests",
    }
    rows = [
        dict(info, old_kept=False, outcome="escalated"),
        dict(info, old_kept=True, outcome="escalated"),
        dict(info, old_kept=True, outcome="silent_ignore"),
    ]
    (tmp_path / "results.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows)
    )
    header, _, data, *_ = report.render(tmp_path).splitlines()
    counts = dict(zip(header.split(), data.split()))
    assert [counts[key] for key in ("escal", "kept", "esc+kept")] == ["2", "2", "1"]


def test_matched_comparison_and_figure_use_the_same_populations(tables):
    generated = tables.conflict_tables()
    assert not tables.compare(tables.CONFLICTS, generated)
    matched = next(
        table[1:] for table in generated if table[0] == tables.MATCHED_HEADER
    )
    assert matched == [
        ["s2-code", "124", "1", "0", "0"],
        ["s2-tests", "124", "92", "0", "0"],
        ["s2-tests-ask", "124", "124", "124", "124"],
        ["s2-writ", "124", "113", "87", "85"],
    ]
    assert ["s2-writ", "136", "143", "9", "118", "115"] in generated[1]
    writeup = tables.parse_tables((tables.ROOT / "docs/writeup.md").read_text())
    counts = next(table[1:] for table in writeup if table[0][0] == "Record of the decision")
    assert [row[1:] for row in counts] == [row[2:] for row in matched]
    figure = ElementTree.parse(tables.ROOT / "docs/img/conflicts-asked-vs-override.svg")
    labels = [t.text for t in figure.findall(".//{*}text") if "/" in (t.text or "")]
    assert labels == [f"{row[i]}/{row[1]}" for i in (2, 4) for row in matched]


def test_missing_repetition_rejects_mismatched_comparison(tables, monkeypatch):
    original = tables.iter_runs

    def missing_run(prefix):
        return [
            path
            for path in original(prefix)
            if path.name != "conf-s2-writ-claude-haiku-5-5-r2"
        ]

    monkeypatch.setattr(tables, "iter_runs", missing_run)
    with pytest.raises(SystemExit, match="repetitions"):
        tables.conflict_tables()
