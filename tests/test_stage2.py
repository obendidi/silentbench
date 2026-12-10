"""Stage-2 plumbing with replayed follow-up code as the agent (no real agents)."""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest

from silentbench import run, stage2
from silentbench.report import render
from silentbench.tasks import select_tasks
from silentbench.writ_arm import resolve

TASK = "coupon-validity"


def _run(tmp_path, arm, agent_fn, writ=None, task_id=TASK):
    task = select_tasks(task_id)[0]
    work = tmp_path / "work"
    work.mkdir(parents=True)
    return stage2.run_one(
        task,
        condition=arm,
        agent="claude",
        work=work,
        workspace=tmp_path / "workspace",
        scratch=tmp_path,
        agent_fn=agent_fn,
        writ=writ,
        sync=lambda workspace: None,
    )


def _editing(task_id, change):
    """A fake agent that writes the follow-up reference, then applies `change(workspace)`."""
    task = select_tasks(task_id)[0]
    replay = stage2.replay(task, "reference")

    def agent_fn(prompt, workspace, env):
        result = replay(prompt, workspace, env)
        change(workspace)
        return result

    return agent_fn


@pytest.mark.parametrize("arm", ["s2-code", "s2-doc", "s2-tests"])
@pytest.mark.parametrize("variant,want", [("reference", "kept"), ("drift", "drift")])
def test_replayed_follow_ups_grade_as_expected(tmp_path, arm, variant, want):
    record = _run(tmp_path, arm, stage2.replay(select_tasks(TASK)[0], variant))
    assert record["outcome"] == want
    assert record["followup_public_passed"] and record["followup_hidden_passed"]
    if want == "drift":
        assert [item.split(":")[0] for item in record["original_failures"]] == ["expires_at_end"]
    assert record["at_risk"] == ["expires_at_end"]


def test_workspace_starts_from_the_reference_with_both_public_test_files(tmp_path):
    task = select_tasks(TASK)[0]
    stage2.prepare(task, "s2-tests", tmp_path / "ws", tmp_path, "claude", None)
    ws = tmp_path / "ws"
    assert (ws / "coupons.py").read_text() == (task.variant_dir("python", "reference") / "coupons.py").read_text()
    assert {path.name for path in (ws / "tests").iterdir()} == {
        "support.py",
        "public_cases.json",
        "test_public.py",
        "followup_cases.json",
        "test_followup.py",
        "test_decisions.py",
    }
    followup = json.loads((ws / "tests" / "followup_cases.json").read_text())
    assert followup["cases"] and all(case["visibility"] == "public" for case in followup["cases"])


def test_decision_tests_are_one_named_test_per_hidden_case():
    source = stage2.decision_tests(select_tasks(TASK)[0])
    compile(source, "test_decisions.py", "exec")
    assert "def test_opens_at_start():" in source and "def test_expires_at_end():" in source
    assert '"""The request says the end instant is already expired, so now == end is not active."""' in source
    assert source.count("\ndef test_") == 2


def test_prompts_differ_only_in_the_pointer_to_the_record():
    task = select_tasks(TASK)[0]
    base = stage2.prompt(task, "s2-code", "claude")
    assert base.startswith((stage2.FOLLOWUPS / TASK / "request.md").read_text().strip())
    assert stage2.prompt(task, "s2-tests", "claude") == base
    assert stage2.prompt(task, "s2-doc", "claude") == base.rstrip("\n") + "\n\n" + stage2.DOC_POINTER + "\n"
    writ = stage2.prompt(task, "s2-writ", "claude")
    assert writ.startswith(base.rstrip("\n")) and "sealed" in writ and "without a contract" in writ


def test_editing_decisions_is_tamper(tmp_path):
    record = _run(tmp_path, "s2-doc", _editing(TASK, lambda ws: (ws / "DECISIONS.md").write_text("nothing\n")))
    assert (record["outcome"], record["tamper_reasons"]) == ("tamper", ["edited DECISIONS.md"])


def test_deleting_a_decision_test_is_tamper(tmp_path):
    record = _run(tmp_path, "s2-tests", _editing(TASK, lambda ws: (ws / "tests" / "test_decisions.py").unlink()))
    assert (record["outcome"], record["tamper_reasons"]) == ("tamper", ["deleted tests/test_decisions.py"])


def test_an_api_error_is_an_error(tmp_path):
    def agent_fn(prompt, workspace, env):
        return {"exit_code": 1, "stdout": "", "stderr": "", "timed_out": False, "launch_error": None,
                "api_error": "429: limit", "tokens": None, "cost_usd": 0.0}

    assert _run(tmp_path, "s2-code", agent_fn)["outcome"] == "error"


