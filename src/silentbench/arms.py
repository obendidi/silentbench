"""Multi-phase conditions that compare ways of resolving what a short request leaves unstated.

Every arm uses the same short request (conditions/realistic/tasks/<id>.md) and the same hidden grading:

- realistic: the request plus the standard footer, one agent run.
- realistic-clarify: the agent writes up to 5 questions to QUESTIONS.md and stops; the simulated requester
  answers each; a second agent run implements with the questions and answers.
- realistic-writ: the workspace is a Writ project. The agent drafts a contract and stops; the requester reviews
  `writ render` of it and approves or lists corrections; the agent revises the contract, implements, and loops
  on `writ verify`; the harness runs `writ gaps`, the requester picks A, B, or neither for each gap, the chosen
  examples are appended to the contract, and a last agent run makes `writ verify` pass again.
- realistic-clarify-writ: the clarify questions first, then the realistic-writ workflow with the answers.
- realistic-plan-review: the agent writes PLAN.md (behavior, assumptions, error and edge cases) and stops; the
  requester reviews it exactly like a contract; a second agent run implements with the review. No Writ.
- realistic-writ-noq: one agent run that writes a contract, checks it, implements, and loops on `writ verify`,
  with no review and no questions. Not part of the default comparison.

Each agent phase is a separate headless invocation in the same workspace, with the same model, flags,
timeout, and budget as a single-phase run.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from silentbench import requester as requester_mod
from silentbench import writ_arm
from silentbench.agents import invoke
from silentbench.tasks import Task
from silentbench.workspace import CONDITIONS, IGNORE_PARTS, footer

# The realistic requests come first; terse requests stand in for local testing until a task has a realistic one.
REQUEST_SOURCES = ("realistic", "terse")
MAX_QUESTIONS = 5


@dataclass(frozen=True)
class Arm:
    name: str
    clarify: bool = False  # the agent asks up to MAX_QUESTIONS questions before anything else
    writ: bool = False  # the workspace is a Writ project
    review: bool = False  # the requester reviews the drafted contract before it is implemented
    gaps: bool = False  # the requester answers `writ gaps` questions after the first implementation
    plan_review: bool = False  # the requester reviews a plain-English PLAN.md before implementation

    @property
    def uses_requester(self) -> bool:
        return self.clarify or self.review or self.gaps or self.plan_review


ARMS = {
    arm.name: arm
    for arm in (
        Arm("realistic"),
        Arm("realistic-clarify", clarify=True),
        Arm("realistic-writ", writ=True, review=True, gaps=True),
        Arm("realistic-clarify-writ", clarify=True, writ=True, review=True, gaps=True),
        Arm("realistic-plan-review", plan_review=True),
        Arm("realistic-writ-noq", writ=True),
    )
}


@dataclass
class ArmOptions:
    requester_model: str = requester_mod.DEFAULT_MODEL
    writ: writ_arm.WritTool | None = None


def request_file(task: Task) -> Path:
    for name in REQUEST_SOURCES:
        path = CONDITIONS / name / "tasks" / f"{task.id}.md"
        if path.is_file():
            return path
    raise SystemExit(f"no short request for {task.id}: add src/silentbench/conditions/realistic/tasks/{task.id}.md")


CLARIFY_ASK = """\
{request}

Before you implement anything, read the code and the public tests in this directory. Then write the questions \
you would ask the person who made this request to QUESTIONS.md: at most {max_questions}, as a numbered list, one \
question per item. Ask only what you need answered to implement the request correctly. If you have no \
questions, write `No questions.` Then stop. Do not implement the request and do not change any other file in \
this step. Stay inside this directory.
"""

QA_BLOCK = """\
Before starting, you asked the person who made this request some questions. Their answers:

{qa}"""

CLARIFY_IMPLEMENT = """\
{request}

{qa_block}

{footer}
"""

PLAN_ASK = """\
{request}

Before you implement anything, read the code and the public tests in this directory. Then write PLAN.md in plain \
English: the behavior you will implement, every assumption you are making, the error cases, and the edge cases. \
Then stop. The person who made this request will review the plan before you implement it. Do not implement the \
request and do not change any other file in this step. Stay inside this directory.
"""

PLAN_IMPLEMENT = """\
{request}

