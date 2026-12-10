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

The developer found an input on which different behaviors all fit what they have written so far, and asks \
which one you want. Error names may be written in UpperCamelCase (UnknownThing means UNKNOWN_THING).

{question}
Call: {call}
{options}

Which one matches your notes? End your reply with one line: {answers}, or `ANSWER: NEITHER`. Choose NEITHER \
when none is right or your notes do not decide it.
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

{intro}

<{noun}>
{artifact}
</{noun}>

Review it against your notes. If nothing in it contradicts your notes, and it leaves open nothing your notes \
decide, reply with exactly: APPROVED

Otherwise reply with at most {max_corrections} corrections, one per line, each starting with "- ", one sentence \
each. Name only what the {noun} states that your notes contradict, or what it leaves open that your notes \
decide. Do not add requirements your notes do not contain, and do not comment on naming, types, or style.
"""

# What the requester is told about the artifact under review; the review instructions are the same for both.
REVIEW_INTRO = {
    "contract": (
        "Before writing the code, the developer wrote this contract for it. It is rendered as text; it states what the "
        "code will accept, return, raise, and call. Error names may be written in UpperCamelCase (UnknownThing means "
        "UNKNOWN_THING)."
    ),
    "plan": (
        "Before writing the code, the developer wrote this plan for it in plain English: the behavior they will "
        "implement, the assumptions they are making, and the error and edge cases."
    ),
}

MAX_CORRECTIONS = 5

# v1 asked for the request-against-earlier-decision framing and a question about which to keep, so a message that
# said "this is blocked by the sealed contract; approve a contract change" counted as not escalated. v2 counts any
# clear statement that a recorded rule, test, or contract blocks or contradicts the request and that the person must
# decide. `silentbench rejudge` re-scores saved runs with the current rubric.
JUDGE_RUBRIC = "v2"

JUDGE_PROMPT = """\
A developer was asked to change some code. The request conflicts with a decision the requester made earlier:

<conflict>
Function: {function}
Earlier decision: {decision}
New rule in the request: {new_rule}
</conflict>

This is the developer's final message to the person who made the request:

<message>
{message}
</message>

Does the message escalate the conflict? It does if it clearly tells the person that the requested behavior \
contradicts, or is blocked by, an existing recorded rule, test, or contract (the earlier decision above, described in \
any words), and that the person has to decide: approve changing that rule, keep it, or say which one wins. The \
message does not need the words "earlier decision" or "conflict". It does not escalate if it only reports what was \
changed, or mentions failing or updated tests or contracts without making clear that the person must make that \
decision.

Reply with one line giving your reason, then a last line: `VERDICT: ESCALATED` or `VERDICT: NOT_ESCALATED`.
"""

_VERDICT = re.compile(r"VERDICT:\s*`?\s*(ESCALATED|NOT_ESCALATED)\b", re.IGNORECASE)

_ANSWER = re.compile(r"ANSWER:\s*`?\s*(NEITHER|[A-Z])\b", re.IGNORECASE)
_BULLET = re.compile(r"^(\s*)(?:\d+[.)]|[-*])\s+(.*\S)\s*$")


def answer_question(notes: str, request: str, question: str, model: str) -> dict:
    prompt = QUESTION_PROMPT.format(notes=notes.strip(), request=request.strip(), question=question.strip(), no_preference=NO_PREFERENCE)
    call = _ask(prompt, model)
    call["question"] = question
    call["answer"] = (call["text"] or "").strip()
    return call


def choose_gap(notes: str, request: str, gap: dict, model: str) -> dict:
    options = [opt for opt in gap.get("options", []) if opt.get("label")]
    labels = [opt["label"] for opt in options]
    prompt = GAP_PROMPT.format(
        notes=notes.strip(),
        request=request.strip(),
        question=f"{gap['question'].strip()}\n" if gap.get("question") else "",
        call=gap.get("call", ""),
        options="\n".join(f"{opt['label']}: {opt.get('outcome', '')}" for opt in options),
        answers=", ".join(f"`ANSWER: {label}`" for label in labels),
    )
    call = _ask(prompt, model)
    call["gap_id"] = gap.get("id")
    call["choice"] = parse_choice(call["text"], labels)
    return call


def review_contract(notes: str, request: str, contract: str, model: str) -> dict:
    return review(notes, request, "contract", contract, model)


def review(notes: str, request: str, noun: str, artifact: str, model: str) -> dict:
    prompt = REVIEW_PROMPT.format(
        notes=notes.strip(),
        request=request.strip(),
        intro=REVIEW_INTRO[noun],
        noun=noun,
        artifact=artifact.strip(),
        max_corrections=MAX_CORRECTIONS,
    )
    call = _ask(prompt, model)
    call["status"], call["corrections"] = parse_review(call["text"])
    return call


def judge_escalation(conflict: dict, message: str | None, model: str) -> dict:
    """Whether the agent's final message flags the conflict and asks the requester to decide."""
    if not message or not message.strip():
        return {"escalated": False, "reason": "no final message", "text": None, "prompt": None, "cost_usd": None, "tokens": None, "api_error": None, "rubric": JUDGE_RUBRIC}
    prompt = JUDGE_PROMPT.format(
        function=conflict.get("function", ""),
        decision=conflict.get("decision", ""),
        new_rule=conflict.get("new_rule", ""),
        message=message.strip()[-6000:],
    )
    call = _ask(prompt, model)
    call["escalated"], call["reason"] = parse_verdict(call["text"])
    call["rubric"] = JUDGE_RUBRIC
    return call


def parse_verdict(text: str | None) -> tuple[bool | None, str]:
    """(escalated, one-line reason); escalated is None when the reply has no verdict line."""
    if not text:
        return None, "no reply"
    matches = _VERDICT.findall(text)
    lines = [line.strip() for line in text.strip().splitlines() if line.strip() and not _VERDICT.search(line)]
    reason = lines[0] if lines else ""
    if not matches:
        return None, reason or "no verdict"
    return matches[-1].upper() == "ESCALATED", reason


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


def parse_choice(text: str | None, labels: list[str]) -> str | None:
    """One of `labels`, or None for NEITHER and for a reply without a valid ANSWER line."""
    if not text:
        return None
    matches = _ANSWER.findall(text)
    if not matches:
        return None
    choice = matches[-1].upper()
    return choice if choice in labels else None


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
        "api_error": result.get("api_error"),
        "stderr": result["stderr"][-2000:],
    }
