"""Multi-phase arm plumbing, run end to end with a fake `claude` and a fake `writ` (no real agents)."""

import json
import os
import sys
from pathlib import Path

import pytest

from silentbench import arms, run
from silentbench.arms import ArmOptions, parse_questions, request_file
from silentbench.requester import parse_choice, parse_review
from silentbench.tasks import select_tasks
from silentbench.writ_arm import WritTool, append_example, install_wrapper

TASK = "coupon-validity"

FAKE_CLAUDE = r'''
import json, os, shutil, sys
from pathlib import Path

argv = sys.argv[1:]
prompt = argv[argv.index("-p") + 1]
requester = "--system-prompt" in argv
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"requester": requester, "prompt": prompt, "argv": argv}) + "\n")
cost = 0.001 if requester else 0.01
if not requester and os.environ.get("FAKE_API_ERROR"):
    print(json.dumps({"is_error": True, "api_error_status": 429, "result": "You've hit your limit", "total_cost_usd": 0.0}))
    sys.exit(1)
if requester:
    if "ANSWER: NEITHER" in prompt:
        text = "Option B matches my notes.\nANSWER: B"
    elif "<contract>" in prompt or "<plan>" in prompt:
        text = os.environ.get("FAKE_REVIEW", "- The end instant is already expired.")
    else:
        text = "The end instant is already expired."
else:
    entry = Path(os.environ["FAKE_ENTRY"])
    if "QUESTIONS.md" in prompt and "Then stop." in prompt:
        Path("QUESTIONS.md").write_text("# Questions\n\n1. Is the end instant active?\n   - or expired?\n2. Is the start instant active?\n")
    elif "Then write PLAN.md" in prompt:
        Path("PLAN.md").write_text("I will treat the end instant as active.\n")
    elif "This step is the contract only." in prompt:
        Path("contracts/coupons.writ").write_text(Path(os.environ["FAKE_CONTRACT"]).read_text())
    elif "Do not run `writ gaps`." in prompt:
        if not Path("contracts/coupons.writ").exists():
            Path("contracts/coupons.writ").write_text(Path(os.environ["FAKE_CONTRACT"]).read_text())
        shutil.copyfile(os.environ["FAKE_WRONG"], entry)
    else:
        shutil.copyfile(os.environ["FAKE_REFERENCE"], entry)
    text = "done"
print(json.dumps({"result": text, "total_cost_usd": cost, "usage": {"input_tokens": 100, "output_tokens": 10}}))
'''

FAKE_WRIT = r'''
import json, sys
from pathlib import Path

args = sys.argv[1:]
if args == ["--version"]:
    print("writ 0.0.0-fake")
elif args[0] == "init":
    root = Path(args[args.index("--root") + 1])
    (root / "contracts").mkdir(parents=True, exist_ok=True)
    (root / "writ.toml").write_text("[writ]\ncontracts = \"contracts\"\n")
    (root / ".claude" / "skills" / "writ").mkdir(parents=True, exist_ok=True)
    (root / ".claude" / "skills" / "writ" / "SKILL.md").write_text("fake skill\n")
elif args[0] == "check":
    print(json.dumps({"ok": True}))
elif args[0] == "render":
    print(f"# {args[1]}\n\nThe coupon is active when start <= now.")
elif args[0] == "verify":
    print(json.dumps({"command": "verify", "ok": True, "summary": {"failed": 0}, "contracts": [], "diagnostics": []}))
elif args[0] == "gaps":
    call = 'check_coupon("c", 10, catalog=Catalog(get=[Window(start=0, end=10)]))'
    gap = {
        "id": "check_coupon-1", "module": "coupons", "fn": "check_coupon", "file": "contracts/coupons.writ",
        "call": call,
        "options": [
            {"label": "A", "outcome": "returns Status(active=true)", "source": "current implementation"},
            {"label": "B", "outcome": "returns Status(active=false)", "source": "mutant"},
        ],
        "examples": {"A": call + " == Status(active=true)", "B": call + " == Status(active=false)"},
    }
    print(json.dumps({"command": "gaps", "ok": True, "gaps": [gap], "failures": [], "skipped": []}))
else:
    sys.exit(2)
'''