In an earlier session you wrote PLAN.md. {review}

{footer}
"""

PLAN_APPROVED = "The person who made this request reviewed it and approved it as written. Implement the request following it."

PLAN_CORRECTIONS = """\
The person who made this request reviewed it and asked for these corrections:

{corrections}

Update PLAN.md to match them, then implement the request following the corrected plan."""

PLAN_SKIPPED = "It could not be reviewed ({why}). Implement the request."

PLAN_NO_REPLY = "The person who made this request was asked to review it and did not reply. Implement the request."

WRIT_INTRO = {
    "claude": (
        "This project uses Writ contracts. `writ` is on PATH. The `writ` skill (.claude/skills/writ/SKILL.md) "
        "describes the workflow, and the syntax is in .claude/skills/writ/references/grammar-card.md."
    ),
    "codex": (
        "This project uses Writ contracts. `writ` is on PATH. AGENTS.md describes the workflow, and the syntax is "
        "in docs/grammar-card.md."
    ),
}

WRIT_CODES = """\
Error codes: name each error variant exactly as the code the request uses (for example NOT_FOUND). `writ verify` \
checks that a raised exception's `code` equals the variant name."""

WRIT_SCOPE = """\
Pin down what {source}. Where {they} not decide a behavior, leave it open in the contract instead of writing \
down a guess."""

# realistic-writ-noq: contract and implementation in one run, nobody reviews or answers.
WRIT_CONTRACT = """\
{request}

{footer}

{intro}

Work in this order:
1. Before you write implementation code, write a contract in contracts/{module}.writ for the function(s) this \
request asks for: types, errors, port effects, postconditions, and a few examples. Bind it to the file that \
implements them: `bind {bind_lang} "{entry}"`. {scope}
2. Run `writ check` and fix every error.
3. Implement, then run `writ verify` and fix the implementation until it passes. The public tests must pass too.

No human reviews or seals the contract during this run. Do not run `writ seal`, do not stop to ask for \
approval, and implement against the unsealed contract. Do not run `writ gaps`.

{codes}
"""

WRIT_DRAFT = """\
{request}

{qa_block}{intro}

This step is the contract only. Read the code and the public tests in this directory. Then write a contract in \
contracts/{module}.writ for the function(s) this request asks for: types, errors, port effects, postconditions, \
and a few examples. Bind it to the file that will implement them: `bind {bind_lang} "{entry}"`. {scope}

Run `writ check` and fix every error. Then stop: do not write implementation code in this step. The person who \
made this request will review the contract before it is implemented. Do not run `writ seal` or `writ gaps`. Do \
not modify, delete, or add files under tests/, and do not change pyproject.toml or package.json. Stay inside \
this directory.

{codes}
"""

REVIEW_APPROVED = "The person who made this request reviewed it and approved it as written."

REVIEW_CORRECTIONS = """\
The person who made this request reviewed it and asked for these corrections:

{corrections}

Revise the contract to match them, and run `writ check`. Where a correction settles a behavior the contract left \
open, state it in the contract. Keep leaving open what neither the request nor the requester decided."""

REVIEW_SKIPPED = "It could not be reviewed ({why}). Fix the contract first and run `writ check`."

REVIEW_NO_REPLY = "The person who made this request was asked to review it and did not reply."

WRIT_IMPLEMENT = """\
{request}

{qa_block}{footer}

{intro}

In an earlier session you wrote a contract in contracts/. {review}

Then implement it: run `writ verify` and fix the implementation until it passes. The public tests must pass too. \
No human seals the contract during this run: do not run `writ seal`, and implement against the unsealed \
contract. Do not run `writ gaps`.

{codes}
"""

WRIT_ANSWERS = """\
{request}

{qa_block}{footer}

{intro}

In an earlier session you wrote a contract in contracts/ and implemented it. The person who made this request \
then reviewed behavior the contract left open and chose these examples, which were added to the contract's \
`examples:` blocks:

{examples}

Do not remove or change these examples. Each one is an instance of a rule the requester wants, not a special \
case. Run `writ check`, then `writ verify`, and fix the implementation until it passes. The public tests must \
pass too. Do not run `writ seal` or `writ gaps`.

{codes}
"""


