"""Multi-phase conditions that compare ways of resolving what a short request leaves unstated.

Every arm uses the same short request (conditions/realistic/tasks/<id>.md) and the same hidden grading:

- realistic: the request plus the standard footer, one agent run.
- realistic-clarify: the agent writes up to 5 questions to QUESTIONS.md and stops; the simulated requester
  answers each; a second agent run implements with the questions and answers.
- realistic-writ-noq: the workspace is a Writ project; the agent writes a contract, checks it, implements,
  and loops on `writ verify`. Nobody answers questions.
- realistic-writ: as realistic-writ-noq, then the harness runs `writ gaps`, the requester picks A, B, or
  neither for each gap, the chosen examples are appended to the contract, and a second agent run makes
  `writ verify` pass again.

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
    mode: str  # "plain", "clarify", or "writ"
    gaps: bool = False


ARMS = {
    arm.name: arm
    for arm in (
        Arm("realistic", "plain"),
        Arm("realistic-clarify", "clarify"),
        Arm("realistic-writ-noq", "writ"),
        Arm("realistic-writ", "writ", gaps=True),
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

CLARIFY_IMPLEMENT = """\
{request}

Before starting, you asked the person who made this request some questions. Their answers:

{qa}

{footer}
"""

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
Error codes: Writ error variants are UpperCamelCase, and `writ verify` checks that a raised exception's `code` \
equals the variant name, but callers of this code expect the codes the request names (such as NOT_FOUND). Keep \
the logic in {core}, raising the UpperCamelCase variant (NotFound for NOT_FOUND), and make {entry} a thin \
wrapper that calls it and re-raises AppError with the request's code."""

WRIT_CONTRACT = """\
{request}

{footer}

{intro}

Work in this order:
1. Before you write implementation code, write a contract in contracts/{module}.writ for the function(s) this \
request asks for: types, errors, port effects, postconditions, and a few examples. Bind it to the file that \
holds the logic: `bind {bind_lang} "{core}"`. Pin down what the request states. Where the request does not \
decide a behavior, leave it open in the contract instead of writing down a guess.
2. Run `writ check` and fix every error.
3. Implement, then run `writ verify` and fix the implementation until it passes. The public tests must pass too.

No human reviews or seals the contract during this run. Do not run `writ seal`, do not stop to ask for \
approval, and implement against the unsealed contract. Do not run `writ gaps`.

{codes}
"""

WRIT_ANSWERS = """\
{request}

{footer}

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
        self.core = entry.with_name(f"{entry.stem}_core{entry.suffix}").as_posix()
        self.module = entry.stem

    # Setup happens before the snapshot, so the diff shows only what the agent changed.
    def prepare(self) -> None:
        if self.arm.mode != "writ":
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
        if self.arm.mode == "plain":
            self._agent("implement", f"{self.request}\n\n{self.footer}\n")
        elif self.arm.mode == "clarify":
            self._clarify()
        else:
            self._writ()
        return self.combined()

    def record(self) -> dict:
        requester = [p for p in self.phases if p["kind"] == "requester"]
        return {
            "request_file": self.request_path.relative_to(CONDITIONS).as_posix(),
            "dropped_cases": self._dropped(),
            "requester_model": self.options.requester_model if self.arm.mode != "plain" else None,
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
            "tokens": _sum_tokens(r["tokens"] for r in results),
            "cost_usd": _sum(r["cost_usd"] for r in results),
        }

    # --- arms ---------------------------------------------------------------------------------

    def _clarify(self) -> None:
        before = _tree(self.workspace)
        ask = self._agent("ask", CLARIFY_ASK.format(request=self.request, max_questions=MAX_QUESTIONS))
        if _stopped(ask):
            return
        after = _tree(self.workspace)
        self.extra["ask_other_edits"] = sorted(
            rel for rel in set(before) | set(after) if rel != "QUESTIONS.md" and before.get(rel) != after.get(rel)
        )
        path = self.workspace / "QUESTIONS.md"
        raw = path.read_text(encoding="utf-8") if path.is_file() else None
        questions = parse_questions(raw or "")
        self.extra["questions_file"] = raw is not None
        self.extra["questions_written"] = len(questions)
        questions = questions[:MAX_QUESTIONS]
        qa = []
        for question in questions:
            reply = self._requester("answer", lambda q=question: requester_mod.answer_question(self.notes, self.request, q, self.options.requester_model))
            qa.append({"question": question, "answer": reply["answer"] or "(no answer)"})
        self.extra["qa"] = qa
        (self.work / "qa.json").write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
        if qa:
            text = "\n\n".join(f"Q{i}: {item['question']}\nA{i}: {item['answer']}" for i, item in enumerate(qa, start=1))
        else:
            text = "(You had no questions.)"
        self._agent("implement", CLARIFY_IMPLEMENT.format(request=self.request, qa=text, footer=self.footer))

    def _writ(self) -> None:
        fields = {
            "request": self.request,
            "footer": self.footer,
            "intro": WRIT_INTRO[self.agent],
            "codes": WRIT_CODES.format(core=self.core, entry=self.entry),
        }
        contract = self._agent(
            "contract",
            WRIT_CONTRACT.format(**fields, module=self.module, core=self.core, bind_lang="python" if self.lang == "python" else "typescript"),
        )
        gaps_file = self.workspace / ".writ" / "gaps.json"
        self.extra["agent_ran_gaps"] = gaps_file.is_file()
        self.extra["writ_after_contract"] = self._harness("verify", lambda: writ_arm.verify_summary(self.workspace, self.env))
        if not self.arm.gaps or _stopped(contract):
            return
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
            if reply["choice"] in {"A", "B"}:
                example = (gap.get("examples") or {}).get(reply["choice"])
                item["added"] = self._add_example(gap, example)
                if item["added"] == "added":
                    added.append({"file": gap.get("file"), "fn": gap.get("fn"), "example": example})
            asked.append(item)
        self.extra["gaps"] = {
            "found": found["found"],
            "asked": len(asked),
            "ok": found["ok"],
            "error": found.get("error"),
            "failures": found.get("failures"),
            "skipped": found.get("skipped"),
            "items": asked,
            "added": added,
        }
        (self.work / "gaps.json").write_text(json.dumps(self.extra["gaps"], indent=2) + "\n", encoding="utf-8")
        if not added:
            self.extra["answers_phase"] = "skipped: no example added"
            return
        listing = "\n".join(f"- `{item['example']}`  ({item['file']}, fn {item['fn']})" for item in added)
        self._agent("answers", WRIT_ANSWERS.format(**fields, examples=listing))
        self.extra["writ_after_answers"] = self._harness("verify", lambda: writ_arm.verify_summary(self.workspace, self.env))
        self.extra["examples_kept"] = sum(1 for item in added if _contains(self.workspace / item["file"], item["example"]))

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
    return bool(result["timed_out"] or result["launch_error"])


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
