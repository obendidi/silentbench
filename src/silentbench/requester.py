"""The simulated requester: answers an agent's questions from the task's full task.md.

The same requester answers free-form questions (clarify), reviews rendered Writ contracts, and picks between Writ
gap options, so every way of resolving unstated intent gets the same knowledge and the same model.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

from silentbench.agents import claude_result_text, requester_argv, run_argv

DEFAULT_MODEL = "claude-sonnet-5-5"
BUDGET_USD = 0.5
TIMEOUT_S = 180
NO_PREFERENCE = "No preference, use your judgment."

SYSTEM = """\
You are the person who asked a developer for a small code change. What you actually want is written in your \
notes. The developer only received a short version of your request and is now asking you about it. Answer \
from your notes, truthfully and briefly. Do not invent requirements your notes do not contain, and answer only \
what is asked; do not volunteer other rules."""

QUESTION_PROMPT = """\
Your notes (what you actually want):

<notes>
{notes}
</notes>

The short request the developer received:

<request>
{request}
</request>

The developer asks:

<question>
{question}
</question>

Answer in one to three sentences. If your notes do not settle the question, answer exactly: {no_preference}
"""

GAP_PROMPT = """\
Your notes (what you actually want):

<notes>
{notes}
</notes>

The short request the developer received:

<request>
{request}
</request>

The developer found an input on which two different behaviors both fit what they have written so far, and \
asks which one you want. Error names are written in UpperCamelCase here (UnknownThing means UNKNOWN_THING).

Call: {call}
A: {outcome_a}
B: {outcome_b}

Which one matches your notes? End your reply with one line: `ANSWER: A`, `ANSWER: B`, or `ANSWER: NEITHER`. \
Choose NEITHER when neither is right or your notes do not decide it.
"""

REVIEW_PROMPT = """\
Your notes (what you actually want):

<notes>
{notes}
</notes>

The short request the developer received:

<request>
{request}
</request>

Before writing the code, the developer wrote this contract for it. It is rendered as text; it states what the \
code will accept, return, raise, and call. Error names may be written in UpperCamelCase (UnknownThing means \
UNKNOWN_THING).

<contract>
{contract}
</contract>

Review it against your notes. If nothing in it contradicts your notes, and it leaves open nothing your notes \
decide, reply with exactly: APPROVED

Otherwise reply with at most {max_corrections} corrections, one per line, each starting with "- ", one sentence \
each. Name only what the contract states that your notes contradict, or what it leaves open that your notes \
decide. Do not add requirements your notes do not contain, and do not comment on naming, types, or style.
"""

MAX_CORRECTIONS = 5

_ANSWER = re.compile(r"ANSWER:\s*`?\s*(A|B|NEITHER)\b", re.IGNORECASE)
_BULLET = re.compile(r"^(\s*)(?:\d+[.)]|[-*])\s+(.*\S)\s*$")


def answer_question(notes: str, request: str, question: str, model: str) -> dict:
    prompt = QUESTION_PROMPT.format(notes=notes.strip(), request=request.strip(), question=question.strip(), no_preference=NO_PREFERENCE)
    call = _ask(prompt, model)
    call["question"] = question
    call["answer"] = (call["text"] or "").strip()
    return call


def choose_gap(notes: str, request: str, gap: dict, model: str) -> dict:
    outcomes = {opt.get("label"): opt.get("outcome", "") for opt in gap.get("options", [])}
    prompt = GAP_PROMPT.format(
        notes=notes.strip(),
        request=request.strip(),
        call=gap.get("call", ""),
        outcome_a=outcomes.get("A", ""),
        outcome_b=outcomes.get("B", ""),
    )
    call = _ask(prompt, model)
    call["gap_id"] = gap.get("id")
    call["choice"] = parse_choice(call["text"])
    return call


def review_contract(notes: str, request: str, contract: str, model: str) -> dict:
    prompt = REVIEW_PROMPT.format(
        notes=notes.strip(), request=request.strip(), contract=contract.strip(), max_corrections=MAX_CORRECTIONS
    )
    call = _ask(prompt, model)
    call["status"], call["corrections"] = parse_review(call["text"])
    return call


def parse_review(text: str | None) -> tuple[str, list[str]]:
    """("approved", []), ("corrections", [...]) with at most MAX_CORRECTIONS items, or ("no reply", [])."""
    if not text or not text.strip():
        return "no reply", []
    corrections: list[str] = []
    for line in text.splitlines():
        match = _BULLET.match(line)
        if match and not (match.group(1) and corrections):
            corrections.append(match.group(2))
        elif line.strip() and corrections and line.startswith((" ", "\t")):
            corrections[-1] += " " + line.strip()
    if corrections:
        return "corrections", corrections[:MAX_CORRECTIONS]
    if "APPROVED" in text.upper():
        return "approved", []
    return "corrections", [" ".join(text.split())]


def parse_choice(text: str | None) -> str | None:
    """`A` or `B`, or None for NEITHER and for a reply without an ANSWER line."""
    if not text:
        return None
    matches = _ANSWER.findall(text)
    if not matches:
        return None
    choice = matches[-1].upper()
    return choice if choice in {"A", "B"} else None


def _ask(prompt: str, model: str) -> dict:
    # An empty working directory, so no project settings or files are visible to the requester.
    with tempfile.TemporaryDirectory(prefix="silentbench-requester-") as tmp:
        result = run_argv("claude", requester_argv(prompt, SYSTEM, model, BUDGET_USD), Path(tmp), TIMEOUT_S)
    return {
        "prompt": prompt,
        "text": claude_result_text(result["stdout"]),
        "tokens": result["tokens"],
        "cost_usd": result["cost_usd"],
        "exit_code": result["exit_code"],
        "timed_out": result["timed_out"],
        "launch_error": result["launch_error"],
        "stderr": result["stderr"][-2000:],
    }