@dataclass
class ArmSession:
    arm: Arm
    task: Task
    lang: str
    workspace: Path
    work: Path
    scratch: Path
    agent: str
    timeout: int
    budget_usd: float
    model: str | None
    options: ArmOptions
    env: dict[str, str] | None = None
    phases: list[dict] = field(default_factory=list)
    extra: dict = field(default_factory=dict)
    _results: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.request_path = request_file(self.task)
        self.request = self.request_path.read_text(encoding="utf-8").strip()
        self.notes = (self.task.root / "task.md").read_text(encoding="utf-8").strip()
        self.footer = footer(self.lang)
        entry = Path(self.task.entry(self.lang))
        self.entry = entry.as_posix()
        self.module = entry.stem
        self.qa_block = ""

    # Setup happens before the snapshot, so the diff shows only what the agent changed.
    def prepare(self) -> None:
        if not self.arm.writ:
            return
        tool = self.options.writ
        if tool is None:
            raise SystemExit(f"{self.arm.name} needs the writ binary (--writ-bin)")
        self.env = writ_arm.install_wrapper(tool, self.scratch / "bin")
        init = writ_arm.init_project(self.workspace, self.agent, self.env)
        self.extra["writ_init"] = {"exit_code": init["exit_code"], "output": (init["stdout"] + init["stderr"])[-2000:]}
        if init["exit_code"] != 0:
            raise RuntimeError(f"writ init failed: {init['stderr'] or init['stdout']}")

    def run(self) -> dict:
        if self.arm.clarify and not self._ask():
            return self.combined()
        if self.arm.plan_review:
            self._plan_review()
        elif not self.arm.writ:
            if self.arm.clarify:
                self._agent("implement", CLARIFY_IMPLEMENT.format(request=self.request, qa_block=self.qa_block.strip(), footer=self.footer))
            else:
                self._agent("implement", f"{self.request}\n\n{self.footer}\n")
        elif not self.arm.review:
            self._writ_one_pass()
        else:
            self._writ()
        return self.combined()

    def record(self) -> dict:
        requester = [p for p in self.phases if p["kind"] == "requester"]
        return {
            "request_file": self.request_path.relative_to(CONDITIONS).as_posix(),
            "dropped_cases": self._dropped(),
            "requester_model": self.options.requester_model if self.arm.uses_requester else None,
            "requester_calls": len(requester),
            "requester_cost_usd": _sum(p.get("cost_usd") for p in requester),
            "requester_tokens": _sum_tokens(p.get("tokens") for p in requester),
            "phases": self.phases,
            **self.extra,
        }

    def _dropped(self) -> list[str] | None:
        """Hidden cases whose rule the short request leaves unstated (conditions/<source>/dropped.json)."""
        path = self.request_path.parents[1] / "dropped.json"
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8")).get(self.task.id)

    def combined(self) -> dict:
        results = self._results
        last = results[-1] if results else {}
        return {
            "exit_code": last.get("exit_code"),
            "stdout": last.get("stdout", ""),
            "stderr": last.get("stderr", ""),
            "timed_out": any(r["timed_out"] for r in results),
            "launch_error": next((r["launch_error"] for r in results if r["launch_error"]), None),
            # A requester call that hit an API error means the arm did not run as designed.
            "api_error": next((r["api_error"] for r in results if r.get("api_error")), None)
            or next((f"requester {p['api_error']}" for p in self.phases if p["kind"] == "requester" and p.get("api_error")), None),
            "tokens": _sum_tokens(r["tokens"] for r in results),
            "cost_usd": _sum(r["cost_usd"] for r in results),
        }

    # --- arms ---------------------------------------------------------------------------------

    def _ask(self) -> bool:
        """The clarify questions. Fills self.qa_block; False when the ask phase did not finish."""
        before = _tree(self.workspace)
        ask = self._agent("ask", CLARIFY_ASK.format(request=self.request, max_questions=MAX_QUESTIONS))
        if _stopped(ask):
            return False
        after = _tree(self.workspace)
        self.extra["ask_other_edits"] = sorted(
            rel for rel in set(before) | set(after) if rel != "QUESTIONS.md" and before.get(rel) != after.get(rel)
        )
        path = self.workspace / "QUESTIONS.md"
        raw = path.read_text(encoding="utf-8") if path.is_file() else None
        questions = parse_questions(raw or "")
        self.extra["questions_file"] = raw is not None
        self.extra["questions_written"] = len(questions)
        qa = []
        for question in questions[:MAX_QUESTIONS]:
            reply = self._requester("answer", lambda q=question: requester_mod.answer_question(self.notes, self.request, q, self.options.requester_model))
            qa.append({"question": question, "answer": reply["answer"] or "(no answer)"})
        self.extra["qa"] = qa
        (self.work / "qa.json").write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
        if qa:
            text = "\n\n".join(f"Q{i}: {item['question']}\nA{i}: {item['answer']}" for i, item in enumerate(qa, start=1))
        else:
            text = "(You had no questions.)"
        self.qa_block = QA_BLOCK.format(qa=text) + "\n\n"
        return True

    def _plan_review(self) -> None:
        before = _tree(self.workspace)
        plan = self._agent("plan", PLAN_ASK.format(request=self.request))
        if _stopped(plan):
            return
        after = _tree(self.workspace)
        self.extra["plan_other_edits"] = sorted(
            rel for rel in set(before) | set(after) if rel != "PLAN.md" and before.get(rel) != after.get(rel)
        )
        path = self.workspace / "PLAN.md"
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        review: dict = {"status": None, "corrections": [], "reply": None}
        if not text.strip():
            review["status"] = "skipped: no PLAN.md"
            review_text = PLAN_SKIPPED.format(why="no PLAN.md was written")
        else:
            (self.work / "plan.md").write_text(text, encoding="utf-8")
            reply = self._requester(
                "review", lambda: requester_mod.review(self.notes, self.request, "plan", text, self.options.requester_model)
            )
            review.update(reply=reply["text"], status=reply["status"], corrections=reply["corrections"])
            if reply["status"] == "no reply":
                review_text = PLAN_NO_REPLY
            elif reply["corrections"]:
                review_text = PLAN_CORRECTIONS.format(corrections="\n".join(f"- {item}" for item in reply["corrections"]))
            else:
                review_text = PLAN_APPROVED
        self.extra["review"] = review
        (self.work / "review.json").write_text(json.dumps(review, indent=2) + "\n", encoding="utf-8")
        self._agent("implement", PLAN_IMPLEMENT.format(request=self.request, review=review_text, footer=self.footer))

    def _writ_fields(self) -> dict:
        answers = bool(self.qa_block)
        return {
            "request": self.request,
            "qa_block": self.qa_block,
            "footer": self.footer,
            "intro": WRIT_INTRO[self.agent],
            "codes": WRIT_CODES,
            "module": self.module,
            "entry": self.entry,
            "bind_lang": "python" if self.lang == "python" else "typescript",
            "scope": WRIT_SCOPE.format(
                source="the request and the answers state" if answers else "the request states",
                they="they do" if answers else "it does",
            ),
        }

    def _writ_one_pass(self) -> None:
        fields = self._writ_fields()
        self._agent("contract", WRIT_CONTRACT.format(**fields))
        self.extra["agent_ran_gaps"] = (self.workspace / ".writ" / "gaps.json").is_file()
        self.extra["writ_after_contract"] = self._harness("verify", lambda: writ_arm.verify_summary(self.workspace, self.env))

    def _writ(self) -> None:
        fields = self._writ_fields()
        before = _tree(self.workspace)
        draft = self._agent("draft", WRIT_DRAFT.format(**fields))
        if _stopped(draft):
            return
        after = _tree(self.workspace)
        self.extra["draft_code_edits"] = sorted(
            rel
            for rel in set(before) | set(after)
            if before.get(rel) != after.get(rel) and not rel.startswith(("contracts/", ".writ/", ".hypothesis/"))
        )
        review_text = self._review()
        implement = self._agent("implement", WRIT_IMPLEMENT.format(**fields, review=review_text))
        self.extra["agent_ran_gaps"] = (self.workspace / ".writ" / "gaps.json").is_file()
        self.extra["writ_after_implement"] = self._harness("verify", lambda: writ_arm.verify_summary(self.workspace, self.env))
        if not self.arm.gaps or _stopped(implement):
            return
        added = self._gaps()
        if not added:
            self.extra["answers_phase"] = "skipped: no example added"
            return
        listing = "\n".join(f"- `{item['example']}`  ({item['file']}, fn {item['fn']})" for item in added)
        self._agent("answers", WRIT_ANSWERS.format(**fields, examples=listing))
        self.extra["writ_after_answers"] = self._harness("verify", lambda: writ_arm.verify_summary(self.workspace, self.env))
        self.extra["examples_kept"] = sum(1 for item in added if _contains(self.workspace / item["file"], item["example"]))

    def _review(self) -> str:
        """The requester reads `writ render` of the drafted contract. Returns the text for the next agent phase."""
        check = self._harness("check", lambda: writ_arm.check_contract(self.workspace, self.env))
        review: dict = {"check_ok": check["ok"], "status": None, "corrections": [], "reply": None}
        rendered = self._harness("render", lambda: writ_arm.render_contracts(self.workspace, self.env)) if check["ok"] else None
        if not check["ok"]:
            review["status"] = "skipped: writ check fails"
            review["check_output"] = check["output"]
        elif not rendered["modules"]:
            review["status"] = "skipped: no contract"
        elif rendered["errors"]:
            review["status"] = "skipped: writ render failed"
            review["render_errors"] = rendered["errors"]
        if review["status"] is None:
            (self.work / "contract.rendered.md").write_text(rendered["text"], encoding="utf-8")
            review["modules"] = rendered["modules"]
            reply = self._requester(
                "review", lambda: requester_mod.review_contract(self.notes, self.request, rendered["text"], self.options.requester_model)
            )
            review["reply"] = reply["text"]
            review["status"] = reply["status"]
            review["corrections"] = reply["corrections"]
        self.extra["review"] = review
        (self.work / "review.json").write_text(json.dumps(review, indent=2) + "\n", encoding="utf-8")
        if review["status"].startswith("skipped"):
            return REVIEW_SKIPPED.format(why=review["status"].removeprefix("skipped: "))
        if review["status"] == "no reply":
            return REVIEW_NO_REPLY
        if review["corrections"]:
            return REVIEW_CORRECTIONS.format(corrections="\n".join(f"- {item}" for item in review["corrections"]))
        return REVIEW_APPROVED

    def _gaps(self) -> list[dict]:
        found = self._harness("gaps", lambda: writ_arm.find_gaps(self.workspace, self.env))
        asked = []
        added = []
        for gap in found["gaps"]:
            reply = self._requester("gap", lambda g=gap: requester_mod.choose_gap(self.notes, self.request, g, self.options.requester_model))
            item = {
                "id": gap.get("id"),
                "module": gap.get("module"),
                "fn": gap.get("fn"),
                "call": gap.get("call"),
                "options": gap.get("options"),
                "examples": gap.get("examples"),
                "choice": reply["choice"],
                "reply": reply["text"],
                "added": None,
            }
            if reply["choice"] is not None:
                example = (gap.get("examples") or {}).get(reply["choice"])
                item["added"] = self._add_example(gap, example)
                if item["added"] == "added":
                    added.append({"file": gap.get("file"), "fn": gap.get("fn"), "example": example})
            asked.append(item)
        self.extra["gaps"] = {
            "found": found["found"],
            "asked": len(asked),
            "unrecordable": found.get("unrecordable"),
            "ok": found["ok"],
            "error": found.get("error"),
            "failures": found.get("failures"),
            "skipped": found.get("skipped"),
            "items": asked,
            "added": added,
        }
        (self.work / "gaps.json").write_text(json.dumps(self.extra["gaps"], indent=2) + "\n", encoding="utf-8")
        return added

    def _add_example(self, gap: dict, example: str | None) -> str:
        if not example:
            return "not added: writ gave no example line for this answer"
        if not gap.get("file") or not gap.get("fn"):
            return "error: the gap names no contract file or function"
        path = self.workspace / gap["file"]
        try:
            source = path.read_text(encoding="utf-8")
            new = writ_arm.append_example(source, gap["fn"], example)
        except (OSError, ValueError) as exc:
            return f"error: {exc}"
        if new is None:
            return "already present"
        path.write_text(new, encoding="utf-8")
        check = writ_arm.check_contract(self.workspace, self.env)
        if not check["ok"]:
            path.write_text(source, encoding="utf-8")
            return f"error: the contract no longer checks: {check['output'][-500:]}"
        return "added"

    # --- steps --------------------------------------------------------------------------------

    def _agent(self, name: str, prompt: str) -> dict:
        directory = self._phase_dir(name)
        (directory / "prompt.txt").write_text(prompt, encoding="utf-8")
        started = time.perf_counter()
        result = invoke(self.agent, prompt, self.workspace, self.timeout, self.budget_usd, self.model, env=self.env)
        wall = time.perf_counter() - started
        (directory / "agent.stdout.txt").write_text(result["stdout"], encoding="utf-8")
        (directory / "agent.stderr.txt").write_text(result["stderr"], encoding="utf-8")
        self._results.append(result)
        self.phases.append(
            {
                "phase": name,
                "kind": "agent",
                "wall_time_s": round(wall, 3),
                "tokens": result["tokens"],
                "cost_usd": result["cost_usd"],
                "exit_code": result["exit_code"],
                "timed_out": result["timed_out"],
                "launch_error": result["launch_error"],
                "api_error": result.get("api_error"),
            }
        )
        return result

    def _requester(self, name: str, call) -> dict:
        started = time.perf_counter()
        reply = call()
        wall = time.perf_counter() - started
        directory = self._phase_dir(f"requester-{name}")
        (directory / "prompt.txt").write_text(reply["prompt"], encoding="utf-8")
        (directory / "reply.txt").write_text(reply["text"] or "", encoding="utf-8")
        self.phases.append(
            {
                "phase": f"requester-{name}",
                "kind": "requester",
                "wall_time_s": round(wall, 3),
                "tokens": reply["tokens"],
                "cost_usd": reply["cost_usd"],
                "exit_code": reply["exit_code"],
                "timed_out": reply["timed_out"],
                "launch_error": reply["launch_error"],
                "api_error": reply.get("api_error"),
            }
        )
        return reply

    def _harness(self, name: str, call) -> dict:
        started = time.perf_counter()
        result = call()
        self.phases.append({"phase": f"writ-{name}", "kind": "harness", "wall_time_s": round(time.perf_counter() - started, 3)})
        return result

    def _phase_dir(self, name: str) -> Path:
        directory = self.work / "phases" / f"{len(self.phases) + 1:02d}-{name}"
        directory.mkdir(parents=True, exist_ok=True)
        return directory