CONTRACT = """\
writ coupons
bind python "coupons.py"

type Window:
    start: int
    end: int

type Status:
    active: bool

port Catalog:
    fn get(code: str) -> Window?

fn check_coupon(code: str, now: int, catalog: Catalog) -> Status:
    effects: catalog
    examples:
        check_coupon("c", 5, catalog=Catalog(get=[Window(start=0, end=10)])) == Status(active=true)
"""


@pytest.fixture
def fake(tmp_path, monkeypatch):
    task = select_tasks(TASK)[0]
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (("claude", FAKE_CLAUDE), ("fake-writ", FAKE_WRIT)):
        path = bin_dir / name
        path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
        path.chmod(0o755)
    contract = tmp_path / "coupons.writ"
    contract.write_text(CONTRACT, encoding="utf-8")
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv("PATH", str(bin_dir) + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("FAKE_LOG", str(log))
    monkeypatch.setenv("FAKE_ENTRY", task.entry("python"))
    monkeypatch.setenv("FAKE_REFERENCE", str(task.entry_path("python", "reference")))
    monkeypatch.setenv("FAKE_WRONG", str(task.entry_path("python", "wrong")))
    monkeypatch.setenv("FAKE_CONTRACT", str(contract))
    monkeypatch.setattr(run, "_uv_sync", lambda workspace: None)
    writ = WritTool(binary=bin_dir / "fake-writ", runtime_dir=tmp_path)

    def execute(condition: str) -> tuple[dict, list[dict], Path]:
        out = tmp_path / "runs" / condition
        run.execute(
            [task],
            agent="claude",
            lang="python",
            out=out,
            condition=condition,
            timeout=60,
            budget_usd=1,
            model="fake-model",
            arm_options=ArmOptions(requester_model="fake-requester", writ=writ),
        )
        record = json.loads((out / TASK / "result.json").read_text(encoding="utf-8"))
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        return record, calls, out

    return execute


def test_clarify_asks_answers_then_implements(fake):
    record, calls, out = fake("realistic-clarify")
    assert record["outcome"] == "pass"
    assert [phase["phase"] for phase in record["phases"]] == ["ask", "requester-answer", "requester-answer", "implement"]
    assert record["qa"] == [
        {"question": "Is the end instant active? - or expired?", "answer": "The end instant is already expired."},
        {"question": "Is the start instant active?", "answer": "The end instant is already expired."},
    ]
    assert record["ask_other_edits"] == []
    assert record["cost_usd"] == pytest.approx(0.02)
    assert record["requester_cost_usd"] == pytest.approx(0.002)
    assert record["tokens"]["input"] == 200
    requester_calls = [call for call in calls if call["requester"]]
    assert all("--tools" in call["argv"] and "fake-requester" in call["argv"] for call in requester_calls)
    # The requester knows the full task.md; the agent never sees it.
    full = (select_tasks(TASK)[0].root / "task.md").read_text(encoding="utf-8").strip()
    assert all(full in call["prompt"] for call in requester_calls)
    agent_prompts = [call["prompt"] for call in calls if not call["requester"]]
    assert all(full not in prompt for prompt in agent_prompts)
    assert "A1: The end instant is already expired." in agent_prompts[1]
    assert (out / TASK / "phases" / "04-implement" / "prompt.txt").is_file()
    assert json.loads((out / "meta.json").read_text())["requester_model"] == "fake-requester"


def test_writ_reviews_then_gaps_add_the_chosen_example(fake):
    record, calls, out = fake("realistic-writ")
    assert record["outcome"] == "pass"
    assert [phase["phase"] for phase in record["phases"]] == [
        "draft",
        "writ-check",
        "writ-render",
        "requester-review",
        "implement",
        "writ-verify",
        "writ-gaps",
        "requester-gap",
        "answers",
        "writ-verify",
    ]
    assert record["draft_code_edits"] == []
    review = record["review"]
    assert (review["status"], review["corrections"]) == ("corrections", ["The end instant is already expired."])
    assert (out / TASK / "review.json").is_file()
    assert "The coupon is active when start <= now." in (out / TASK / "contract.rendered.md").read_text()
    agent_prompts = [call["prompt"] for call in calls if not call["requester"]]
    assert "- The end instant is already expired." in agent_prompts[1]
    review_prompt = next(call["prompt"] for call in calls if call["requester"])
    assert "<contract>" in review_prompt and "start <= now" in review_prompt
    gaps = record["gaps"]
    assert (gaps["found"], gaps["asked"], len(gaps["added"])) == (1, 1, 1)
    assert gaps["items"][0]["choice"] == "B"
    example = 'check_coupon("c", 10, catalog=Catalog(get=[Window(start=0, end=10)])) == Status(active=false)'
    contract = (out / TASK / "workspace" / "contracts" / "coupons.writ").read_text(encoding="utf-8")
    assert contract.endswith(f"        {example}\n")
    assert record["examples_kept"] == 1
    assert example in agent_prompts[-1]
    gap_prompt = [call["prompt"] for call in calls if call["requester"]][1]
    assert "mutant" not in gap_prompt and "current implementation" not in gap_prompt
    assert record["writ_after_implement"]["ok"] is True
    assert json.loads((out / "meta.json").read_text())["writ"]["version"] == "writ 0.0.0-fake"


def test_review_approval_is_passed_on(fake, monkeypatch):
    monkeypatch.setenv("FAKE_REVIEW", "APPROVED")
    record, calls, _ = fake("realistic-writ")
    assert (record["review"]["status"], record["review"]["corrections"]) == ("approved", [])
    implement = [call["prompt"] for call in calls if not call["requester"]][1]
    assert "approved it as written" in implement


def test_clarify_writ_carries_the_answers_into_every_writ_phase(fake):
    record, calls, _ = fake("realistic-clarify-writ")
    assert record["outcome"] == "pass"
    names = [phase["phase"] for phase in record["phases"]]
    assert names[:4] == ["ask", "requester-answer", "requester-answer", "draft"]
    assert names[-2:] == ["answers", "writ-verify"]
    assert len(record["qa"]) == 2
    agent_prompts = [call["prompt"] for call in calls if not call["requester"]]
    assert len(agent_prompts) == 4
    assert all("A1: The end instant is already expired." in prompt for prompt in agent_prompts[1:])
    assert "Pin down what the request and the answers states." not in agent_prompts[1]
    assert "Pin down what the request and the answers state." in agent_prompts[1]


def test_writ_noq_never_asks(fake):
    record, calls, _ = fake("realistic-writ-noq")
    assert record["outcome"] == "silent"
    assert [phase["phase"] for phase in record["phases"]] == ["contract", "writ-verify"]
    assert not any(call["requester"] for call in calls)
    assert record["requester_cost_usd"] is None
    assert record["requester_model"] is None
    assert "Do not run `writ gaps`." in calls[0]["prompt"]


def test_realistic_is_one_phase(fake):
    record, calls, _ = fake("realistic")
    assert record["outcome"] == "pass"
    assert [phase["phase"] for phase in record["phases"]] == ["implement"]
    assert len(calls) == 1


def test_request_prefers_realistic_then_terse(tmp_path, monkeypatch):
    task = select_tasks(TASK)[0]
    monkeypatch.setattr(arms, "CONDITIONS", tmp_path)
    with pytest.raises(SystemExit):
        request_file(task)
    terse = tmp_path / "terse" / "tasks" / f"{TASK}.md"
    terse.parent.mkdir(parents=True)
    terse.write_text("short")
    assert request_file(task) == terse
    realistic = tmp_path / "realistic" / "tasks" / f"{TASK}.md"
    realistic.parent.mkdir(parents=True)
    realistic.write_text("realistic")
    assert request_file(task) == realistic


def test_parse_questions():
    assert parse_questions("No questions.") == []
    assert parse_questions("1. A?\n2) B?\n- C?\n   continued") == ["A?", "B?", "C? continued"]
    assert parse_questions("Just one thing: is end inclusive?") == ["Just one thing: is end inclusive?"]


def test_parse_choice():
    assert parse_choice("B fits.\nANSWER: B", ["A", "B"]) == "B"
    assert parse_choice("ANSWER: `A`", ["A", "B"]) == "A"
    assert parse_choice("ANSWER: C", ["A", "B", "C"]) == "C"
    assert parse_choice("ANSWER: C", ["A", "B"]) is None
    assert parse_choice("ANSWER: NEITHER", ["A", "B"]) is None
    assert parse_choice("I think A", ["A", "B"]) is None


def test_append_example_after_the_last_example():
    src = "writ m\n\nfn f(x: int) -> int:\n    ensures:\n        result >= 0\n    examples:\n        f(1) == 1\n\nfn g(x: int) -> int\n"
    assert append_example(src, "f", "f(2) == 2") == (
        "writ m\n\nfn f(x: int) -> int:\n    ensures:\n        result >= 0\n    examples:\n        f(1) == 1\n        f(2) == 2\n\nfn g(x: int) -> int\n"
    )
    assert append_example(src, "f", "f(1) == 1") is None


def test_append_example_adds_a_block():
    src = "writ m\n\nfn f(x: int) -> int:\n    ensures:\n        result >= 0\n\nfn g(x: int) -> int  # keeps sign\nfn h() -> int\n"
    assert append_example(src, "f", "f(1) == 1") == (
        "writ m\n\nfn f(x: int) -> int:\n    ensures:\n        result >= 0\n    examples:\n        f(1) == 1\n\nfn g(x: int) -> int  # keeps sign\nfn h() -> int\n"
    )
    assert append_example(src, "g", "g(2) == 2") == (
        "writ m\n\nfn f(x: int) -> int:\n    ensures:\n        result >= 0\n\nfn g(x: int) -> int:  # keeps sign\n    examples:\n        g(2) == 2\nfn h() -> int\n"
    )
    with pytest.raises(ValueError):
        append_example(src, "missing", "x")


def test_parse_review():
    assert parse_review("APPROVED") == ("approved", [])
    assert parse_review("- The end is exclusive.\n- Authors may not approve.") == (
        "corrections",
        ["The end is exclusive.", "Authors may not approve."],
    )
    assert parse_review("") == ("no reply", [])
    assert parse_review("The end is exclusive.") == ("corrections", ["The end is exclusive."])


def test_writ_wrapper_turns_the_ci_stop_hook_off(tmp_path):
    env = install_wrapper(WritTool(binary=Path(sys.executable), runtime_dir=tmp_path), tmp_path / "bin")
    assert env["WRIT_STOP_VERIFY"] == "0"
    assert env["PATH"].startswith(str(tmp_path / "bin"))
    assert f"WRIT_RUNTIME_DIR='{tmp_path}'" in (tmp_path / "bin" / "writ").read_text()


def test_an_api_error_is_an_error_and_stops_the_arm(fake, monkeypatch):
    monkeypatch.setenv("FAKE_API_ERROR", "1")
    record, calls, _ = fake("realistic-writ")
    assert record["outcome"] == "error"
    assert record["api_error"].startswith("429: You've hit your limit")
    assert [phase["phase"] for phase in record["phases"]] == ["draft"]
    assert len(calls) == 1


def test_an_api_error_on_an_edit_task_is_not_a_silent_bug(fake, monkeypatch, tmp_path):
    # The untouched fx-invoice starter passes the public cases, so without this check it graded as silent.
    monkeypatch.setenv("FAKE_API_ERROR", "1")
    task = select_tasks("fx-invoice")[0]
    out = tmp_path / "runs" / "plain-fx"
    run.execute([task], agent="claude", lang="python", out=out, condition="realistic", timeout=60, budget_usd=1)
    record = json.loads((out / "fx-invoice" / "result.json").read_text(encoding="utf-8"))
    assert record["public_passed"] is True
    assert record["outcome"] == "error"


def test_plan_review_reviews_the_plan_like_a_contract(fake):
    record, calls, out = fake("realistic-plan-review")
    assert record["outcome"] == "pass"
    assert [phase["phase"] for phase in record["phases"]] == ["plan", "requester-review", "implement"]
    assert record["plan_other_edits"] == []
    assert (record["review"]["status"], record["review"]["corrections"]) == ("corrections", ["The end instant is already expired."])
    review_prompt = next(call["prompt"] for call in calls if call["requester"])
    assert "<plan>\nI will treat the end instant as active.\n</plan>" in review_prompt
    assert "Name only what the plan states" in review_prompt
    implement = [call["prompt"] for call in calls if not call["requester"]][-1]
    assert "- The end instant is already expired." in implement and "Update PLAN.md" in implement
    assert (out / TASK / "plan.md").is_file() and (out / TASK / "review.json").is_file()
    assert not any("Writ" in call["prompt"] or "`writ" in call["prompt"] for call in calls if not call["requester"])