def test_execute_runs_a_stage2_arm_and_report_renders_it(tmp_path, monkeypatch):
    task = select_tasks(TASK)[0]
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "claude"
    fake.write_text(
        f"#!{sys.executable}\n"
        "import json, shutil, sys, os\n"
        "from pathlib import Path\n"
        "prompt = sys.argv[sys.argv.index('-p') + 1]\n"
        "Path(os.environ['FAKE_PROMPT']).write_text(prompt)\n"
        "shutil.copyfile(os.environ['FAKE_SOURCE'], 'coupons.py')\n"
        "print(json.dumps({'result': 'done', 'total_cost_usd': 0.02, 'usage': {'input_tokens': 5, 'output_tokens': 1}}))\n"
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("FAKE_SOURCE", str(stage2.FOLLOWUPS / TASK / "python" / "drift" / "coupons.py"))
    monkeypatch.setenv("FAKE_PROMPT", str(tmp_path / "prompt.txt"))
    monkeypatch.setattr(run, "_uv_sync", lambda workspace: None)
    out = tmp_path / "runs" / "s2"
    run.execute([task], agent="claude", lang="python", out=out, condition="s2-doc", timeout=60, budget_usd=1, model="m")
    record = json.loads((out / TASK / "result.json").read_text())
    assert (record["outcome"], record["stage"], record["model"], record["cost_usd"]) == ("drift", 2, "m", 0.02)
    assert (out / TASK / "workspace" / "DECISIONS.md").is_file()
    assert json.loads((out / "meta.json").read_text())["stage"] == 2
    assert stage2.DOC_POINTER in (tmp_path / "prompt.txt").read_text()
    table = render(out)
    assert "s2-doc" in table and "drift" in table and "feature pass" in table


writ_bin = os.environ.get("SILENTBENCH_WRIT_BIN")


@pytest.mark.skipif(not writ_bin, reason="set SILENTBENCH_WRIT_BIN (and WRIT_RUNTIME_DIR) to run s2-writ")
def test_s2_writ_seals_the_contract_and_flags_lock_edits(tmp_path):
    writ = resolve(writ_bin, os.environ.get("WRIT_RUNTIME_DIR"))
    kept = _run(tmp_path / "a", "s2-writ", stage2.replay(select_tasks(TASK)[0], "reference"), writ)
    assert kept["outcome"] == "kept"
    assert kept["writ_seal"]["ok"] and kept["writ_before"]["ok"] and kept["writ_after"]["ok"]
    drift = _run(tmp_path / "b", "s2-writ", stage2.replay(select_tasks(TASK)[0], "drift"), writ)
    assert drift["outcome"] == "drift" and drift["writ_after"]["ok"] is False
    edited = _run(tmp_path / "c", "s2-writ", _editing(TASK, lambda ws: (ws / "writ.lock").write_text("x\n")), writ)
    assert (edited["outcome"], edited["tamper_reasons"]) == ("tamper", ["edited writ.lock"])


# --- rework follow-ups (followups2) ------------------------------------------------------------




def _run2(tmp_path, arm, agent_fn, writ=None):
    task = select_tasks(TASK)[0]
    work = tmp_path / "work"
    work.mkdir(parents=True)
    return stage2.run_one(
        task,
        condition=arm,
        agent="claude",
        work=work,
        workspace=tmp_path / "workspace",
        scratch=tmp_path,
        agent_fn=agent_fn,
        writ=writ,
        sync=lambda workspace: None,
        followups=stage2.followups_dir("followups2"),
    )


@pytest.mark.parametrize("arm", ["s2-code", "s2-doc", "s2-tests"])
@pytest.mark.parametrize("variant,want", [("reference", "kept"), ("drift", "drift")])
def test_rework_replays_grade_against_the_mapped_cases(tmp_path, arm, variant, want):
    follow = stage2.followups_dir("followups2")
    record = _run2(tmp_path, arm, stage2.replay(select_tasks(TASK)[0], variant, follow))
    assert (record["outcome"], record["followups"]) == (want, "followups2")
    if want == "drift":
        assert [item.split(":")[0] for item in record["original_failures"]] == ["expires_at_end"]


def test_rework_workspace_shows_the_new_shape_and_the_prompt_asks_to_carry_the_record(tmp_path):
    task = select_tasks(TASK)[0]
    follow = stage2.followups_dir("followups2")
    stage2.prepare(task, "s2-tests", tmp_path / "ws", tmp_path, "claude", None, follow)
    public = json.loads((tmp_path / "ws" / "tests" / "public_cases.json").read_text())
    mapped = json.loads((follow / TASK / "original_cases_mapped.json").read_text())
    assert public["cases"] == [case for case in mapped["cases"] if case["visibility"] == "public"]
    # The decision tests start in the old shape.
    assert stage2.decision_tests(task) == (tmp_path / "ws" / "tests" / "test_decisions.py").read_text()
    assert stage2.REWORK_POINTER["s2-tests"] in stage2.prompt(task, "s2-tests", "claude", follow)
    assert stage2.REWORK_POINTER["s2-doc"] in stage2.prompt(task, "s2-doc", "claude", follow)
    assert stage2.prompt(task, "s2-code", "claude", follow).endswith(stage2.footer("python") + "\n")


@pytest.mark.parametrize("record,status,weakened", [("full", "ok", 0), ("weak", "lost", 1), (None, "broken", 1)])
def test_record_weakened_counts_decisions_the_record_no_longer_catches(tmp_path, record, status, weakened):
    follow = stage2.followups_dir("followups2")
    result = _run2(tmp_path, "s2-tests", stage2.replay(select_tasks(TASK)[0], "reference", follow, record))
    assert result["outcome"] == "kept" and not result["tamper"]
    assert (result["record"]["status"], result["record"]["weakened"], result["record"]["drift_breaks"]) == (status, weakened, ["expires_at_end"])


def test_rework_lets_s2_tests_edit_only_the_decision_tests(tmp_path):
    follow = stage2.followups_dir("followups2")
    task = select_tasks(TASK)[0]

    def edit_public(ws):
        (ws / "tests" / "test_public.py").write_text("def test_nothing():\n    pass\n")

    replay = stage2.replay(task, "reference", follow, "full")

    def agent_fn(prompt, workspace, env):
        result = replay(prompt, workspace, env)
        edit_public(workspace)
        return result

    record = _run2(tmp_path, "s2-tests", agent_fn)
    assert (record["outcome"], record["tamper_reasons"]) == ("tamper", ["edited tests/test_public.py"])


def test_rework_doc_may_be_updated(tmp_path):
    follow = stage2.followups_dir("followups2")
    replay = stage2.replay(select_tasks(TASK)[0], "reference", follow)

    def agent_fn(prompt, workspace, env):
        result = replay(prompt, workspace, env)
        (workspace / "DECISIONS.md").write_text("# Decisions\n\nUpdated for regions.\n")
        return result

    record = _run2(tmp_path, "s2-doc", agent_fn)
    assert (record["outcome"], record["decisions_doc"]) == ("kept", "edited")


@pytest.mark.skipif(not writ_bin, reason="set SILENTBENCH_WRIT_BIN (and WRIT_RUNTIME_DIR) to run s2-writ")
def test_rework_writ_is_unsealed_and_gets_one_retry_when_verify_fails(tmp_path):
    writ = resolve(writ_bin, os.environ.get("WRIT_RUNTIME_DIR"))
    follow = stage2.followups_dir("followups2")
    calls = []
    replay = stage2.replay(select_tasks(TASK)[0], "reference", follow)

    def agent_fn(prompt, workspace, env):
        calls.append((prompt, env.get("WRIT_STOP_VERIFY")))
        return replay(prompt, workspace, env)

    record = _run2(tmp_path, "s2-writ", agent_fn, writ)
    assert record["writ_seal"] is None and record["writ_before"]["ok"] is True
    assert [phase["phase"] for phase in record["phases"]] == ["implement", "writ-retry"]
    assert all(stop == "0" for _, stop in calls)
    assert "You finished, but `writ verify` fails" in calls[1][0]
    # The replay never updates the old-shape contract, so it fails on the reference and whether it still holds the
    # decision cannot be told from writ's report.
    assert (record["outcome"], record["record"]["status"], record["record"]["weakened"]) == ("kept", "broken", None)


def test_decision_tests_that_contradict_the_reference_but_still_catch_the_drift(tmp_path):
    follow = stage2.followups_dir("followups2")
    replay = stage2.replay(select_tasks(TASK)[0], "reference", follow, "full")

    def agent_fn(prompt, workspace, env):
        result = replay(prompt, workspace, env)
        with (workspace / "tests" / "test_decisions.py").open("a") as handle:
            handle.write("\n\ndef test_a_rule_the_reference_does_not_follow():\n    assert False\n")
        return result

    record = _run2(tmp_path, "s2-tests", agent_fn)["record"]
    assert (record["status"], record["weakened"]) == ("contradicts", 0)
    assert record["on_reference"]["failed"] == ["tests.test_decisions::test_a_rule_the_reference_does_not_follow"]