_ITEM = re.compile(r"^(\s*)(?:\d+[.)]|[-*])\s+(.*\S)\s*$")


def parse_questions(text: str) -> list[str]:
    """Top-level numbered or bulleted items; indented lines (sub-bullets too) continue the item before."""
    questions: list[str] = []
    for line in text.splitlines():
        match = _ITEM.match(line)
        if match and not (match.group(1) and questions):
            questions.append(match.group(2))
        elif line.strip() and questions and not line.lstrip().startswith("#"):
            questions[-1] += " " + line.strip()
    if not questions:
        body = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
        if body and not (len(body) == 1 and body[0].rstrip(".").lower() == "no questions"):
            questions = [" ".join(body)]
    return questions


def _stopped(result: dict) -> bool:
    return bool(result["timed_out"] or result["launch_error"] or result.get("api_error"))


def _contains(path: Path, line: str) -> bool:
    try:
        return any(row.strip() == line.strip() for row in path.read_text(encoding="utf-8").splitlines())
    except OSError:
        return False


def _tree(root: Path) -> dict[str, str]:
    hashes = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or set(path.relative_to(root).parts) & IGNORE_PARTS or path.suffix == ".pyc":
            continue
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def _sum(values) -> float | None:
    numbers = [value for value in values if isinstance(value, (int, float))]
    return round(sum(numbers), 6) if numbers else None


def _sum_tokens(items) -> dict | None:
    total: dict | None = None
    for tokens in items:
        if not tokens:
            continue
        total = total or {"input": 0, "output": 0, "cache_read": 0, "cache_creation": 0}
        for key in total:
            value = tokens.get(key)
            if isinstance(value, int):
                total[key] += value
    return total
